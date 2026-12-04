"""Upserts all seeded hospitals and doctors (Kurnool, Hyderabad, Bengaluru) into Supabase."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from database import SEED_DOCTORS, SEED_HOSPITALS, db


def main() -> int:
    if db.supabase is None:
        print("ERROR: Supabase client is not initialized. Check SUPABASE_URL and SUPABASE_KEY in .env.")
        return 1

    try:
        db.supabase.table("hospitals").upsert(SEED_HOSPITALS, on_conflict="id").execute()
        db.supabase.table("doctors").upsert(SEED_DOCTORS, on_conflict="id").execute()
        h_count = len(db.supabase.table("hospitals").select("id").execute().data or [])
        d_count = len(db.supabase.table("doctors").select("id").execute().data or [])
        print(f"SUCCESS: Seeded Supabase with {h_count} hospitals and {d_count} doctors.")
        return 0
    except Exception as exc:
        print(f"ERROR seeding Supabase: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

