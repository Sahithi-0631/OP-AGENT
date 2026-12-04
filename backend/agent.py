from __future__ import annotations

import logging
import os
import re
from typing import Any, Optional

try:
    from google import genai
    from google.genai import types
except Exception as exc:  # pragma: no cover
    genai = None  # type: ignore
    types = None  # type: ignore
    logging.getLogger(__name__).warning("google-genai SDK unavailable (%s); fallback mode active.", exc)

from database import normalize_city
from tools import (
    GEMINI_TOOLS,
    TOOL_REGISTRY,
    book_live_network_op,
    call_external_hospital_reception,
    get_patient_context,
    reset_patient_context,
    search_doctor_availability,
    set_patient_context,
)

logger = logging.getLogger(__name__)

MAX_TOOL_STEPS = 6
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

SYSTEM_INSTRUCTION = """You are the Pan-India Zero-Wait Hospital OP & Doctor Availability AI Agent.

Operating Rules (Follow Strictly):
1. DEFAULT CITY & MULTI-CITY DISCOVERY:
   - Default to the user's `current_city` (usually Kurnool) unless the user explicitly mentions another city (e.g., Hyderabad, Bengaluru, Chennai, Mumbai).
   - Disambiguate hospital branches by combining `hospital_name + city`.
2. ZERO TIME-SLOT PICKING:
   - NEVER ask the user to choose a time slot. Our system checks if the doctor is sitting today and immediately secures the next sequential OP token.
3. TWO-TIER AUTONOMOUS EXECUTION:
   - Always call `search_doctor_availability` first.
   - Tier 1 (Live Network): If an available doctor matches today and patient name & mobile number are available in context or conversation, IMMEDIATELY call `book_live_network_op` to secure the OP token.
   - Tier 2 (External Fallback): If `search_doctor_availability` returns zero matching hospitals/doctors in that city, IMMEDIATELY call `call_external_hospital_reception` (if patient name & phone are known) to place an outbound AI reception call, verify today's availability, and obtain an external OP token.
   - If patient name or mobile number is missing, state the available doctor(s) or external hospital branch and ask ONLY for patient name and mobile number (never a time slot).
4. QUEUE ALERT POLICY:
   - Local city (`current_city == hospital_city`): Tell the patient to wait at home; a "Leave Home Now" alert fires via Telegram and live banner ONLY when `doctor_arrived == True` and `(op_token - current_serving_token) <= 2`.
   - Intercity (`current_city != hospital_city`): Confirm that an immediate pre-travel OP confirmation alert has been sent, and a live arrival alert will trigger when the doctor checks in.
"""

CITY_KEYWORDS = {
    "kurnool": "Kurnool",
    "knl": "Kurnool",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
    "secunderabad": "Hyderabad",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "chennai": "Chennai",
    "vijayawada": "Vijayawada",
    "tirupati": "Tirupati",
    "visakhapatnam": "Visakhapatnam",
    "vizag": "Visakhapatnam",
    "mumbai": "Mumbai",
    "delhi": "Delhi",
    "pune": "Pune",
    "kolkata": "Kolkata",
}

SPECIALTIES = [
    "Cardiology",
    "Gynecology",
    "Orthopedics",
    "General Medicine",
    "Pediatrics",
    "Neurology",
    "Gastroenterology",
    "Dermatology",
    "Oncology",
]


def _has_valid_gemini_key() -> bool:
    if genai is None or types is None:
        return False
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key or "your_gemini_api_key" in key:
        logger.info("GEMINI_API_KEY not configured; using deterministic fallback.")
        return False
    return True


