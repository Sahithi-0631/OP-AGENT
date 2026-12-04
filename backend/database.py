from __future__ import annotations

import copy
import logging
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv

try:
    from supabase import Client, create_client
except Exception:  # pragma: no cover
    Client = Any  # type: ignore
    create_client = None  # type: ignore

logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)
else:
    load_dotenv()

_BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SQLITE_PATH = (
    Path("/tmp/local_op_agent.db")
    if os.getenv("VERCEL") or not os.access(_BASE_DIR, os.W_OK)
    else _BASE_DIR / "local_op_agent.db"
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_city(raw_city: Optional[str], default: str = "Kurnool") -> str:
    if not raw_city or not raw_city.strip():
        return default
    aliases = {
        "bangalore": "Bengaluru",
        "bengaluru": "Bengaluru",
        "hyd": "Hyderabad",
        "hyderabad": "Hyderabad",
        "secunderabad": "Hyderabad",
        "kurnool": "Kurnool",
        "knl": "Kurnool",
        "chennai": "Chennai",
        "madras": "Chennai",
        "vizag": "Visakhapatnam",
        "visakhapatnam": "Visakhapatnam",
        "vijayawada": "Vijayawada",
        "tirupati": "Tirupati",
        "mumbai": "Mumbai",
        "delhi": "Delhi",
        "pune": "Pune",
        "kolkata": "Kolkata",
    }
    cleaned = raw_city.strip()
    return aliases.get(cleaned.lower(), cleaned.title())


SEED_HOSPITALS: list[dict[str, Any]] = [
    # Kurnool (Default Local City — 20 Major Hospitals)
    {
        "id": "11111111-1111-1111-1111-111111111101",
        "name": "KIMS Hospital",
        "branch_name": "Joharapuram Road",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Survey No 42, Joharapuram Rd, Kurnool 518002",
        "phone": "+91-8518-277700",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111102",
        "name": "OMNI Hospitals",
        "branch_name": "Kothapeta",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "46/679, Kothapeta Main Rd, Kurnool 518001",
        "phone": "+91-8518-229900",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111103",
        "name": "Medicover Hospitals",
        "branch_name": "Edururu",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "NH-44, Edururu, Kurnool 518003",
        "phone": "+91-8518-681000",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111104",
        "name": "Gowri Gopal Hospital",
        "branch_name": "Budhawarapeta",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Budhawarapeta Main Rd, Kurnool 518002",
        "phone": "+91-8518-221400",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111105",
        "name": "Aakash Hospitals",
        "branch_name": "Gayatri Estates",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Plot 18, Gayatri Estates, Kurnool 518002",
        "phone": "+91-8518-255100",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111106",
        "name": "Amrutha Heart Hospital",
        "branch_name": "Gayatri Estates",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Gayatri Estates Rd, Kurnool 518002",
        "phone": "+91-8518-259000",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111107",
        "name": "Agraseni Super Speciality Hospital",
        "branch_name": "A-Camp",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "A-Camp Main Rd, Kurnool 518002",
        "phone": "+91-8518-246800",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111108",
        "name": "Kurnool Rainbow Hospitals",
        "branch_name": "Joharapuram",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Joharapuram Rd, Kurnool 518002",
        "phone": "+91-8518-274400",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111109",
        "name": "Ankura Apex Hospital",
        "branch_name": "Gayatri Estates",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Near Gayatri Estates Circle, Kurnool 518002",
        "phone": "+91-8518-238800",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111110",
        "name": "Sree Ashwini Hospitals",
        "branch_name": "Nandyal Road",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Nandyal Rd, Kurnool 518002",
        "phone": "+91-8518-227100",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111111",
        "name": "Thungabhadra Hospital",
        "branch_name": "Ballari Chowrasta",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Ballari Chowrasta, Kurnool 518001",
        "phone": "+91-8518-226300",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111112",
        "name": "Sri Sahasra Hospital",
        "branch_name": "Park Road",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Park Rd, Kurnool 518001",
        "phone": "+91-8518-231900",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111113",
        "name": "Aarka Hospital",
        "branch_name": "C-Camp",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "C-Camp Center, Kurnool 518002",
        "phone": "+91-8518-241200",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111114",
        "name": "Maya's Multispeciality Hospital",
        "branch_name": "Venkataramana Colony",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Venkataramana Colony, Kurnool 518003",
        "phone": "+91-8518-252600",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111115",
        "name": "Yashoda Specialty Clinic",
        "branch_name": "Aditya Nagar",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Aditya Nagar Main Rd, Kurnool 518003",
        "phone": "+91-8518-261500",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111116",
        "name": "Modern Eye Hospital",
        "branch_name": "RS Road",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Railway Station Rd, Kurnool 518001",
        "phone": "+91-8518-224400",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111117",
        "name": "Swami Super Speciality Netralayam",
        "branch_name": "Bhagya Nagar",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Bhagya Nagar, Kurnool 518004",
        "phone": "+91-8518-248900",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111118",
        "name": "Bone Eye & Trauma Care",
        "branch_name": "Nandyal Checkpost",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Nandyal Checkpost Rd, Kurnool 518003",
        "phone": "+91-8518-267700",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111119",
        "name": "R R Hospitals",
        "branch_name": "Sunkesula Road",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Sunkesula Rd, Kurnool 518004",
        "phone": "+91-8518-235500",
        "is_partner_network": True,
    },
    {
        "id": "11111111-1111-1111-1111-111111111120",
        "name": "GVR Children Hospital",
        "branch_name": "Budhawarapeta",
        "city": "Kurnool",
        "state": "Andhra Pradesh",
        "address": "Near Old Bus Stand, Budhawarapeta, Kurnool 518002",
        "phone": "+91-8518-228100",
        "is_partner_network": True,
    },
    # Hyderabad
    {
        "id": "22222222-2222-2222-2222-222222222201",
        "name": "KIMS Hospitals",
        "branch_name": "Secunderabad",
        "city": "Hyderabad",
        "state": "Telangana",
        "address": "1-8-31/1, Minister Rd, Secunderabad, Hyderabad 500003",
        "phone": "+91-40-44885000",
        "is_partner_network": True,
    },
    {
        "id": "22222222-2222-2222-2222-222222222202",
        "name": "Apollo Hospitals",
        "branch_name": "Jubilee Hills",
        "city": "Hyderabad",
        "state": "Telangana",
        "address": "Film Nagar, Jubilee Hills, Hyderabad 500033",
        "phone": "+91-40-23607777",
        "is_partner_network": True,
    },
    {
        "id": "22222222-2222-2222-2222-222222222203",
        "name": "Yashoda Hospitals",
        "branch_name": "Somajiguda",
        "city": "Hyderabad",
        "state": "Telangana",
        "address": "Raj Bhavan Rd, Somajiguda, Hyderabad 500082",
        "phone": "+91-40-45674567",
        "is_partner_network": True,
    },
    # Bengaluru
    {
        "id": "33333333-3333-3333-3333-333333333301",
        "name": "Apollo Hospitals",
        "branch_name": "Bannerghatta Road",
        "city": "Bengaluru",
        "state": "Karnataka",
        "address": "154/11, Bannerghatta Rd, Bengaluru 560076",
        "phone": "+91-80-26304050",
        "is_partner_network": True,
    },
    {
        "id": "33333333-3333-3333-3333-333333333302",
        "name": "Manipal Hospital",
        "branch_name": "Old Airport Road",
        "city": "Bengaluru",
        "state": "Karnataka",
        "address": "98, HAL Old Airport Rd, Bengaluru 560017",
        "phone": "+91-80-25024444",
        "is_partner_network": True,
    },
    {
        "id": "33333333-3333-3333-3333-333333333303",
        "name": "Narayana Health City",
        "branch_name": "Bommasandra",
        "city": "Bengaluru",
        "state": "Karnataka",
        "address": "258/A, Hosur Rd, Bommasandra, Bengaluru 560099",
        "phone": "+91-80-71222222",
        "is_partner_network": True,
    },
]

SEED_DOCTORS: list[dict[str, Any]] = [
    # Kurnool Doctors across all 20 hospitals
    {
        "id": "aaaa1111-1111-1111-1111-111111111101",
        "hospital_id": "11111111-1111-1111-1111-111111111101",
        "full_name": "Dr. Raghavendra Reddy",
        "specialty": "Cardiology",
        "qualification": "MD, DM (Cardiology)",
        "consultation_fee_inr": 700,
        "avg_consult_minutes": 12,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:00 AM",
        "current_serving_token": 0,
        "last_issued_token": 2,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111102",
        "hospital_id": "11111111-1111-1111-1111-111111111101",
        "full_name": "Dr. Swapna Kumari",
        "specialty": "Gynecology",
        "qualification": "MS (OBG)",
        "consultation_fee_inr": 500,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:30 AM",
        "current_serving_token": 4,
        "last_issued_token": 5,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111103",
        "hospital_id": "11111111-1111-1111-1111-111111111102",
        "full_name": "Dr. Venkata Rao",
        "specialty": "Orthopedics",
        "qualification": "MS (Ortho)",
        "consultation_fee_inr": 600,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:00 AM",
        "current_serving_token": 7,
        "last_issued_token": 10,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111104",
        "hospital_id": "11111111-1111-1111-1111-111111111103",
        "full_name": "Dr. Farhana Begum",
        "specialty": "General Medicine",
        "qualification": "MD (General Medicine)",
        "consultation_fee_inr": 450,
        "avg_consult_minutes": 8,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:30 AM",
        "current_serving_token": 0,
        "last_issued_token": 1,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111105",
        "hospital_id": "11111111-1111-1111-1111-111111111103",
        "full_name": "Dr. Sreenivasulu G",
        "specialty": "Pediatrics",
        "qualification": "MD (Pediatrics)",
        "consultation_fee_inr": 450,
        "avg_consult_minutes": 8,
        "is_available_today": False,
        "doctor_arrived": False,
        "op_start_time": "11:00 AM",
        "current_serving_token": 0,
        "last_issued_token": 0,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111106",
        "hospital_id": "11111111-1111-1111-1111-111111111104",
        "full_name": "Dr. Padmavathi Devi",
        "specialty": "Gynecology",
        "qualification": "MD, DGO (OBG)",
        "consultation_fee_inr": 500,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:30 AM",
        "current_serving_token": 3,
        "last_issued_token": 6,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111107",
        "hospital_id": "11111111-1111-1111-1111-111111111105",
        "full_name": "Dr. Harishankar Reddy",
        "specialty": "Orthopedics",
        "qualification": "MS (Ortho), MCh",
        "consultation_fee_inr": 550,
        "avg_consult_minutes": 12,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:00 AM",
        "current_serving_token": 0,
        "last_issued_token": 3,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111108",
        "hospital_id": "11111111-1111-1111-1111-111111111106",
        "full_name": "Dr. Bhaskar Naidu",
        "specialty": "Cardiology",
        "qualification": "MD, DM (Cardiology)",
        "consultation_fee_inr": 650,
        "avg_consult_minutes": 12,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:30 AM",
        "current_serving_token": 2,
        "last_issued_token": 4,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111109",
        "hospital_id": "11111111-1111-1111-1111-111111111107",
        "full_name": "Dr. Nagarjuna Gupta",
        "specialty": "Gastroenterology",
        "qualification": "MD, DM (Gastroenterology)",
        "consultation_fee_inr": 650,
        "avg_consult_minutes": 12,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:30 AM",
        "current_serving_token": 0,
        "last_issued_token": 2,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111110",
        "hospital_id": "11111111-1111-1111-1111-111111111108",
        "full_name": "Dr. Sireesha Varma",
        "specialty": "Pediatrics",
        "qualification": "MD (Pediatrics), Fellowship Neonatology",
        "consultation_fee_inr": 500,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:30 AM",
        "current_serving_token": 5,
        "last_issued_token": 7,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111111",
        "hospital_id": "11111111-1111-1111-1111-111111111109",
        "full_name": "Dr. Kavitha Prasad",
        "specialty": "Gynecology",
        "qualification": "MS (OBG)",
        "consultation_fee_inr": 550,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:00 AM",
        "current_serving_token": 0,
        "last_issued_token": 1,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111112",
        "hospital_id": "11111111-1111-1111-1111-111111111110",
        "full_name": "Dr. Murali Mohan",
        "specialty": "General Medicine",
        "qualification": "MD (Internal Medicine)",
        "consultation_fee_inr": 400,
        "avg_consult_minutes": 8,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:00 AM",
        "current_serving_token": 6,
        "last_issued_token": 9,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111113",
        "hospital_id": "11111111-1111-1111-1111-111111111111",
        "full_name": "Dr. Sudhakar Reddy",
        "specialty": "Orthopedics",
        "qualification": "MS (Ortho)",
        "consultation_fee_inr": 500,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:30 AM",
        "current_serving_token": 0,
        "last_issued_token": 3,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111114",
        "hospital_id": "11111111-1111-1111-1111-111111111112",
        "full_name": "Dr. Anitha Kumari",
        "specialty": "ENT",
        "qualification": "MS (ENT)",
        "consultation_fee_inr": 450,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:30 AM",
        "current_serving_token": 3,
        "last_issued_token": 5,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111115",
        "hospital_id": "11111111-1111-1111-1111-111111111113",
        "full_name": "Dr. Naveen Kumar",
        "specialty": "Dermatology",
        "qualification": "MD (DVL)",
        "consultation_fee_inr": 450,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:00 AM",
        "current_serving_token": 0,
        "last_issued_token": 2,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111116",
        "hospital_id": "11111111-1111-1111-1111-111111111114",
        "full_name": "Dr. Maya Devi",
        "specialty": "Pulmonology",
        "qualification": "MD (Pulmonary Medicine)",
        "consultation_fee_inr": 550,
        "avg_consult_minutes": 12,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:30 AM",
        "current_serving_token": 4,
        "last_issued_token": 6,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111117",
        "hospital_id": "11111111-1111-1111-1111-111111111115",
        "full_name": "Dr. Rajasekhar Goud",
        "specialty": "Endocrinology",
        "qualification": "MD, DM (Endocrinology)",
        "consultation_fee_inr": 600,
        "avg_consult_minutes": 12,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:30 AM",
        "current_serving_token": 0,
        "last_issued_token": 2,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111118",
        "hospital_id": "11111111-1111-1111-1111-111111111116",
        "full_name": "Dr. Prasad Rao",
        "specialty": "Ophthalmology",
        "qualification": "MS (Ophthalmology)",
        "consultation_fee_inr": 400,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:00 AM",
        "current_serving_token": 5,
        "last_issued_token": 8,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111119",
        "hospital_id": "11111111-1111-1111-1111-111111111117",
        "full_name": "Dr. Swaminathan V",
        "specialty": "Ophthalmology",
        "qualification": "MS, FICO (Retina)",
        "consultation_fee_inr": 450,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:00 AM",
        "current_serving_token": 0,
        "last_issued_token": 3,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111120",
        "hospital_id": "11111111-1111-1111-1111-111111111118",
        "full_name": "Dr. Sai Charan",
        "specialty": "Orthopedics",
        "qualification": "MS (Ortho & Trauma)",
        "consultation_fee_inr": 500,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:30 AM",
        "current_serving_token": 2,
        "last_issued_token": 4,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111121",
        "hospital_id": "11111111-1111-1111-1111-111111111119",
        "full_name": "Dr. Ramesh Chandra",
        "specialty": "Nephrology",
        "qualification": "MD, DM (Nephrology)",
        "consultation_fee_inr": 650,
        "avg_consult_minutes": 15,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:30 AM",
        "current_serving_token": 0,
        "last_issued_token": 1,
    },
    {
        "id": "aaaa1111-1111-1111-1111-111111111122",
        "hospital_id": "11111111-1111-1111-1111-111111111120",
        "full_name": "Dr. G V Ramana",
        "specialty": "Pediatrics",
        "qualification": "MD (Pediatrics)",
        "consultation_fee_inr": 400,
        "avg_consult_minutes": 8,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:00 AM",
        "current_serving_token": 6,
        "last_issued_token": 9,
    },
    # Hyderabad
    {
        "id": "bbbb2222-2222-2222-2222-222222222201",
        "hospital_id": "22222222-2222-2222-2222-222222222201",
        "full_name": "Dr. Madhukar Kulkarni",
        "specialty": "Neurology",
        "qualification": "MD, DM (Neurology)",
        "consultation_fee_inr": 1100,
        "avg_consult_minutes": 15,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:30 AM",
        "current_serving_token": 0,
        "last_issued_token": 4,
    },
    {
        "id": "bbbb2222-2222-2222-2222-222222222202",
        "hospital_id": "22222222-2222-2222-2222-222222222202",
        "full_name": "Dr. Ananya Deshmukh",
        "specialty": "Cardiology",
        "qualification": "MD, DM (Cardiology)",
        "consultation_fee_inr": 1200,
        "avg_consult_minutes": 12,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:30 AM",
        "current_serving_token": 5,
        "last_issued_token": 8,
    },
    {
        "id": "bbbb2222-2222-2222-2222-222222222203",
        "hospital_id": "22222222-2222-2222-2222-222222222203",
        "full_name": "Dr. Praveen Chander",
        "specialty": "Gastroenterology",
        "qualification": "MD, DM (Gastro)",
        "consultation_fee_inr": 1000,
        "avg_consult_minutes": 12,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "11:00 AM",
        "current_serving_token": 0,
        "last_issued_token": 3,
    },
    # Bengaluru
    {
        "id": "cccc3333-3333-3333-3333-333333333301",
        "hospital_id": "33333333-3333-3333-3333-333333333301",
        "full_name": "Dr. Vikramaditya Hegde",
        "specialty": "Cardiology",
        "qualification": "MD, DM (Cardiology)",
        "consultation_fee_inr": 1300,
        "avg_consult_minutes": 15,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:00 AM",
        "current_serving_token": 0,
        "last_issued_token": 6,
    },
    {
        "id": "cccc3333-3333-3333-3333-333333333302",
        "hospital_id": "33333333-3333-3333-3333-333333333302",
        "full_name": "Dr. Meera Nair",
        "specialty": "Dermatology",
        "qualification": "MD (DVL)",
        "consultation_fee_inr": 900,
        "avg_consult_minutes": 10,
        "is_available_today": True,
        "doctor_arrived": True,
        "op_start_time": "09:30 AM",
        "current_serving_token": 3,
        "last_issued_token": 5,
    },
    {
        "id": "cccc3333-3333-3333-3333-333333333303",
        "hospital_id": "33333333-3333-3333-3333-333333333303",
        "full_name": "Dr. Karthik Subramanian",
        "specialty": "Oncology",
        "qualification": "MD, DM (Medical Oncology)",
        "consultation_fee_inr": 1400,
        "avg_consult_minutes": 20,
        "is_available_today": True,
        "doctor_arrived": False,
        "op_start_time": "10:30 AM",
        "current_serving_token": 0,
        "last_issued_token": 2,
    },
]


class HospitalDatabase:
    """
    Unified persistence layer supporting:
    1. Supabase PostgreSQL via SUPABASE_URL + SUPABASE_KEY (or SUPABASE_SERVICE_ROLE_KEY)
    2. Automatic SQLite fallback when Supabase credentials are empty/placeholder.
    """

    def __init__(self, sqlite_path: Optional[Path | str] = None) -> None:
        self._lock = threading.RLock()
        self.supabase: Optional[Client] = None

        supa_url = os.getenv("SUPABASE_URL", "").strip()
        supa_key = (
            os.getenv("SUPABASE_KEY", "").strip()
            or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
            or os.getenv("SUPABASE_ANON_KEY", "").strip()
        )

        if (
            create_client is not None
            and supa_url
            and supa_key
            and "your-project-ref" not in supa_url
            and "your_supabase" not in supa_key
        ):
            try:
                candidate_client = create_client(supa_url, supa_key)
                # Verify schema & permissions are readable before switching out of SQLite fallback
                candidate_client.table("hospitals").select("id").limit(1).execute()
                self.supabase = candidate_client
                logger.info("Initialized and verified Supabase client.")
            except Exception as exc:
                logger.warning("Supabase unavailable or unprivileged (%s); falling back to SQLite.", exc)
                self.supabase = None
        else:
            logger.info("SUPABASE_URL or SUPABASE_KEY not configured; using SQLite fallback.")

        self._sqlite_path = str(sqlite_path or os.getenv("LOCAL_SQLITE_PATH", str(DEFAULT_SQLITE_PATH)))
        try:
            self._conn = sqlite3.connect(self._sqlite_path, check_same_thread=False)
        except sqlite3.Error as exc:
            logger.warning("SQLite file open failed at %s (%s); using :memory: fallback.", self._sqlite_path, exc)
            self._sqlite_path = ":memory:"
            self._conn = sqlite3.connect(":memory:", check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_sqlite_schema()
        self._seed_sqlite_if_empty()

    @property
    def mode(self) -> str:
        return "supabase" if self.supabase is not None else "sqlite_local_fallback"

    def _init_sqlite_schema(self) -> None:
        with self._lock:
            cur = self._conn.cursor()
            cur.executescript(
                """
                PRAGMA foreign_keys = ON;

                CREATE TABLE IF NOT EXISTS hospitals (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    branch_name TEXT NOT NULL,
                    city TEXT NOT NULL,
                    state TEXT NOT NULL,
                    address TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    is_partner_network INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS doctors (
                    id TEXT PRIMARY KEY,
                    hospital_id TEXT NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
                    full_name TEXT NOT NULL,
                    specialty TEXT NOT NULL,
                    qualification TEXT NOT NULL,
                    consultation_fee_inr INTEGER NOT NULL DEFAULT 500,
                    avg_consult_minutes INTEGER NOT NULL DEFAULT 10,
                    is_available_today INTEGER NOT NULL DEFAULT 1,
                    doctor_arrived INTEGER NOT NULL DEFAULT 0,
                    arrived_at TEXT,
                    op_start_time TEXT NOT NULL DEFAULT '09:30 AM',
                    current_serving_token INTEGER NOT NULL DEFAULT 0,
                    last_issued_token INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS op_bookings (
                    id TEXT PRIMARY KEY,
                    booking_code TEXT NOT NULL UNIQUE,
                    patient_name TEXT NOT NULL,
                    patient_phone TEXT NOT NULL,
                    patient_city TEXT NOT NULL DEFAULT 'Kurnool',
                    telegram_chat_id TEXT,
                    hospital_id TEXT REFERENCES hospitals(id) ON DELETE SET NULL,
                    doctor_id TEXT REFERENCES doctors(id) ON DELETE SET NULL,
                    hospital_name TEXT NOT NULL,
                    hospital_city TEXT NOT NULL,
                    hospital_phone TEXT,
                    doctor_name TEXT NOT NULL,
                    specialty TEXT NOT NULL,
                    booking_tier TEXT NOT NULL,
                    op_token INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'confirmed',
                    external_call_sid TEXT,
                    external_call_transcript TEXT,
                    intercity_confirm_sent INTEGER NOT NULL DEFAULT 0,
                    doctor_arrival_alert_sent INTEGER NOT NULL DEFAULT 0,
                    leave_home_alert_sent INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS notifications (
                    id TEXT PRIMARY KEY,
                    booking_id TEXT NOT NULL REFERENCES op_bookings(id) ON DELETE CASCADE,
                    notification_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    message TEXT NOT NULL,
                    channel TEXT NOT NULL DEFAULT 'in_app+telegram',
                    telegram_delivered INTEGER NOT NULL DEFAULT 0,
                    is_read INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    UNIQUE (booking_id, notification_type)
                );
                """
            )
            self._conn.commit()

    def _seed_sqlite_if_empty(self) -> None:
        with self._lock:
            now = _utc_now_iso()
            for h in SEED_HOSPITALS:
                self._conn.execute(
                    """
                    INSERT INTO hospitals (id, name, branch_name, city, state, address, phone, is_partner_network, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        name = excluded.name,
                        branch_name = excluded.branch_name,
                        address = excluded.address,
                        phone = excluded.phone
                    """,
                    (
                        h["id"],
                        h["name"],
                        h["branch_name"],
                        h["city"],
                        h["state"],
                        h["address"],
                        h["phone"],
                        1 if h["is_partner_network"] else 0,
                        now,
                    ),
                )
            for d in SEED_DOCTORS:
                self._conn.execute(
                    """
                    INSERT OR IGNORE INTO doctors (
                        id, hospital_id, full_name, specialty, qualification,
                        consultation_fee_inr, avg_consult_minutes, is_available_today,
                        doctor_arrived, arrived_at, op_start_time,
                        current_serving_token, last_issued_token, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        d["id"],
                        d["hospital_id"],
                        d["full_name"],
                        d["specialty"],
                        d["qualification"],
                        d["consultation_fee_inr"],
                        d["avg_consult_minutes"],
                        1 if d["is_available_today"] else 0,
                        1 if d["doctor_arrived"] else 0,
                        now if d["doctor_arrived"] else None,
                        d["op_start_time"],
                        d["current_serving_token"],
                        d["last_issued_token"],
                        now,
                    ),
                )
            self._conn.commit()

    def reset_local_state(self) -> None:
        """Reset local SQLite database back to clean seed state (primarily for tests)."""
        with self._lock:
            self._conn.executescript(
                """
                DELETE FROM notifications;
                DELETE FROM op_bookings;
                DELETE FROM doctors;
                DELETE FROM hospitals;
                """
            )
            self._conn.commit()
            self._seed_sqlite_if_empty()

    @staticmethod
    def _row_to_hospital(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        d = dict(row)
        d["is_partner_network"] = bool(d.get("is_partner_network", True))
        return d

    @staticmethod
    def _row_to_doctor(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        d = dict(row)
        d["is_available_today"] = bool(d.get("is_available_today"))
        d["doctor_arrived"] = bool(d.get("doctor_arrived"))
        return d

    @staticmethod
    def _row_to_booking(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        d = dict(row)
        d["intercity_confirm_sent"] = bool(d.get("intercity_confirm_sent"))
        d["doctor_arrival_alert_sent"] = bool(d.get("doctor_arrival_alert_sent"))
        d["leave_home_alert_sent"] = bool(d.get("leave_home_alert_sent"))
        return d

    @staticmethod
    def _row_to_notification(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        d = dict(row)
        d["telegram_delivered"] = bool(d.get("telegram_delivered"))
        d["is_read"] = bool(d.get("is_read"))
        return d

    def list_hospitals(
        self, city: Optional[str] = None, query: Optional[str] = None
    ) -> list[dict[str, Any]]:
        if self.supabase is not None:
            rows = self.supabase.table("hospitals").select("*").execute().data or []
        else:
            with self._lock:
                rows = [
                    self._row_to_hospital(r)
                    for r in self._conn.execute("SELECT * FROM hospitals ORDER BY city, name").fetchall()
                ]

        if city:
            c_norm = normalize_city(city).lower()
            rows = [h for h in rows if h["city"].lower() == c_norm]
        if query:
            q_low = query.strip().lower()
            rows = [
                h
                for h in rows
                if q_low in h["name"].lower() or q_low in h["branch_name"].lower()
            ]
        return rows

    def list_doctors(
        self,
        city: Optional[str] = None,
        hospital_name: Optional[str] = None,
        doctor_name: Optional[str] = None,
        specialty: Optional[str] = None,
        available_only: bool = False,
    ) -> list[dict[str, Any]]:
        hospitals = self.list_hospitals(city=city, query=hospital_name)
        hospital_map = {h["id"]: h for h in hospitals}

        if self.supabase is not None:
            docs = self.supabase.table("doctors").select("*").execute().data or []
        else:
            with self._lock:
                docs = [
                    self._row_to_doctor(r)
                    for r in self._conn.execute("SELECT * FROM doctors").fetchall()
                ]

        enriched: list[dict[str, Any]] = []
        for d in docs:
            hosp = hospital_map.get(d["hospital_id"])
            if not hosp:
                continue
            if specialty and specialty.strip().lower() not in d["specialty"].lower():
                continue
            if doctor_name and doctor_name.strip().lower() not in d["full_name"].lower():
                continue
            if available_only and not d["is_available_today"]:
                continue
            enriched.append(
                {
                    **d,
                    "hospital_name": hosp["name"],
                    "hospital_branch": hosp["branch_name"],
                    "hospital_city": hosp["city"],
                    "hospital_address": hosp["address"],
                    "hospital_phone": hosp["phone"],
                }
            )
        return enriched

    def get_doctor(self, doctor_id: str) -> Optional[dict[str, Any]]:
        for d in self.list_doctors():
            if d["id"] == doctor_id:
                return d
        return None

    def issue_op_token_tier1(
        self,
        doctor_id: str,
        patient_name: str,
        patient_phone: str,
        patient_city: str = "Kurnool",
        telegram_chat_id: Optional[str] = None,
    ) -> dict[str, Any]:
        norm_patient_city = normalize_city(patient_city)
        if self.supabase is not None:
            res = self.supabase.rpc(
                "issue_op_token",
                {
                    "p_doctor_id": doctor_id,
                    "p_patient_name": patient_name,
                    "p_patient_phone": patient_phone,
                    "p_patient_city": norm_patient_city,
                    "p_telegram_chat_id": telegram_chat_id,
                },
            ).execute()
            if not res.data:
                raise ValueError("Supabase RPC issue_op_token returned no data.")
            return res.data[0] if isinstance(res.data, list) else res.data

        with self._lock:
            doc_row = self._conn.execute(
                "SELECT * FROM doctors WHERE id = ?", (doctor_id,)
            ).fetchone()
            if not doc_row:
                raise ValueError(f"Doctor not found: {doctor_id}")
            doc = self._row_to_doctor(doc_row)
            if not doc["is_available_today"]:
                raise ValueError(f"{doc['full_name']} is not available for OP today.")

            hosp_row = self._conn.execute(
                "SELECT * FROM hospitals WHERE id = ?", (doc["hospital_id"],)
            ).fetchone()
            if not hosp_row:
                raise ValueError("Hospital not found for doctor.")
            hosp = self._row_to_hospital(hosp_row)

            next_token = int(doc["last_issued_token"]) + 1
            now = _utc_now_iso()
            booking_id = str(uuid.uuid4())
            booking_code = f"OP-{uuid.uuid4().hex[:6].upper()}"
            hosp_display = f"{hosp['name']} ({hosp['branch_name']})"

            self._conn.execute(
                "UPDATE doctors SET last_issued_token = ?, updated_at = ? WHERE id = ?",
                (next_token, now, doctor_id),
            )
            self._conn.execute(
                """
                INSERT INTO op_bookings (
                    id, booking_code, patient_name, patient_phone, patient_city,
                    telegram_chat_id, hospital_id, doctor_id, hospital_name,
                    hospital_city, hospital_phone, doctor_name, specialty,
                    booking_tier, op_token, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'tier1_network', ?, 'confirmed', ?, ?)
                """,
                (
                    booking_id,
                    booking_code,
                    patient_name.strip(),
                    patient_phone.strip(),
                    norm_patient_city,
                    telegram_chat_id,
                    hosp["id"],
                    doc["id"],
                    hosp_display,
                    hosp["city"],
                    hosp["phone"],
                    doc["full_name"],
                    doc["specialty"],
                    next_token,
                    now,
                    now,
                ),
            )
            self._conn.commit()

            row = self._conn.execute(
                "SELECT * FROM op_bookings WHERE id = ?", (booking_id,)
            ).fetchone()
            return self._row_to_booking(row)

    def create_tier2_booking(
        self,
        hospital_name: str,
        hospital_city: str,
        hospital_phone: Optional[str],
        doctor_name: str,
        specialty: str,
        patient_name: str,
        patient_phone: str,
        patient_city: str,
        op_token: int,
        external_call_sid: str,
        external_call_transcript: str,
        telegram_chat_id: Optional[str] = None,
    ) -> dict[str, Any]:
        norm_target_city = normalize_city(hospital_city)
        norm_patient_city = normalize_city(patient_city)
        booking_code = f"OP-{uuid.uuid4().hex[:6].upper()}"

        if self.supabase is not None:
            payload = {
                "booking_code": booking_code,
                "patient_name": patient_name.strip(),
                "patient_phone": patient_phone.strip(),
                "patient_city": norm_patient_city,
                "telegram_chat_id": telegram_chat_id,
                "hospital_id": None,
                "doctor_id": None,
                "hospital_name": hospital_name,
                "hospital_city": norm_target_city,
                "hospital_phone": hospital_phone,
                "doctor_name": doctor_name,
                "specialty": specialty,
                "booking_tier": "tier2_external",
                "op_token": op_token,
                "status": "confirmed",
                "external_call_sid": external_call_sid,
                "external_call_transcript": external_call_transcript,
            }
            res = self.supabase.table("op_bookings").insert(payload).execute()
            return res.data[0]

        with self._lock:
            now = _utc_now_iso()
            booking_id = str(uuid.uuid4())
            self._conn.execute(
                """
                INSERT INTO op_bookings (
                    id, booking_code, patient_name, patient_phone, patient_city,
                    telegram_chat_id, hospital_id, doctor_id, hospital_name,
                    hospital_city, hospital_phone, doctor_name, specialty,
                    booking_tier, op_token, status, external_call_sid,
                    external_call_transcript, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?, ?, ?, ?, 'tier2_external', ?, 'confirmed', ?, ?, ?, ?)
                """,
                (
                    booking_id,
                    booking_code,
                    patient_name.strip(),
                    patient_phone.strip(),
                    norm_patient_city,
                    telegram_chat_id,
                    hospital_name,
                    norm_target_city,
                    hospital_phone,
                    doctor_name,
                    specialty,
                    op_token,
                    external_call_sid,
                    external_call_transcript,
                    now,
                    now,
                ),
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM op_bookings WHERE id = ?", (booking_id,)
            ).fetchone()
            return self._row_to_booking(row)

    def list_notifications(
        self, unread_only: bool = False, booking_id: Optional[str] = None
    ) -> list[dict[str, Any]]:
        if self.supabase is not None:
            q = self.supabase.table("notifications").select("*").order("created_at", desc=True)
            if unread_only:
                q = q.eq("is_read", False)
            if booking_id:
                q = q.eq("booking_id", booking_id)
            return q.execute().data or []

        with self._lock:
            sql = "SELECT * FROM notifications WHERE 1=1"
            params: list[Any] = []
            if unread_only:
                sql += " AND is_read = 0"
            if booking_id:
                sql += " AND booking_id = ?"
                params.append(booking_id)
            sql += " ORDER BY created_at DESC"
            rows = self._conn.execute(sql, params).fetchall()
            return [self._row_to_notification(r) for r in rows]

    def create_notification(
        self,
        booking_id: str,
        notification_type: str,
        title: str,
        message: str,
        channel: str = "in_app+telegram",
        telegram_delivered: bool = False,
    ) -> Optional[dict[str, Any]]:
        if self.supabase is not None:
            existing = (
                self.supabase.table("notifications")
                .select("id")
                .eq("booking_id", booking_id)
                .eq("notification_type", notification_type)
                .execute()
            )
            if existing.data:
                return None
            res = (
                self.supabase.table("notifications")
                .insert(
                    {
                        "booking_id": booking_id,
                        "notification_type": notification_type,
                        "title": title,
                        "message": message,
                        "channel": channel,
                        "telegram_delivered": telegram_delivered,
                    }
                )
                .execute()
            )
            return res.data[0] if res.data else None

        with self._lock:
            dup = self._conn.execute(
                "SELECT id FROM notifications WHERE booking_id = ? AND notification_type = ?",
                (booking_id, notification_type),
            ).fetchone()
            if dup:
                return None
            notif_id = str(uuid.uuid4())
            now = _utc_now_iso()
            self._conn.execute(
                """
                INSERT INTO notifications (
                    id, booking_id, notification_type, title, message,
                    channel, telegram_delivered, is_read, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    notif_id,
                    booking_id,
                    notification_type,
                    title,
                    message,
                    channel,
                    1 if telegram_delivered else 0,
                    now,
                ),
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM notifications WHERE id = ?", (notif_id,)
            ).fetchone()
            return self._row_to_notification(row)

    def mark_notification_read(self, notification_id: str) -> bool:
        if self.supabase is not None:
            res = (
                self.supabase.table("notifications")
                .update({"is_read": True})
                .eq("id", notification_id)
                .execute()
            )
            return bool(res.data)

        with self._lock:
            cur = self._conn.execute(
                "UPDATE notifications SET is_read = 1 WHERE id = ?", (notification_id,)
            )
            self._conn.commit()
            return cur.rowcount > 0

    def list_bookings(
        self,
        patient_city: Optional[str] = None,
        status: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        if self.supabase is not None:
            rows = (
                self.supabase.table("op_bookings")
                .select("*")
                .order("created_at", desc=True)
                .execute()
                .data
                or []
            )
        else:
            with self._lock:
                rows = [
                    self._row_to_booking(r)
                    for r in self._conn.execute(
                        "SELECT * FROM op_bookings ORDER BY created_at DESC"
                    ).fetchall()
                ]

        if patient_city:
            c_norm = normalize_city(patient_city).lower()
            rows = [b for b in rows if b["patient_city"].lower() == c_norm]
        if status:
            rows = [b for b in rows if b["status"] == status]

        docs = {d["id"]: d for d in self.list_doctors()}
        all_notifs = self.list_notifications()
        notifs_by_booking: dict[str, list[dict[str, Any]]] = {}
        for n in all_notifs:
            notifs_by_booking.setdefault(n["booking_id"], []).append(n)

        enriched: list[dict[str, Any]] = []
        for b in rows:
            doc = docs.get(b.get("doctor_id"))
            if doc:
                arrived = bool(doc["doctor_arrived"])
                serving = int(doc["current_serving_token"])
                avg_min = int(doc["avg_consult_minutes"])
            else:
                arrived = bool(b.get("doctor_arrival_alert_sent", False))
                serving = max(0, int(b["op_token"]) - 3)
                avg_min = 12

            tokens_ahead = max(0, int(b["op_token"]) - serving)
            is_local = b["patient_city"].strip().lower() == b["hospital_city"].strip().lower()
            booking_notifs = notifs_by_booking.get(b["id"], [])
            enriched.append(
                {
                    **b,
                    "tier": "Tier-2 Call" if b["booking_tier"] == "tier2_external" else "Tier-1 Live",
                    "doctor_arrived": arrived,
                    "current_serving_token": serving,
                    "tokens_ahead": tokens_ahead,
                    "estimated_wait_minutes": tokens_ahead * avg_min,
                    "is_local_city": is_local,
                    "alert_statuses": {
                        "intercity_confirm_sent": bool(b.get("intercity_confirm_sent")),
                        "doctor_arrival_alert_sent": bool(b.get("doctor_arrival_alert_sent")),
                        "leave_home_alert_sent": bool(b.get("leave_home_alert_sent")),
                        "notifications_count": len(booking_notifs),
                        "latest_alert": booking_notifs[0]["title"] if booking_notifs else None,
                    },
                }
            )
        return enriched

    def update_booking(self, booking_id: str, fields: dict[str, Any]) -> Optional[dict[str, Any]]:
        now = _utc_now_iso()
        if self.supabase is not None:
            payload = {**fields, "updated_at": now}
            res = (
                self.supabase.table("op_bookings")
                .update(payload)
                .eq("id", booking_id)
                .execute()
            )
            return res.data[0] if res.data else None

        with self._lock:
            assignments: list[str] = []
            values: list[Any] = []
            for k, v in fields.items():
                assignments.append(f"{k} = ?")
                values.append(1 if isinstance(v, bool) else v)
            assignments.append("updated_at = ?")
            values.append(now)
            values.append(booking_id)

            sql = f"UPDATE op_bookings SET {', '.join(assignments)} WHERE id = ?"
            cur = self._conn.execute(sql, values)
            self._conn.commit()
            if cur.rowcount == 0:
                return None
            row = self._conn.execute(
                "SELECT * FROM op_bookings WHERE id = ?", (booking_id,)
            ).fetchone()
            return self._row_to_booking(row)

    def update_reception_status(
        self,
        doctor_id: Optional[str] = None,
        hospital_name: Optional[str] = None,
        city: Optional[str] = None,
        doctor_name: Optional[str] = None,
        doctor_arrived: Optional[bool] = None,
        increment_serving_by: int = 0,
        set_serving_token: Optional[int] = None,
    ) -> dict[str, Any]:
        """Updates doctor arrival and/or current_serving_token from a reception desk call."""
        target_doc: Optional[dict[str, Any]] = None
        if doctor_id:
            target_doc = self.get_doctor(doctor_id)
        else:
            matches = self.list_doctors(
                city=city,
                hospital_name=hospital_name,
                doctor_name=doctor_name,
            )
            if matches:
                target_doc = matches[0]

        if not target_doc:
            raise ValueError("Matching doctor not found for reception update.")

        now = _utc_now_iso()
        new_arrived = (
            doctor_arrived if doctor_arrived is not None else bool(target_doc["doctor_arrived"])
        )
        new_serving = int(target_doc["current_serving_token"])

        if set_serving_token is not None:
            new_serving = max(0, int(set_serving_token))
        elif increment_serving_by:
            new_serving = max(0, new_serving + int(increment_serving_by))
        elif new_arrived and not target_doc["doctor_arrived"] and new_serving == 0 and int(target_doc["last_issued_token"]) > 0:
            new_serving = 1

        arrived_at = now if new_arrived else None

        if self.supabase is not None:
            self.supabase.table("doctors").update(
                {
                    "doctor_arrived": new_arrived,
                    "arrived_at": arrived_at,
                    "current_serving_token": new_serving,
                    "updated_at": now,
                }
            ).eq("id", target_doc["id"]).execute()
        else:
            with self._lock:
                self._conn.execute(
                    """
                    UPDATE doctors
                    SET doctor_arrived = ?, arrived_at = ?, current_serving_token = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        1 if new_arrived else 0,
                        arrived_at,
                        new_serving,
                        now,
                        target_doc["id"],
                    ),
                )
                self._conn.commit()

        updated = self.get_doctor(target_doc["id"])
        assert updated is not None
        return copy.deepcopy(updated)


db = HospitalDatabase()
