from collections import defaultdict
from datetime import date
import threading
import time
from fastapi import HTTPException, status

from app.config import get_settings


class RateLimiterAndBudgetGuard:
    """Per-user sliding-window rate limiter and daily AI call budget guard."""

    def __init__(self, max_per_minute: int = 20):
        self._lock = threading.Lock()
        self._max_per_minute = max_per_minute
        self._hits = defaultdict(list)
        self._daily_ai_calls = defaultdict(int)

    def check_rate_limit(self, user_id: str, bucket: str = "ai") -> None:
        key = f"{user_id}:{bucket}"
        now = time.time()
        window_start = now - 60.0
        with self._lock:
            recent = [t for t in self._hits[key] if t >= window_start]
            if len(recent) >= self._max_per_minute:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded for AI endpoint. Please wait a minute.",
                )
            recent.append(now)
            self._hits[key] = recent

    def check_and_increment_daily_ai(self, user_id: str) -> None:
        settings = get_settings()
        today = date.today().isoformat()
        if settings.db_mode == "aws":
            import boto3
            from botocore.exceptions import ClientError

            ddb = boto3.client("dynamodb", region_name=settings.aws_region)
            try:
                ddb.update_item(
                    TableName=settings.dynamodb_table_name,
                    Key={"PK": {"S": f"USER#{user_id}"}, "SK": {"S": f"AIUSAGE#{today}"}},
                    UpdateExpression="ADD call_count :inc",
                    ConditionExpression="attribute_not_exists(call_count) OR call_count < :cap",
                    ExpressionAttributeValues={
                        ":inc": {"N": "1"},
                        ":cap": {"N": str(settings.bedrock_daily_call_cap)},
                    },
                )
            except ClientError as exc:
                if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail=f"Daily AI call cap ({settings.bedrock_daily_call_cap}) reached.",
                    )
                raise
            return

        key = f"{user_id}:{today}"
        with self._lock:
            if self._daily_ai_calls[key] >= settings.bedrock_daily_call_cap:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Daily AI call cap ({settings.bedrock_daily_call_cap}) reached.",
                )
            self._daily_ai_calls[key] += 1


rate_limiter = RateLimiterAndBudgetGuard()
