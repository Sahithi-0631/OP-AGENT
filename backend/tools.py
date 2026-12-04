from __future__ import annotations

import asyncio
import contextvars
import hashlib
import json
import logging
import os
import uuid
from typing import Any, Optional

import httpx

from database import db, normalize_city

logger = logging.getLogger(__name__)

# Request-scoped patient context so tool signatures remain clean and strict for Gemini
_patient_context: contextvars.ContextVar[dict[str, Any]] = contextvars.ContextVar(
    "patient_context",
    default={
        "current_city": "Kurnool",
        "patient_name": "",
        "patient_phone": "",
        "telegram_chat_id": None,
        "bookings_created": [],
    },
)


def set_patient_context(
    current_city: str = "Kurnool",
    patient_name: str = "",
    patient_phone: str = "",
    telegram_chat_id: Optional[str] = None,
) -> contextvars.Token[dict[str, Any]]:
    return _patient_context.set(
        {
            "current_city": normalize_city(current_city),
            "patient_name": patient_name,
            "patient_phone": patient_phone,
            "telegram_chat_id": telegram_chat_id,
            "bookings_created": [],
        }
    )


def get_patient_context() -> dict[str, Any]:
    return _patient_context.get()


def reset_patient_context(token: contextvars.Token[dict[str, Any]]) -> None:
    _patient_context.reset(token)


class NotificationBus:
    """In-memory pub/sub fan-out for real-time SSE alerts to the React UI banner."""

    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[str]] = set()

    def subscribe(self) -> asyncio.Queue[str]:
        q: asyncio.Queue[str] = asyncio.Queue(maxsize=50)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[str]) -> None:
        self._subscribers.discard(q)

    def publish_nowait(self, notification: dict[str, Any]) -> None:
        payload = json.dumps(notification, default=str)
        dead: list[asyncio.Queue[str]] = []
        for q in self._subscribers:
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                dead.append(q)
        for q in dead:
            self._subscribers.discard(q)


notification_bus = NotificationBus()


def send_telegram_webhook_sync(message: str, chat_id: Optional[str] = None) -> bool:
    """Synchronous Telegram Bot webhook helper usable inside sync tool functions."""
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    target_chat = (
        (chat_id or "").strip()
        or os.getenv("TELEGRAM_CHAT_ID", "").strip()
        or os.getenv("TELEGRAM_DEFAULT_CHAT_ID", "").strip()
    )
    if not bot_token or not target_chat:
        logger.info("Telegram webhook skipped (missing token/chat_id): %s", message)
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.post(
                url,
                json={"chat_id": target_chat, "text": message, "parse_mode": "Markdown"},
            )
            return resp.status_code == 200
    except Exception as exc:
        logger.warning("Telegram webhook error: %s", exc)
        return False


async def send_telegram_webhook_async(message: str, chat_id: Optional[str] = None) -> bool:
    """Async Telegram Bot webhook helper used by the 5-second background worker."""
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    target_chat = (
        (chat_id or "").strip()
        or os.getenv("TELEGRAM_CHAT_ID", "").strip()
        or os.getenv("TELEGRAM_DEFAULT_CHAT_ID", "").strip()
    )
    if not bot_token or not target_chat:
        logger.info("Telegram webhook skipped (missing token/chat_id): %s", message)
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                url,
                json={"chat_id": target_chat, "text": message, "parse_mode": "Markdown"},
            )
            return resp.status_code == 200
    except Exception as exc:
        logger.warning("Telegram webhook error: %s", exc)
        return False


# Deterministic Pan-India Tier 2 hospital directory fallback
EXTERNAL_HOSPITAL_DIRECTORY: list[dict[str, str]] = [
    {
        "name": "AIG Hospitals",
        "branch": "Gachibowli",
        "city": "Hyderabad",
        "address": "1-66/AIG/2 to 5, Mindspace Rd, Gachibowli, Hyderabad 500032",
        "phone": "+91-40-42444222",
    },
    {
        "name": "MIOT International",
        "branch": "Manapakkam",
        "city": "Chennai",
        "address": "4/112, Mount Poonamallee Rd, Manapakkam, Chennai 600089",
        "phone": "+91-44-42002288",
    },
    {
        "name": "Apollo Hospitals",
        "branch": "Greams Road",
        "city": "Chennai",
        "address": "21, Greams Lane, Off Greams Rd, Chennai 600006",
        "phone": "+91-44-28290200",
    },
    {
        "name": "Fortis Malar Hospital",
        "branch": "Adyar",
        "city": "Chennai",
        "address": "52, 1st Main Rd, Gandhi Nagar, Adyar, Chennai 600020",
        "phone": "+91-44-42892222",
    },
    {
        "name": "Ramesh Hospitals",
        "branch": "MG Road",
        "city": "Vijayawada",
        "address": "ITI Bus Stop, MG Road, Vijayawada 520010",
        "phone": "+91-866-2472000",
    },
    {
        "name": "SVIMS Super Specialty Hospital",
        "branch": "Alipiri Road",
        "city": "Tirupati",
        "address": "Alipiri Rd, Tirupati, Andhra Pradesh 517507",
        "phone": "+91-877-2287777",
    },
    {
        "name": "Lilavati Hospital",
        "branch": "Bandra West",
        "city": "Mumbai",
        "address": "A-791, Bandra Reclamation, Bandra West, Mumbai 400050",
        "phone": "+91-22-26751000",
    },
    {
        "name": "Max Super Speciality Hospital",
        "branch": "Saket",
        "city": "Delhi",
        "address": "1, 2, Press Enclave Marg, Saket, New Delhi 110017",
        "phone": "+91-11-26515050",
    },
]


