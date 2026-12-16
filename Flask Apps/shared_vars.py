import os
from pathlib import Path
import google.generativeai as genai


def _load_dotenv() -> None:
    """Load key=value pairs from project root .env into os.environ if unset."""
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.is_file():
        return
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, val)
    except OSError:
        pass


_load_dotenv()

DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")


def get_api_key() -> str:
    return os.environ.get("GEMINI_API_KEY", "").strip()


def is_ai_configured() -> bool:
    return bool(get_api_key())


def configure_client() -> bool:
    api_key = get_api_key()
    if api_key:
        genai.configure(api_key=api_key)
        return True
    return False


configure_client()

# Exposed for compatibility across modules
client = genai
