import os

from dotenv import load_dotenv

# Keys and LangSmith settings come from .env (see .env.example).
load_dotenv()
if os.environ.get("LANGSMITH_API_KEY"):
    os.environ.setdefault("LANGSMITH_TRACING", "true")
    os.environ.setdefault("LANGSMITH_PROJECT", "intent-spec")
