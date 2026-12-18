from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional
import threading


class ActivityTracker:
    """In-memory ring buffer of actual backend operations for the AWS Activity Proof Panel."""

    def __init__(self, maxlen: int = 200):
        self._lock = threading.Lock()
        self._events: Deque[Dict[str, Any]] = deque(maxlen=maxlen)

    def record(
        self,
        *,
        user_id: Optional[str],
        service: str,
        operation: str,
        mode: str,
        region: str,
        status: str = "ok",
        latency_ms: Optional[float] = None,
        model_id: Optional[str] = None,
        input_tokens: Optional[int] = None,
        output_tokens: Optional[int] = None,
        object_key: Optional[str] = None,
        table_name: Optional[str] = None,
        request_id: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Dict[str, Any]:
        entry: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": user_id or "system",
            "service": service,
            "operation": operation,
            "mode": mode,
            "is_aws": mode == "aws",
            "region": region if mode == "aws" else "local",
            "status": status,
        }
        if latency_ms is not None:
            entry["latency_ms"] = round(latency_ms, 2)
        if model_id:
            entry["model_id"] = model_id
        if input_tokens is not None:
            entry["input_tokens"] = input_tokens
        if output_tokens is not None:
            entry["output_tokens"] = output_tokens
        if object_key:
            entry["object_key"] = object_key
        if table_name:
            entry["table_name"] = table_name
        if request_id:
            entry["request_id"] = request_id
        if note:
            entry["note"] = note

        with self._lock:
            self._events.appendleft(entry)
        return entry

    def list_for_user(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            return [e for e in self._events if e["user_id"] in (user_id, "system")][:limit]


activity_tracker = ActivityTracker()