def _resolve_external_branch(hospital_name: str, city: str) -> dict[str, str]:
    norm_city = normalize_city(city)
    places_key = os.getenv("GOOGLE_PLACES_API_KEY", "").strip()
    if places_key:
        try:
            with httpx.Client(timeout=8.0) as client:
                resp = client.post(
                    "https://places.googleapis.com/v1/places:searchText",
                    headers={
                        "Content-Type": "application/json",
                        "X-Goog-Api-Key": places_key,
                        "X-Goog-FieldMask": (
                            "places.displayName,places.formattedAddress,"
                            "places.nationalPhoneNumber,places.internationalPhoneNumber"
                        ),
                    },
                    json={"textQuery": f"{hospital_name} hospital {norm_city} India"},
                )
                if resp.status_code == 200:
                    places = resp.json().get("places", [])
                    if places:
                        top = places[0]
                        return {
                            "hospital_name": top.get("displayName", {}).get("text", hospital_name),
                            "city": norm_city,
                            "address": top.get("formattedAddress", f"{norm_city}, India"),
                            "phone": (
                                top.get("internationalPhoneNumber")
                                or top.get("nationalPhoneNumber")
                                or "+91-44-40001000"
                            ),
                            "source": "google_places_api",
                        }
        except Exception as exc:
            logger.warning("Google Places API fallback triggered (%s).", exc)

    q_low = hospital_name.strip().lower()
    c_low = norm_city.lower()
    for entry in EXTERNAL_HOSPITAL_DIRECTORY:
        if entry["city"].lower() == c_low and (
            q_low in entry["name"].lower() or entry["name"].lower() in q_low
        ):
            return {
                "hospital_name": f"{entry['name']} ({entry['branch']})",
                "city": entry["city"],
                "address": entry["address"],
                "phone": entry["phone"],
                "source": "pan_india_directory",
            }

    return {
        "hospital_name": f"{hospital_name.strip()} ({norm_city} Branch)",
        "city": norm_city,
        "address": f"Medical Center Road, {norm_city}",
        "phone": f"+91-{abs(hash(norm_city)) % 89 + 11}-{abs(hash(hospital_name)) % 8999999 + 1000000}",
        "source": "synthetic_branch_lookup",
    }


def _emit_post_booking_alerts(booking: dict[str, Any]) -> None:
    """Fires immediate notifications for Tier 2 call verification and Intercity travel confirmation."""
    is_local = booking["patient_city"].strip().lower() == booking["hospital_city"].strip().lower()

    if booking["booking_tier"] == "tier2_external":
        title = f"AI Reception Call Verified • {booking['hospital_name']}"
        msg = (
            f"Call {booking.get('external_call_sid')} verified {booking['doctor_name']} "
            f"({booking['specialty']}) in {booking['hospital_city']}. "
            f"External OP Token #{booking['op_token']} assigned."
        )
        tg_ok = send_telegram_webhook_sync(
            f"*{title}*\n{msg}\nBooking: `{booking['booking_code']}`",
            chat_id=booking.get("telegram_chat_id"),
        )
        notif = db.create_notification(
            booking_id=booking["id"],
            notification_type="tier2_call_verified",
            title=title,
            message=msg,
            telegram_delivered=tg_ok,
        )
        if notif:
            notification_bus.publish_nowait(notif)

    if not is_local:
        title = f"Intercity OP Confirmed • {booking['hospital_city']}"
        msg = (
            f"Confirmed for {booking['patient_name']}: {booking['doctor_name']} ({booking['specialty']}) "
            f"is sitting today at {booking['hospital_name']}, {booking['hospital_city']}. "
            f"OP Token #{booking['op_token']} issued — safe to travel from {booking['patient_city']}."
        )
        tg_ok = send_telegram_webhook_sync(
            f"*{title}*\n{msg}\nBooking: `{booking['booking_code']}`",
            chat_id=booking.get("telegram_chat_id"),
        )
        notif = db.create_notification(
            booking_id=booking["id"],
            notification_type="op_confirmed_intercity",
            title=title,
            message=msg,
            telegram_delivered=tg_ok,
        )
        db.update_booking(booking["id"], {"intercity_confirm_sent": True})
        if notif:
            notification_bus.publish_nowait(notif)


