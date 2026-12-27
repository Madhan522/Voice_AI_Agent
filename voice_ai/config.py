import os
from dataclasses import dataclass
from dotenv import load_dotenv

def configure():
    load_dotenv()
    # Streamlit Cloud exports top-level secrets as environment variables.
    # Never copy credentials into state, logs, or traces.
    
def flag(name, default="false"):
    return os.getenv(name, default).lower() in ("true", "1", "yes")

@dataclass(frozen=True)
class Settings:
    mode: str
    use_llm: bool
    database_url: str
    mongodb_uri: str
    mongodb_database: str
    tracing: bool
    gemini_model: str

    @classmethod
    def load(cls):
        configure()
        mode = os.getenv("APP_MODE", "demo").lower()
        if mode not in ("demo", "live"):
            raise ValueError("APP_MODE must be demo or live")
        llm = flag("USE_LLM")
        db = os.getenv("DATABASE_URL", "")
        mongo = os.getenv("MONGODB_URI", "")
        model = os.getenv("GEMINI_MODEL", "")
        if mode == "live" and (not db or not mongo):
            raise ValueError("Live mode needs DATABASE_URL and MONGODB_URI")
        if llm and (not os.getenv("GOOGLE_API_KEY") or not model):
            raise ValueError("USE_LLM=true needs GOOGLE_API_KEY and GEMINI_MODEL")
        tracing = flag("LANGSMITH_TRACING")
        if tracing and not os.getenv("LANGSMITH_API_KEY"):
            raise ValueError("Tracing needs LANGSMITH_API_KEY")
        return cls(mode,llm,db,mongo,os.getenv("MONGODB_DATABASE","voice_ai"),tracing,model)
