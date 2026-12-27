import os
import psycopg

from dotenv import load_dotenv

load_dotenv()

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise ValueError("DATABASE_URL is missing")

try:

    with psycopg.connect(
        database_url,
        connect_timeout=10
    ) as connection:

        with connection.cursor() as cursor:

            cursor.execute("SELECT current_database();")

            database = cursor.fetchone()[0]

            print("Supabase PostgreSQL connected successfully!")

            print("Database:", database)

except Exception as e:

    print("Connection failed!")

    print("Error:", type(e).__name__)

    print(str(e))