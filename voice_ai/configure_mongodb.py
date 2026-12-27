from getpass import getpass
from pathlib import Path
from urllib.parse import quote
from dotenv import set_key

from voice_ai.store import Logs


ROOT = Path(__file__).resolve().parents[1]

env_file = ROOT / ".env"

# Copy MongoDB URI

template = input(
    "Paste MongoDB connection string with password placeholder: "
).strip()

placeholder = "<db_password>"

if placeholder not in template:

    raise ValueError(
        "Copy the original MongoDB URI without replacing the password."
    )

# Enter password securely

password = getpass(
    "Enter your MongoDB database password: "
)

# Encode password

encoded_password = quote(password, safe="")

mongodb_uri = template.replace(
    placeholder,
    encoded_password
)

logs = None

try:

    # Connect to MongoDB and initialize the collection

    logs = Logs(
        mongodb_uri,
        "voice_ai"
    )

    # Save verified connection details

    set_key(
        str(env_file),
        "MONGODB_URI",
        mongodb_uri
    )

    set_key(
        str(env_file),
        "MONGODB_DATABASE",
        "voice_ai"
    )

    print("=" * 50)

    print("MongoDB Atlas connected successfully!")

    print("Database: voice_ai")

    print("Collection: call_logs")

    print("MONGODB_URI updated in .env")

    print("=" * 50)

except Exception as e:

    print("MongoDB connection failed!")

    print("Error type:", type(e).__name__)

    message = str(e)

    if password:
        message = message.replace(password, "[REDACTED]")

    if encoded_password:
        message = message.replace(
            encoded_password,
            "[REDACTED]"
        )

    print("Error:", message)

finally:

    if logs is not None:

        logs.close()