from getpass import getpass
from urllib.parse import quote, urlsplit
from dotenv import set_key

template = input(
    "Paste Supabase Session pooler URI with password placeholder: "
).strip()

placeholder = "[YOUR-DATABASE-PASSWORD]"

if placeholder not in template:
    raise ValueError(
        "Copy the original URI from Supabase without replacing the password."
    )

password = getpass("Enter your Supabase database password: ")

encoded_password = quote(password, safe="")

database_url = template.replace(
    placeholder,
    encoded_password
)

parsed = urlsplit(database_url)

if parsed.port != 5432 or not parsed.hostname.endswith(".pooler.supabase.com"):
    raise ValueError("Please use the Session pooler URI from Supabase.")

if "sslmode=" not in database_url:

    separator = "&" if "?" in database_url else "?"

    database_url += separator + "sslmode=require"

set_key(".env", "DATABASE_URL", database_url)

print("DATABASE_URL updated successfully!")