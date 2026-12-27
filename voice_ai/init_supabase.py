import os

from pathlib import Path
from dotenv import load_dotenv
from voice_ai.store import Store

# Load the .env file

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise ValueError("DATABASE_URL is missing in .env")

store = None

try:

    # Connect to Supabase and initialize tables

    store = Store(database_url)

    print("=" * 50)
    print("SUPABASE POSTGRESQL INITIALIZATION")
    print("=" * 50)

    print("Database connection: Successful")
    print("Database tables: Created successfully")
    print("Mock data: Inserted successfully")

    # Enable Row Level Security

    tables = [
        "customers",
        "technicians",
        "technician_slots",
        "visits",
        "waiting_list",
        "call_responses",
        "final_schedule"
    ]

    with store.tx() as connection:

        for table in tables:

            store.q(
                connection,
                f"ALTER TABLE public.{table} "
                "ENABLE ROW LEVEL SECURITY"
            )

    print("Row Level Security: Enabled")

    # Display record counts

    print("-" * 50)

    print("Schedule date:", store.date)

    print("Repair visits:", len(store.visits()))

    print("Waiting customers:", len(store.waiting()))

    print("Technician slots:", len(store.slots()))

    print("Confirmed appointments:", len(store.schedule()))

    print("=" * 50)
    print("DATABASE INITIALIZATION COMPLETED")
    print("=" * 50)

except Exception as e:

    print("Database initialization failed")

    print("Error type:", type(e).__name__)

    print("Error:", str(e))

finally:

    if store is not None:

        store.close()