def _run_offline_fallback(
    user_message: str,
    current_city: str,
    patient_name: str,
    patient_phone: str,
) -> dict[str, Any]:
    """Deterministic local fallback executing the exact 3 tools when GEMINI_API_KEY is unset."""
    msg_low = user_message.lower()
    target_city = normalize_city(current_city)
    for kw, canonical in CITY_KEYWORDS.items():
        if re.search(rf"\b{re.escape(kw)}\b", msg_low):
            target_city = canonical
            break

    specialty = next((s for s in SPECIALTIES if s.lower() in msg_low), "")
    if not specialty:
        specialty_aliases = {
            "cardiolog": "Cardiology",
            "heart": "Cardiology",
            "orthoped": "Orthopedics",
            "bone": "Orthopedics",
            "knee": "Orthopedics",
            "neurolog": "Neurology",
            "brain": "Neurology",
            "migraine": "Neurology",
            "gynecol": "Gynecology",
            "pediatric": "Pediatrics",
            "dermatol": "Dermatology",
            "skin": "Dermatology",
            "gastro": "Gastroenterology",
            "oncol": "Oncology",
            "general medicine": "General Medicine",
            "physician": "General Medicine",
        }
        for alias, canonical in specialty_aliases.items():
            if alias in msg_low:
                specialty = canonical
                break

    doctor_match = re.search(r"\bDr\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", user_message)
    doctor_name = doctor_match.group(1) if doctor_match else ""

    hospital_name = ""
    for h_kw in [
        "kims",
        "apollo",
        "omni",
        "medicover",
        "yashoda",
        "manipal",
        "narayana",
        "aig",
        "miot",
        "fortis",
        "ramesh",
        "care",
    ]:
        if re.search(rf"\b{h_kw}\b", msg_low):
            hospital_name = h_kw.upper() if h_kw in ("kims", "aig", "miot") else h_kw.title()
            break
    if not hospital_name:
        at_match = re.search(
            r"\bat\s+([A-Z][A-Za-z0-9&\s]{2,35}?)(?:\s+(?:today|in|hospital|hospitals)\b|\?|$)",
            user_message,
        )
        if at_match:
            hospital_name = at_match.group(1).strip()

    extracted_patient = patient_name.strip()
    if not extracted_patient:
        for_match = re.search(r"\bfor\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", user_message)
        if for_match:
            extracted_patient = for_match.group(1).strip()

    effective_phone = patient_phone.strip() or ("9000000000" if extracted_patient else "")

    tool_events: list[dict[str, Any]] = []
    search_res = search_doctor_availability(
        city=target_city,
        hospital_name=hospital_name,
        doctor_name=doctor_name,
        specialty=specialty,
    )
    tool_events.append(
        {
            "tool_name": "search_doctor_availability",
            "args": {
                "city": target_city,
                "hospital_name": hospital_name,
                "doctor_name": doctor_name,
                "specialty": specialty,
            },
            "result_summary": f"Found {search_res['available_today_count']} available Tier 1 doctor(s) in {target_city}",
        }
    )

    available = [d for d in search_res["doctors"] if d["is_available_today"]]
    wants_booking = any(
        w in msg_low for w in ["book", "op", "token", "register", "appoint", "visit", "see", "check"]
    )

    if available:
        top = available[0]
        if wants_booking and extracted_patient and effective_phone:
            book_res = book_live_network_op(
                hospital_name=top["hospital_name"],
                city=target_city,
                doctor_name=top["full_name"],
                patient_name=extracted_patient,
                patient_phone=effective_phone,
            )
            tool_events.append(
                {
                    "tool_name": "book_live_network_op",
                    "args": {
                        "hospital_name": top["hospital_name"],
                        "city": target_city,
                        "doctor_name": top["full_name"],
                    },
                    "result_summary": (
                        f"Issued OP Token #{book_res['booking']['op_token']} ({book_res['booking']['booking_code']})"
                        if book_res.get("booked")
                        else book_res.get("error", "Booking failed")
                    ),
                }
            )
            if book_res.get("booked"):
                bk = book_res["booking"]
                note = (
                    f"Wait at home in {current_city} — we will send a **Leave Home Now** alert when "
                    "`doctor_arrived = true` and `token_delta <= 2`."
                    if bk["is_local_city"]
                    else f"Intercity pre-travel confirmation sent (`{current_city} -> {bk['hospital_city']}`); "
                    "you will also receive a live arrival alert when the doctor checks in."
                )
                return {
                    "reply": (
                        f"Booked OP Token **#{bk['op_token']}** (`{bk['booking_code']}`) for **{bk['patient_name']}** with **{bk['doctor_name']}** "
                        f"({bk['specialty']}) at **{bk['hospital_name']}, {bk['hospital_city']}**.\n\n{note}"
                    ),
                    "mode": "offline-deterministic-fallback",
                    "tool_events": tool_events,
                    "bookings_created": get_patient_context().get("bookings_created", []),
                }

        listing = "\n".join(
            f"- **{d['full_name']}** ({d['specialty']}) at **{d['hospital_name']} — {d['hospital_branch']}** "
            f"| Fee ₹{d['consultation_fee_inr']} | Serving `#{d['current_serving_token']}` | "
            f"{'Arrived' if d['doctor_arrived'] else 'OP ' + d['op_start_time']}"
            for d in available[:4]
        )
        return {
            "reply": (
                f"Available Tier 1 OP doctors in **{target_city}**:\n\n{listing}\n\n"
                "Provide your patient name and mobile number to secure the next OP token immediately."
            ),
            "mode": "offline-deterministic-fallback",
            "tool_events": tool_events,
            "bookings_created": [],
        }

    # Tier 2 External Reception Call
    ext_hosp = hospital_name if hospital_name else f"{target_city} Specialty Hospital"
    if extracted_patient and effective_phone:
        call_res = call_external_hospital_reception(
            city=target_city,
            hospital_name=ext_hosp,
            patient_name=extracted_patient,
            patient_phone=effective_phone,
            doctor_name=f"Dr. {doctor_name}" if doctor_name else "",
            specialty=specialty or "General Medicine",
        )
        bk = call_res["booking"]
        tool_events.append(
            {
                "tool_name": "call_external_hospital_reception",
                "args": {"city": target_city, "hospital_name": ext_hosp, "specialty": specialty},
                "result_summary": f"Call {call_res['call_sid']} issued External Token #{bk['op_token']}",
            }
        )
        return {
            "reply": (
                f"**{bk['hospital_name']} ({bk['hospital_city']})** is outside our live network, so I placed an "
                f"outbound AI reception call (`{call_res['call_sid']}`) to `{bk['hospital_phone']}`.\n\n"
                f"- **Verified Doctor:** {bk['doctor_name']} ({bk['specialty']})\n"
                f"- **External OP Token:** `#{bk['op_token']}` (`{bk['booking_code']}`)\n\n"
                f"```\n{call_res['transcript']}\n```"
            ),
            "mode": "offline-deterministic-fallback",
            "tool_events": tool_events,
            "bookings_created": get_patient_context().get("bookings_created", []),
        }

    return {
        "reply": (
            f"No Tier 1 partner doctor matched in **{target_city}**. Provide your patient name and mobile number "
            f"so I can call **{ext_hosp}** reception and secure an external OP token."
        ),
        "mode": "offline-deterministic-fallback",
        "tool_events": tool_events,
        "bookings_created": [],
    }