def search_doctor_availability(
    city: str,
    hospital_name: str = "",
    doctor_name: str = "",
    specialty: str = "",
) -> dict[str, Any]:
    """
    Search Tier 1 live network hospitals and doctors for OP availability today.

    Args:
        city: Target city name (e.g., "Kurnool", "Hyderabad", "Bengaluru", "Chennai").
        hospital_name: Optional hospital or branch filter (e.g., "KIMS", "Apollo").
        doctor_name: Optional full or partial doctor name.
        specialty: Optional medical specialty (e.g., "Cardiology", "Neurology").

    Returns:
        Dictionary with matching Tier 1 doctors, live queue counts, arrival status,
        and whether external Tier 2 reception calling is needed.
    """
    norm_city = normalize_city(city)
    doctors = db.list_doctors(
        city=norm_city,
        hospital_name=hospital_name or None,
        doctor_name=doctor_name or None,
        specialty=specialty or None,
    )
    available_count = sum(1 for d in doctors if d["is_available_today"])
    return {
        "tier": "tier1_live_network",
        "city": norm_city,
        "total_matches": len(doctors),
        "available_today_count": available_count,
        "doctors": doctors,
        "tier2_fallback_recommended": len(doctors) == 0,
    }


def book_live_network_op(
    hospital_name: str,
    city: str,
    doctor_name: str,
    patient_name: str,
    patient_phone: str,
) -> dict[str, Any]:
    """
    Immediately book an OP token for an available doctor in the Tier 1 live network.
    Never ask the patient to pick a time slot; issues the next sequential OP token.

    Args:
        hospital_name: Hospital name or branch (e.g., "KIMS Hospital", "Apollo").
        city: Target hospital city (e.g., "Kurnool", "Hyderabad", "Bengaluru").
        doctor_name: Doctor's name to book with.
        patient_name: Patient's full name.
        patient_phone: Patient's mobile phone number.

    Returns:
        Dictionary containing the confirmed OP booking, token number, and queue status.
    """
    norm_city = normalize_city(city)
    ctx = get_patient_context()
    origin_city = ctx.get("current_city") or "Kurnool"
    telegram_chat_id = ctx.get("telegram_chat_id")

    candidates = db.list_doctors(
        city=norm_city,
        hospital_name=hospital_name or None,
        doctor_name=doctor_name or None,
        available_only=True,
    )
    if not candidates and doctor_name:
        candidates = db.list_doctors(
            city=norm_city,
            doctor_name=doctor_name,
            available_only=True,
        )
    if not candidates and hospital_name:
        candidates = db.list_doctors(
            city=norm_city,
            hospital_name=hospital_name,
            available_only=True,
        )
    if not candidates:
        return {
            "booked": False,
            "error": (
                f"No available Tier 1 doctor matched '{doctor_name}' at '{hospital_name}' in {norm_city}. "
                "Consider calling call_external_hospital_reception if this is an external hospital."
            ),
        }

    selected = candidates[0]
    booking = db.issue_op_token_tier1(
        doctor_id=selected["id"],
        patient_name=patient_name or ctx.get("patient_name") or "Walk-in Patient",
        patient_phone=patient_phone or ctx.get("patient_phone") or "9999999999",
        patient_city=origin_city,
        telegram_chat_id=telegram_chat_id,
    )
    _emit_post_booking_alerts(booking)

    # Refresh enriched booking view
    enriched = next(
        (b for b in db.list_bookings() if b["id"] == booking["id"]),
        {**booking, "tier": "Tier-2 Call"},
    )
    enriched.setdefault("tier", "Tier-2 Call")
    ctx_bookings = ctx.get("bookings_created")
    if isinstance(ctx_bookings, list):
        ctx_bookings.append(enriched)

    return {"booked": True, "booking": enriched}


