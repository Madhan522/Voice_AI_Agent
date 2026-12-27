import time
from uuid import uuid4
from pathlib import Path
from importlib.metadata import version

from dotenv import dotenv_values
import langsmith as ls
from langsmith.utils import LangSmithNotFoundError


ROOT = Path(__file__).resolve().parents[1]

config = dotenv_values(ROOT / ".env")

api_key = config.get("LANGSMITH_API_KEY")

endpoint = config.get(
    "LANGSMITH_ENDPOINT",
    "https://aws.api.smith.langchain.com"
)

agent_id = config.get(
    "LANGSMITH_AGENT_ID",
    "voice-ai-agent"
)

environment = config.get(
    "LANGSMITH_AGENT_ENVIRONMENT",
    "local"
)


if not api_key:
    raise ValueError(
        "LANGSMITH_API_KEY is missing in .env"
    )


@ls.traceable(name="voice-ai-agent-connection-test")
def test_agent():
    return {
        "status": "SUCCESS",
        "message": "LangSmith connection test"
    }


try:

    print("=" * 55)
    print("LANGSMITH CONNECTION TEST")
    print("=" * 55)

    print("SDK version:", version("langsmith"))
    print("API key configured: Yes")
    print("Endpoint:", endpoint)
    print("Agent ID:", agent_id)
    print("Environment:", environment)

    if not hasattr(ls, "agent_address"):
        raise RuntimeError(
            "Installed LangSmith SDK does not support "
            "agent addressing."
        )

    client = ls.Client(
        api_url=endpoint,
        api_key=api_key
    )

    run_id = uuid4()

    with ls.tracing_context(
        enabled=True,
        client=client,
        address=ls.agent_address(
            agent_id,
            environment
        )
    ):

        result = test_agent(
            langsmith_extra={"run_id": run_id}
        )

    print("\nTest result:", result)
    print("Run ID:", run_id)

    # Send buffered traces to LangSmith
    client.flush()

    # Verify the trace can be retrieved
    for attempt in range(10):

        try:

            run = client.read_run(run_id)

            print("\nTrace name:", run.name)
            print("Trace received by LangSmith!")

            print("=" * 55)
            print("LANGSMITH INTEGRATION SUCCESSFUL")
            print("=" * 55)

            break

        except LangSmithNotFoundError:

            time.sleep(2)

    else:

        print("\nTrace could not be verified.")
        print("Check the LangSmith dashboard and configuration.")

except Exception as e:

    print("\nLANGSMITH CONNECTION FAILED!")
    print("Error type:", type(e).__name__)
    print(str(e).replace(api_key, "[REDACTED]"))