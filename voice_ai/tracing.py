import os
from functools import lru_cache

import langsmith as ls

from langchain_core.tracers.context import (
    tracing_v2_enabled
)


@lru_cache(maxsize=1)
def get_langsmith_client(endpoint, api_key):

    return ls.Client(
        api_url=endpoint,
        api_key=api_key
    )


def invoke_graph(graph, payload, config):

    tracing_enabled = (
        os.getenv(
            "LANGSMITH_TRACING",
            "false"
        ).strip().lower() == "true"
    )

    # Normal execution when tracing is disabled
    if not tracing_enabled:

        return graph.invoke(
            payload,
            config=config
        )

    # LangSmith configuration
    api_key = os.getenv("LANGSMITH_API_KEY")

    endpoint = os.getenv(
        "LANGSMITH_ENDPOINT",
        "https://aws.api.smith.langchain.com"
    )

    agent_id = os.getenv(
        "LANGSMITH_AGENT_ID",
        "voice-ai-agent"
    )

    environment = os.getenv(
        "LANGSMITH_AGENT_ENVIRONMENT",
        "local"
    )

    if not api_key:

        raise ValueError(
            "LANGSMITH_API_KEY is missing."
        )

    client = get_langsmith_client(
        endpoint,
        api_key
    )

    address = ls.agent_address(
        agent_id,
        environment
    )

    try:

        # Explicit LangSmith tracing destination
        with ls.tracing_context(
            enabled=True,
            client=client,
            address=address
        ):

            # Enable LangChain and LangGraph tracing
            with tracing_v2_enabled(
                client=client,
                address=address
            ):

                result = graph.invoke(
                    payload,
                    config=config
                )

        return result

    finally:

        # Flush successful and failed traces
        try:

            client.flush()

        except Exception as e:

            print(
                "LangSmith flush warning:",
                type(e).__name__
            )