from pathlib import Path

from dotenv import dotenv_values
from google import genai


ROOT = Path(__file__).resolve().parents[1]

config = dotenv_values(ROOT / ".env")

api_key = config.get("GOOGLE_API_KEY")

if not api_key:
    raise ValueError(
        "GOOGLE_API_KEY is missing in the .env file."
    )

try:
    client = genai.Client(api_key=api_key)

    print("=" * 55)
    print("AVAILABLE GEMINI MODELS")
    print("=" * 55)

    count = 0

    for model in client.models.list():

        if "generateContent" in (
            model.supported_actions or []
        ):
            print(model.name.removeprefix("models/"))
            count += 1

    print("=" * 55)
    print("Total available models:", count)
    print("=" * 55)

except Exception as e:

    print("Gemini API connection failed!")
    print("Error type:", type(e).__name__)
    print(
        str(e).replace(api_key, "[REDACTED]")
    )