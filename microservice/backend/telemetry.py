import json
import time
import uuid
from datetime import datetime, timezone
from config import TELEMETRY_LOG_PATH

def log_event(
    event_type: str,
    prompt_tokens: int,
    completion_tokens: int,
    latency_ms: float,
    model: str,
    status: str,
    guardrail_triggered: bool = False,
    error: str = None,
):
    record = {
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event_type,
        "model": model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
        "latency_ms": round(latency_ms, 2),
        "status": status,
        "guardrail_triggered": guardrail_triggered,
    }
    if error:
        record["error"] = error

    with open(TELEMETRY_LOG_PATH, "a") as f:
        f.write(json.dumps(record) + "\n")

    return record

def read_telemetry(limit: int = 50) -> list[dict]:
    try:
        with open(TELEMETRY_LOG_PATH, "r") as f:
            lines = f.readlines()
        records = [json.loads(l) for l in lines if l.strip()]
        return records[-limit:][::-1]  # latest first
    except FileNotFoundError:
        return []
