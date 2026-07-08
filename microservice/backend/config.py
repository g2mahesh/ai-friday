from dotenv import load_dotenv
import os

load_dotenv()

GENAI_BASE_URL   = os.getenv("GENAI_BASE_URL", "https://genailab.tcs.in/v1")
GENAI_API_KEY    = os.getenv("GENAI_API_KEY", "")
GENAI_MODEL      = os.getenv("GENAI_MODEL", "genailab-maas-gpt-35-turbo")
EMBEDDING_MODEL  = os.getenv("EMBEDDING_MODEL", "azure/genailab-maas-text-embedding-3-large")
MAX_TOKENS       = int(os.getenv("MAX_TOKENS", "1024"))
VECTOR_STORE_PATH  = os.getenv("VECTOR_STORE_PATH", "data/vector_store.json")
TELEMETRY_LOG_PATH = os.getenv("TELEMETRY_LOG_PATH", "data/telemetry.jsonl")
CHAT_HISTORY_PATH  = os.getenv("CHAT_HISTORY_PATH", "data/chat_history.json")