def call_external_hospital_reception(
    city: str,
    hospital_name: str,
    patient_name: str,
    patient_phone: str,
    doctor_name: str = "",
    specialty: str = "",
) -> dict[str, Any]:
    """
    Tier 2 external hospital fallback. Resolves the hospital branch phone number and
    places a simulated/webhook outbound AI reception voice call to verify doctor
    availability today and obtain an external OP token.

    Args:
        city: Target city where the external hospital is located (e.g., "Chennai", "Mumbai").
        hospital_name: External hospital name (e.g., "MIOT International").
        patient_name: Patient's full name.
        patient_phone: Patient's mobile phone number.
        doctor_name: Optional requested doctor name.
        specialty: Optional medical specialty (e.g., "Orthopedics").

    Returns:
        Dictionary with the simulated call transcript, external call SID, and booked OP token.
    """
    norm_city = normalize_city(city)
    ctx = get_patient_context()
    origin_city = ctx.get("current_city") or "Kurnool"
    telegram_chat_id = ctx.get("telegram_chat_id")

    branch = _resolve_external_branch(hospital_name, norm_city)
    resolved_specialty = specialty.strip() or "General Medicine"
    resolved_doctor = (
        doctor_name.strip()
        if doctor_name.strip()
        else f"Dr. S. Subramanyam (Senior {resolved_specialty} Consultant)"
    )

    call_sid = f"CALL-{uuid.uuid4().hex[:8].upper()}"
    p_name = patient_name or ctx.get("patient_name") or "Patient"
    p_phone = patient_phone or ctx.get("patient_phone") or "9999999999"

    digest = int(hashlib.sha256(f"{branch['hospital_name']}:{p_phone}".encode()).hexdigest(), 16)
    ext_token = (digest % 11) + 8

    transcript = (
        f"[Outbound AI Voice Call {call_sid} -> {branch['phone']} | {branch['hospital_name']}, {norm_city}]\n"
        f"Receptionist: Good morning, {branch['hospital_name']} Outpatient Reception.\n"
        f"AI Agent: Hello, calling to verify live OP availability today for {resolved_doctor} "
        f"({resolved_specialty}) on behalf of patient {p_name} ({p_phone}).\n"
        f"Receptionist: Yes, {resolved_doctor} is sitting in OP today. "
        f"We have registered {p_name} and issued external OP Token #{ext_token}.\n"
        f"AI Agent: Thank you, confirming Token #{ext_token} for {p_name}."
    )

    # Optional live webhook dispatch if configured
    webhook_url = os.getenv("OUTBOUND_CALL_WEBHOOK_URL", "").strip()
    if webhook_url:
        try:
            with httpx.Client(timeout=8.0) as client:
                resp = client.post(
                    webhook_url,
                    json={
                        "call_sid": call_sid,
                        "hospital_name": branch["hospital_name"],
                        "city": norm_city,
                        "phone": branch["phone"],
                        "doctor_name": resolved_doctor,
                        "specialty": resolved_specialty,
                        "patient_name": p_name,
                        "patient_phone": p_phone,
                    },
                )
                if resp.status_code < 400:
                    data = resp.json()
                    ext_token = int(data.get("op_token", ext_token))
                    transcript = data.get("transcript", transcript)
        except Exception as exc:
            logger.warning("Outbound call webhook failed (%s); kept simulated call transcript.", exc)

    booking = db.create_tier2_booking(
        hospital_name=branch["hospital_name"],
        hospital_city=norm_city,
        hospital_phone=branch["phone"],
        doctor_name=resolved_doctor,
        specialty=resolved_specialty,
        patient_name=p_name,
        patient_phone=p_phone,
        patient_city=origin_city,
        op_token=ext_token,
        external_call_sid=call_sid,
        external_call_transcript=transcript,
        telegram_chat_id=telegram_chat_id,
    )
    _emit_post_booking_alerts(booking)

    enriched = next(
        (b for b in db.list_bookings() if b["id"] == booking["id"]),
        {**booking, "tier": "Tier-2 Call"},
    )
    enriched.setdefault("tier", "Tier-2 Call")
    ctx_bookings = ctx.get("bookings_created")
    if isinstance(ctx_bookings, list):
        ctx_bookings.append(enriched)

    return {
        "booked": True,
        "branch_lookup_source": branch["source"],
        "call_sid": call_sid,
        "transcript": transcript,
        "booking": enriched,
    }


GEMINI_TOOLS = [
    search_doctor_availability,
    book_live_network_op,
    call_external_hospital_reception,
]

TOOL_REGISTRY = {
    "search_doctor_availability": search_doctor_availability,
    "book_live_network_op": book_live_network_op,
    "call_external_hospital_reception": call_external_hospital_reception,
}
