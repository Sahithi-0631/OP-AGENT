from __future__ import annotations

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent
_ROOT_DIR = _BACKEND_DIR.parent
for _p in (str(_ROOT_DIR), str(_BACKEND_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import asyncio
import logging
import math
import os
from contextlib import asynccontextmanager
from typing import Any, Literal, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, model_validator

from agent import run_agent
from database import db, normalize_city
from tools import (
    _emit_post_booking_alerts,
    call_external_hospital_reception,
    notification_bus,
    reset_patient_context,
    send_telegram_webhook_async,
    set_patient_context,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = int(os.getenv("QUEUE_POLL_INTERVAL_SECONDS", "5"))
_worker_task: Optional[asyncio.Task[None]] = None
_worker_running = False

CITY_CENTROIDS: dict[str, tuple[float, float]] = {
    "Kurnool": (15.8281, 78.0373),
    "Hyderabad": (17.3850, 78.4867),
    "Bengaluru": (12.9716, 77.5946),
    "Chennai": (13.0827, 80.2707),
    "Vijayawada": (16.5062, 80.6480),
    "Visakhapatnam": (17.6868, 83.2185),
    "Tirupati": (13.6288, 79.4192),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Pune": (18.5204, 73.8567),
    "Kolkata": (22.5726, 88.3639),
}


# ---------------------------------------------------------------------------
# Background Queue Worker (5-second polling loop)
# ---------------------------------------------------------------------------
async def run_queue_check_once() -> int:
    """
    Evaluates all active OP bookings against doctor_arrived & current_serving_token.
    - Local city: fires "Leave Home Now" ONLY when doctor_arrived == True AND 0 <= (op_token - current_serving_token) <= 2
    - Other city: fires "Doctor Checked In" when doctor_arrived == True
    """
    alerts_sent = 0
    bookings = db.list_bookings()

    for b in bookings:
        if b["status"] in ("cancelled", "completed"):
            continue
        if not b.get("doctor_id"):
            continue

        arrived = bool(b.get("doctor_arrived"))
        serving = int(b.get("current_serving_token", 0))
        op_token = int(b["op_token"])
        delta = op_token - serving
        is_local = bool(b.get("is_local_city"))

        if is_local:
            if arrived and 0 <= delta <= 2 and not b.get("leave_home_alert_sent"):
                title = f"LEAVE HOME NOW • OP Token #{op_token}"
                msg = (
                    f"{b['doctor_name']} has arrived at {b['hospital_name']} ({b['hospital_city']}). "
                    f"Currently serving Token #{serving}; your Token #{op_token} is {delta} away."
                )
                tg_ok = await send_telegram_webhook_async(
                    f"*{title}*\n{msg}\nBooking: `{b['booking_code']}`",
                    chat_id=b.get("telegram_chat_id"),
                )
                notif = db.create_notification(
                    booking_id=b["id"],
                    notification_type="leave_home_now",
                    title=title,
                    message=msg,
                    telegram_delivered=tg_ok,
                )
                db.update_booking(
                    b["id"],
                    {"leave_home_alert_sent": True, "status": "in_queue"},
                )
                if notif:
                    notification_bus.publish_nowait(notif)
                    alerts_sent += 1
        else:
            if arrived and not b.get("doctor_arrival_alert_sent"):
                title = f"Doctor Checked In • {b['hospital_city']}"
                msg = (
                    f"{b['doctor_name']} has arrived at {b['hospital_name']}, {b['hospital_city']}. "
                    f"OP rounds started (Serving Token #{serving}; your Token #{op_token})."
                )
                tg_ok = await send_telegram_webhook_async(
                    f"*{title}*\n{msg}\nBooking: `{b['booking_code']}`",
                    chat_id=b.get("telegram_chat_id"),
                )
                notif = db.create_notification(
                    booking_id=b["id"],
                    notification_type="doctor_arrived_intercity",
                    title=title,
                    message=msg,
                    telegram_delivered=tg_ok,
                )
                db.update_booking(
                    b["id"],
                    {"doctor_arrival_alert_sent": True, "status": "in_queue"},
                )
                if notif:
                    notification_bus.publish_nowait(notif)
                    alerts_sent += 1

    return alerts_sent


async def _queue_monitor_loop() -> None:
    global _worker_running
    _worker_running = True
    logger.info("Zero-Wait queue monitor worker started (every %ss).", POLL_INTERVAL_SECONDS)
    try:
        while True:
            try:
                await run_queue_check_once()
            except Exception as exc:
                logger.exception("Queue worker iteration failed: %s", exc)
            await asyncio.sleep(max(1, POLL_INTERVAL_SECONDS))
    except asyncio.CancelledError:
        _worker_running = False
        logger.info("Zero-Wait queue monitor worker stopped.")
        raise


@asynccontextmanager
async def lifespan(_: FastAPI):
    global _worker_task
    is_serverless = bool(os.getenv("VERCEL"))
    if not is_serverless:
        _worker_task = asyncio.create_task(_queue_monitor_loop())
    try:
        yield
    finally:
        if _worker_task and not _worker_task.done():
            _worker_task.cancel()
            try:
                await _worker_task
            except asyncio.CancelledError:
                pass
            _worker_task = None


# ---------------------------------------------------------------------------
# FastAPI App & Pydantic Schemas
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Pan-India Zero-Wait Hospital OP & Doctor Availability AI Agent",
    version="1.0.0",
    lifespan=None if os.getenv("VERCEL") else lifespan,
)

frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatTurn(BaseModel):
    role: Literal["user", "model"]
    text: str


class ChatRequest(BaseModel):
    user_message: Optional[str] = None
    message: Optional[str] = None
    current_city: Optional[str] = None
    user_city: Optional[str] = None
    history: list[ChatTurn] = Field(default_factory=list)
    patient_name: str = ""
    patient_phone: str = ""
    telegram_chat_id: Optional[str] = None

    @model_validator(mode="after")
    def validate_message(self) -> "ChatRequest":
        if not (self.user_message or self.message):
            raise ValueError("user_message (or message) is required.")
        return self


class ReceptionUpdateRequest(BaseModel):
    doctor_id: Optional[str] = None
    hospital_name: Optional[str] = None
    city: Optional[str] = None
    doctor_name: Optional[str] = None
    doctor_arrived: Optional[bool] = True
    increment_serving_by: int = 0
    set_serving_token: Optional[int] = None


class LocationResolveRequest(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class Tier1BookingRequest(BaseModel):
    doctor_id: str
    patient_name: str = Field(min_length=2)
    patient_phone: str = Field(min_length=6)
    patient_city: str = "Kurnool"
    telegram_chat_id: Optional[str] = None


class Tier2BookingRequest(BaseModel):
    hospital_name: str
    city: str
    specialty: str = "General Medicine"
    doctor_name: str = ""
    patient_name: str = Field(min_length=2)
    patient_phone: str = Field(min_length=6)
    patient_city: str = "Kurnool"
    telegram_chat_id: Optional[str] = None


class ArrivalToggleRequest(BaseModel):
    arrived: bool


class AdvanceTokenRequest(BaseModel):
    step: int = 1
    set_token: Optional[int] = None


# ---------------------------------------------------------------------------
# Core Required Endpoints
# ---------------------------------------------------------------------------
@app.post("/api/chat")
@app.post("/api/agent/chat")
async def chat_endpoint(req: ChatRequest) -> dict[str, Any]:
    text = (req.user_message or req.message or "").strip()
    city = normalize_city(req.current_city or req.user_city or "Kurnool")
    result = run_agent(
        user_message=text,
        current_city=city,
        history=[t.model_dump() for t in req.history],
        patient_name=req.patient_name,
        patient_phone=req.patient_phone,
        telegram_chat_id=req.telegram_chat_id,
    )
    await run_queue_check_once()
    return result


@app.get("/api/bookings")
async def get_bookings(
    patient_city: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    include_cancelled: bool = Query(default=True),
) -> list[dict[str, Any]]:
    # Serverless-safe queue evaluation on every frontend poll
    await run_queue_check_once()
    rows = db.list_bookings(patient_city=patient_city, status=status)
    if not include_cancelled:
        rows = [b for b in rows if b["status"] != "cancelled"]
    return rows


@app.post("/api/reception/update-status")
async def reception_update_status(body: ReceptionUpdateRequest) -> dict[str, Any]:
    try:
        updated_doc = db.update_reception_status(
            doctor_id=body.doctor_id,
            hospital_name=body.hospital_name,
            city=body.city,
            doctor_name=body.doctor_name,
            doctor_arrived=body.doctor_arrived,
            increment_serving_by=body.increment_serving_by,
            set_serving_token=body.set_serving_token,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    alerts_fired = await run_queue_check_once()
    return {
        "doctor": updated_doc,
        "alerts_triggered": alerts_fired,
    }


# ---------------------------------------------------------------------------
# Discovery, Booking, Notification & Simulator Endpoints (Frontend Support)
# ---------------------------------------------------------------------------
@app.get("/api/health")
async def health() -> dict[str, Any]:
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    return {
        "status": "ok",
        "database_mode": db.mode,
        "gemini_configured": bool(gemini_key) and "your_gemini_api_key" not in gemini_key,
        "gemini_model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        "worker_running": _worker_running,
        "default_city": os.getenv("DEFAULT_USER_CITY", "Kurnool"),
    }


@app.post("/api/location/resolve")
async def resolve_location(body: LocationResolveRequest) -> dict[str, Any]:
    default_city = os.getenv("DEFAULT_USER_CITY", "Kurnool")
    if body.latitude is None or body.longitude is None:
        return {"city": default_city, "detected": False, "source": "default_fallback"}

    nearest_city = default_city
    nearest_dist = float("inf")
    for name, (clat, clon) in CITY_CENTROIDS.items():
        d_lat = math.radians(clat - body.latitude)
        d_lon = math.radians(clon - body.longitude)
        a = (
            math.sin(d_lat / 2) ** 2
            + math.cos(math.radians(body.latitude))
            * math.cos(math.radians(clat))
            * math.sin(d_lon / 2) ** 2
        )
        dist = 2 * 6371.0 * math.asin(math.sqrt(a))
        if dist < nearest_dist:
            nearest_dist = dist
            nearest_city = name

    if nearest_dist <= 90.0:
        return {"city": nearest_city, "detected": True, "source": "gps_centroid_match"}
    return {"city": default_city, "detected": False, "source": "out_of_bounds_default_kurnool"}


@app.get("/api/cities")
async def list_cities() -> dict[str, Any]:
    hospitals = db.list_hospitals()
    tier1_cities = sorted({h["city"] for h in hospitals})
    all_cities = list(dict.fromkeys(["Kurnool", *tier1_cities, *CITY_CENTROIDS.keys()]))
    return {
        "cities": all_cities,
        "tier1_cities": tier1_cities,
        "default_city": os.getenv("DEFAULT_USER_CITY", "Kurnool"),
    }


@app.get("/api/hospitals")
async def list_hospitals(
    city: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
) -> list[dict[str, Any]]:
    hospitals = db.list_hospitals(city=city, query=q)
    doctors = db.list_doctors(city=city, hospital_name=q)
    docs_by_hosp: dict[str, list[dict[str, Any]]] = {}
    for d in doctors:
        docs_by_hosp.setdefault(d["hospital_id"], []).append(d)
    return [{**h, "doctors": docs_by_hosp.get(h["id"], [])} for h in hospitals]


@app.get("/api/doctors")
async def list_doctors(
    city: Optional[str] = Query(default=None),
    specialty: Optional[str] = Query(default=None),
    hospital_name: Optional[str] = Query(default=None),
    available_only: bool = Query(default=False),
) -> list[dict[str, Any]]:
    return db.list_doctors(
        city=city,
        hospital_name=hospital_name,
        specialty=specialty,
        available_only=available_only,
    )


@app.post("/api/bookings/tier1")
async def create_tier1_booking(body: Tier1BookingRequest) -> dict[str, Any]:
    try:
        booking = db.issue_op_token_tier1(
            doctor_id=body.doctor_id,
            patient_name=body.patient_name,
            patient_phone=body.patient_phone,
            patient_city=body.patient_city,
            telegram_chat_id=body.telegram_chat_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    _emit_post_booking_alerts(booking)
    await run_queue_check_once()
    return next((b for b in db.list_bookings() if b["id"] == booking["id"]), booking)


@app.post("/api/bookings/tier2")
async def create_tier2_booking(body: Tier2BookingRequest) -> dict[str, Any]:
    tok = set_patient_context(
        current_city=body.patient_city,
        patient_name=body.patient_name,
        patient_phone=body.patient_phone,
        telegram_chat_id=body.telegram_chat_id,
    )
    try:
        res = call_external_hospital_reception(
            city=body.city,
            hospital_name=body.hospital_name,
            patient_name=body.patient_name,
            patient_phone=body.patient_phone,
            doctor_name=body.doctor_name,
            specialty=body.specialty,
        )
        return res["booking"]
    finally:
        reset_patient_context(tok)


@app.patch("/api/bookings/{booking_id}/cancel")
async def cancel_booking(booking_id: str) -> dict[str, str]:
    updated = db.update_booking(booking_id, {"status": "cancelled"})
    if not updated:
        raise HTTPException(status_code=404, detail="Booking not found")
    return {"status": "cancelled"}


@app.get("/api/notifications")
async def get_notifications(unread_only: bool = Query(default=False)) -> list[dict[str, Any]]:
    return db.list_notifications(unread_only=unread_only)


@app.get("/api/notifications/stream")
async def stream_notifications(request: Request) -> StreamingResponse:
    queue = notification_bus.subscribe()

    async def event_generator():
        try:
            yield 'event: connected\ndata: {"status": "listening"}\n\n'
            while True:
                if await request.is_disconnected():
                    break
                try:
                    payload = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"event: alert\ndata: {payload}\n\n"
                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            notification_bus.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.patch("/api/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: str) -> dict[str, bool]:
    ok = db.mark_notification_read(notification_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"is_read": True}


@app.post("/api/ops/doctors/{doctor_id}/arrival")
async def ops_toggle_arrival(doctor_id: str, body: ArrivalToggleRequest) -> dict[str, Any]:
    try:
        doc = db.update_reception_status(doctor_id=doctor_id, doctor_arrived=body.arrived)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    await run_queue_check_once()
    return doc


@app.post("/api/ops/doctors/{doctor_id}/advance-token")
async def ops_advance_token(doctor_id: str, body: AdvanceTokenRequest) -> dict[str, Any]:
    try:
        doc = db.update_reception_status(
            doctor_id=doctor_id,
            doctor_arrived=None,
            increment_serving_by=body.step,
            set_serving_token=body.set_token,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    await run_queue_check_once()
    return doc