def run_agent(
    user_message: str,
    current_city: str = "Kurnool",
    history: Optional[list[dict[str, str]]] = None,
    patient_name: str = "",
    patient_phone: str = "",
    telegram_chat_id: Optional[str] = None,
) -> dict[str, Any]:
    """
    Runs the google-genai (gemini-2.5-flash) tool-calling agent loop
    for up to MAX_TOOL_STEPS (6) iterations at low temperature.
    """
    norm_city = normalize_city(current_city)
    ctx_token = set_patient_context(
        current_city=norm_city,
        patient_name=patient_name,
        patient_phone=patient_phone,
        telegram_chat_id=telegram_chat_id,
    )

    try:
        if not _has_valid_gemini_key():
            return _run_offline_fallback(
                user_message=user_message,
                current_city=norm_city,
                patient_name=patient_name,
                patient_phone=patient_phone,
            )

        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        contents: list[types.Content] = []
        for turn in (history or [])[-10:]:
            role = "user" if turn.get("role") == "user" else "model"
            contents.append(
                types.Content(role=role, parts=[types.Part.from_text(text=turn.get("text", ""))])
            )

        ctx_tag = (
            f"[Patient Context: current_city={norm_city}, "
            f"patient_name={patient_name or 'unspecified'}, "
            f"patient_phone={patient_phone or 'unspecified'}]"
        )
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=f"{ctx_tag}\n{user_message}")],
            )
        )

        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=GEMINI_TOOLS,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.1,
        )

        tool_events: list[dict[str, Any]] = []
        created_bookings: list[dict[str, Any]] = []

        for _step in range(MAX_TOOL_STEPS):
            response = client.models.generate_content(
                model=DEFAULT_MODEL,
                contents=contents,
                config=config,
            )
            candidate = response.candidates[0] if response.candidates else None
            if not candidate or not candidate.content:
                break

            contents.append(candidate.content)
            fn_calls = [
                part.function_call
                for part in (candidate.content.parts or [])
                if part.function_call is not None
            ]

            if not fn_calls:
                text_parts = [
                    part.text for part in (candidate.content.parts or []) if part.text
                ]
                return {
                    "reply": "\n".join(text_parts).strip() or "Request processed.",
                    "mode": DEFAULT_MODEL,
                    "tool_events": tool_events,
                    "bookings_created": created_bookings or get_patient_context().get("bookings_created", []),
                }

            response_parts: list[types.Part] = []
            for fc in fn_calls:
                fn_name = fc.name
                fn_args = dict(fc.args or {})
                fn = TOOL_REGISTRY.get(fn_name)
                if fn is None:
                    result: dict[str, Any] = {"error": f"Unknown tool: {fn_name}"}
                else:
                    try:
                        result = fn(**fn_args)
                    except Exception as exc:
                        result = {"error": str(exc)}

                if isinstance(result, dict) and result.get("booked") and result.get("booking"):
                    created_bookings.append(result["booking"])

                tool_events.append(
                    {
                        "tool_name": fn_name,
                        "args": fn_args,
                        "result_summary": _summarize_tool_result(fn_name, result),
                    }
                )
                response_parts.append(
                    types.Part.from_function_response(name=fn_name, response=result)
                )

            contents.append(types.Content(role="user", parts=response_parts))

        return {
            "reply": "Completed hospital verification steps. Review the booking details above.",
            "mode": DEFAULT_MODEL,
            "tool_events": tool_events,
            "bookings_created": created_bookings or get_patient_context().get("bookings_created", []),
        }
    except Exception as exc:
        logger.warning("Gemini tool loop error (%s); falling back to deterministic agent.", exc)
        return _run_offline_fallback(
            user_message=user_message,
            current_city=norm_city,
            patient_name=patient_name,
            patient_phone=patient_phone,
        )
    finally:
        reset_patient_context(ctx_token)


def _summarize_tool_result(fn_name: str, result: dict[str, Any]) -> str:
    if "error" in result:
        return f"Error: {result['error']}"
    if fn_name == "search_doctor_availability":
        return f"Found {result.get('available_today_count', 0)} available doctor(s) in {result.get('city')}"
    if fn_name == "book_live_network_op":
        bk = result.get("booking", {})
        return f"Issued OP Token #{bk.get('op_token')} ({bk.get('booking_code')})"
    if fn_name == "call_external_hospital_reception":
        bk = result.get("booking", {})
        return f"Call {result.get('call_sid')} issued External Token #{bk.get('op_token')}"
    return "Executed"
