import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from google.genai import types

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from database import db
from main import app
from tools import (
    GEMINI_TOOLS,
    book_live_network_op,
    call_external_hospital_reception,
    search_doctor_availability,
)


@pytest.fixture(autouse=True)
def clean_db():
    db.reset_local_state()
    yield
    db.reset_local_state()


def test_gemini_tool_declarations_valid():
    config = types.GenerateContentConfig(
        tools=GEMINI_TOOLS,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        temperature=0.1,
    )
    assert config.tools == GEMINI_TOOLS


def test_search_and_branch_disambiguation():
    knl = search_doctor_availability(city="Kurnool", hospital_name="KIMS")
    assert knl["total_matches"] == 2
    assert all(d["hospital_city"] == "Kurnool" for d in knl["doctors"])

    hyd = search_doctor_availability(city="Hyderabad", hospital_name="KIMS")
    assert hyd["total_matches"] == 1
    assert hyd["doctors"][0]["hospital_branch"] == "Secunderabad"


def test_chat_endpoint_defaults_to_current_city_and_books_instantly():
    with TestClient(app) as client:
        res = client.post(
            "/api/chat",
            json={
                "user_message": "Book Cardiology OP at KIMS",
                "current_city": "Kurnool",
                "patient_name": "Sai Kiran",
                "patient_phone": "9876543210",
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert len(data["bookings_created"]) == 1
        bk = data["bookings_created"][0]
        assert bk["hospital_city"] == "Kurnool"
        assert bk["booking_tier"] == "tier1_network"
        assert bk["op_token"] == 3


def test_reception_update_triggers_leave_home_now_only_when_arrived_and_within_2():
    """
    Dr. Venkata Rao (Omni Hospitals, Kurnool):
    doctor_arrived=True, current_serving_token=7, last_issued_token=10.
    Booking issues Token #11 (delta=4) -> NO leave_home_now alert yet.
    Increment serving to 9 (delta=2) -> leave_home_now FIRES!
    """
    with TestClient(app) as client:
        bk = client.post(
            "/api/bookings/tier1",
            json={
                "doctor_id": "aaaa1111-1111-1111-1111-111111111103",
                "patient_name": "Sai Kiran",
                "patient_phone": "9876543210",
                "patient_city": "Kurnool",
            },
        ).json()
        assert bk["op_token"] == 11
        assert bk["alert_statuses"]["leave_home_alert_sent"] is False

        # Increment serving by 1 -> token 8 (delta = 3 -> still no alert)
        up1 = client.post(
            "/api/reception/update-status",
            json={
                "hospital_name": "Omni",
                "city": "Kurnool",
                "doctor_name": "Venkata Rao",
                "doctor_arrived": True,
                "increment_serving_by": 1,
            },
        ).json()
        assert up1["doctor"]["current_serving_token"] == 8
        assert up1["alerts_triggered"] == 0

        # Increment serving by 1 -> token 9 (delta = 2 -> fires Leave Home Now!)
        up2 = client.post(
            "/api/reception/update-status",
            json={
                "hospital_name": "Omni",
                "city": "Kurnool",
                "doctor_name": "Venkata Rao",
                "doctor_arrived": True,
                "increment_serving_by": 1,
            },
        ).json()
        assert up2["doctor"]["current_serving_token"] == 9
        assert up2["alerts_triggered"] == 1

        bookings = client.get("/api/bookings").json()
        assert bookings[0]["alert_statuses"]["leave_home_alert_sent"] is True


def test_local_booking_waits_for_doctor_arrival_before_leave_home_alert():
    """Dr. Raghavendra Reddy starts with doctor_arrived=False, serving=0, issued=2."""
    with TestClient(app) as client:
        bk = client.post(
            "/api/bookings/tier1",
            json={
                "doctor_id": "aaaa1111-1111-1111-1111-111111111101",
                "patient_name": "Lakshmi",
                "patient_phone": "9848012345",
                "patient_city": "Kurnool",
            },
        ).json()
        assert bk["op_token"] == 3

        # Serving=1 while doctor_arrived=False -> must NOT trigger Leave Home Now
        up1 = client.post(
            "/api/reception/update-status",
            json={
                "doctor_id": "aaaa1111-1111-1111-1111-111111111101",
                "doctor_arrived": False,
                "set_serving_token": 1,
            },
        ).json()
        assert up1["alerts_triggered"] == 0

        # Doctor arrives -> fires Leave Home Now immediately
        up2 = client.post(
            "/api/reception/update-status",
            json={
                "doctor_id": "aaaa1111-1111-1111-1111-111111111101",
                "doctor_arrived": True,
            },
        ).json()
        assert up2["alerts_triggered"] == 1


def test_intercity_booking_and_arrival_alert():
    with TestClient(app) as client:
        res = client.post(
            "/api/chat",
            json={
                "user_message": "Book Neurology OP at KIMS Hyderabad",
                "current_city": "Kurnool",
                "patient_name": "Ramesh Babu",
                "patient_phone": "9123456789",
            },
        )
        assert res.status_code == 200
        bk = res.json()["bookings_created"][0]
        assert bk["hospital_city"] == "Hyderabad"
        assert bk["is_local_city"] is False
        assert bk["alert_statuses"]["intercity_confirm_sent"] is True
        assert bk["alert_statuses"]["doctor_arrival_alert_sent"] is False

        # Doctor checks in at Hyderabad -> triggers doctor_arrived_intercity alert
        up = client.post(
            "/api/reception/update-status",
            json={
                "hospital_name": "KIMS",
                "city": "Hyderabad",
                "doctor_name": "Madhukar Kulkarni",
                "doctor_arrived": True,
            },
        ).json()
        assert up["alerts_triggered"] == 1


def test_tier2_external_reception_call_tool_and_chat():
    with TestClient(app) as client:
        res = client.post(
            "/api/chat",
            json={
                "user_message": "Book Orthopedics at MIOT International Chennai",
                "current_city": "Kurnool",
                "patient_name": "Anitha Rao",
                "patient_phone": "9988776655",
            },
        )
        assert res.status_code == 200
        bk = res.json()["bookings_created"][0]
        assert bk["booking_tier"] == "tier2_external"
        assert bk["hospital_city"] == "Chennai"
        assert bk["external_call_sid"].startswith("CALL-")
        assert "Receptionist:" in bk["external_call_transcript"]

        # Direct function test as well
        direct = call_external_hospital_reception(
            city="Chennai",
            hospital_name="Apollo Hospitals",
            patient_name="Suresh",
            patient_phone="9000112233",
            specialty="Cardiology",
        )
        assert direct["booked"] is True
        assert direct["booking"]["op_token"] >= 8


def test_aig_hyderabad_natural_prompt_extracts_patient_and_books_tier2():
    with TestClient(app) as client:
        res = client.post(
            "/api/chat",
            json={
                "user_message": "Is Dr. Meera Nair available at AIG Hospitals Hyderabad today? Book an OP for Ramesh",
                "current_city": "Kurnool",
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert len(data["bookings_created"]) == 1
        bk = data["bookings_created"][0]
        assert bk["patient_name"] == "Ramesh"
        assert bk["hospital_city"] == "Hyderabad"
        assert "AIG Hospitals" in bk["hospital_name"]
        assert bk["booking_tier"] == "tier2_external"
        assert bk["tier"] == "Tier-2 Call"

        # Confirm Tier-2 booking appears in GET /api/bookings
        active_bookings = client.get("/api/bookings").json()
        assert len(active_bookings) == 1
        assert active_bookings[0]["tier"] == "Tier-2 Call"


def test_all_20_kurnool_hospitals_seeded():
    with TestClient(app) as client:
        knl_hospitals = client.get("/api/hospitals", params={"city": "Kurnool"}).json()
        names = {h["name"] for h in knl_hospitals}
        expected = {
            "KIMS Hospital",
            "Medicover Hospitals",
            "OMNI Hospitals",
            "Gowri Gopal Hospital",
            "Aakash Hospitals",
            "Amrutha Heart Hospital",
            "Agraseni Super Speciality Hospital",
            "Kurnool Rainbow Hospitals",
            "Ankura Apex Hospital",
            "Sree Ashwini Hospitals",
            "Thungabhadra Hospital",
            "Sri Sahasra Hospital",
            "Aarka Hospital",
            "Maya's Multispeciality Hospital",
            "Yashoda Specialty Clinic",
            "Modern Eye Hospital",
            "Swami Super Speciality Netralayam",
            "Bone Eye & Trauma Care",
            "R R Hospitals",
            "GVR Children Hospital",
        }
        assert expected.issubset(names)
        assert len(knl_hospitals) == 20


def test_vercel_entrypoint_and_serverless_get_bookings_queue_check():
    root_dir = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root_dir))
    from api.index import app as vercel_app

    with TestClient(vercel_app) as client:
        # Book local OP with Dr. Raghavendra Reddy (Token #3, initially arrived=False)
        bk = client.post(
            "/api/bookings/tier1",
            json={
                "doctor_id": "aaaa1111-1111-1111-1111-111111111101",
                "patient_name": "Kiran",
                "patient_phone": "9876500000",
                "patient_city": "Kurnool",
            },
        ).json()
        assert bk["op_token"] == 3

        # Simulate DB state changing directly (as if updated externally on serverless without background thread)
        db.update_reception_status(
            doctor_id="aaaa1111-1111-1111-1111-111111111101",
            doctor_arrived=True,
            set_serving_token=1,
        )

        # Polling GET /api/bookings must evaluate thresholds and trigger Leave Home Now immediately
        bookings = client.get("/api/bookings").json()
        assert bookings[0]["alert_statuses"]["leave_home_alert_sent"] is True
        notifs = client.get("/api/notifications").json()
        assert any(n["notification_type"] == "leave_home_now" for n in notifs)

