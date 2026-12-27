from pathlib import Path

from dotenv import dotenv_values
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel


ROOT = Path(__file__).resolve().parents[1]

config = dotenv_values(ROOT / ".env")

api_key = config.get("GOOGLE_API_KEY")
model_name = config.get("GEMINI_MODEL")


if not api_key:
    raise ValueError(
        "GOOGLE_API_KEY is missing in .env"
    )

if not model_name:
    raise ValueError(
        "GEMINI_MODEL is missing in .env"
    )


# Structured output schema
class CustomerDetails(BaseModel):

    problem: str
    landmark: str
    preferred_time: str


try:

    # Initialize Gemini using LangChain
    model = ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key,
        temperature=0
    )

    # Configure structured JSON output
    structured_model = model.with_structured_output(
        CustomerDetails
    )

    customer_message = (
        "My washing machine is not spinning. "
        "The landmark is Apollo Pharmacy. "
        "Please come at 9 AM."
    )

    result = structured_model.invoke(
        "Extract the appliance problem, landmark "
        "and preferred visit time from the "
        "following customer message:\n\n"
        + customer_message
    )

    print("=" * 55)
    print("GEMINI + LANGCHAIN TEST")
    print("=" * 55)

    print("Model:", model_name)
    print("Connection: Successful")

    print("\nCustomer message:")
    print(customer_message)

    print("\nStructured JSON output:")

    print(result.model_dump_json(indent=4))

    print("=" * 55)
    print("GEMINI INTEGRATION SUCCESSFUL")
    print("=" * 55)

except Exception as e:

    print("Gemini integration failed!")

    print("Error type:", type(e).__name__)

    print(
        str(e).replace(api_key, "[REDACTED]")
    )