import time
from typing import Any, Dict
import boto3
from fastapi import APIRouter, Depends

from app.config import get_settings
from app.core.activity import activity_tracker
from app.core.security import get_current_user

router = APIRouter(tags=["aws-proof"])


@router.get("/api/mode")
def get_modes():
    settings = get_settings()
    return {
        "badges": settings.mode_badges(),
        "storage_mode": settings.storage_mode,
        "db_mode": settings.db_mode,
        "ai_mode": settings.ai_mode,
        "auth_mode": settings.auth_mode,
        "aws_region": settings.aws_region,
        "bedrock_model_id": settings.bedrock_model_id if settings.ai_mode == "aws" else "demo-deterministic-v1",
        "cloudwatch_log_group": settings.cloudwatch_log_group,
    }


@router.get("/api/health/aws")
def health_aws():
    """Live connectivity checks for S3, DynamoDB, and Bedrock. Never fakes a pass."""
    settings = get_settings()
    checks: Dict[str, Any] = {}

    # S3 check
    if settings.storage_mode != "aws" or not settings.s3_bucket_name:
        checks["s3"] = {"status": "not_aws", "message": "STORAGE_MODE is local or S3_BUCKET_NAME is empty."}
    else:
        t0 = time.perf_counter()
        try:
            boto3.client("s3", region_name=settings.aws_region).head_bucket(Bucket=settings.s3_bucket_name)
            checks["s3"] = {"status": "pass", "bucket": settings.s3_bucket_name, "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
        except Exception as exc:
            checks["s3"] = {"status": "fail", "message": str(exc)}

    # DynamoDB check
    if settings.db_mode != "aws":
        checks["dynamodb"] = {"status": "not_aws", "message": "DB_MODE is local."}
    else:
        t0 = time.perf_counter()
        try:
            desc = boto3.client("dynamodb", region_name=settings.aws_region).describe_table(TableName=settings.dynamodb_table_name)
            checks["dynamodb"] = {"status": "pass", "table": settings.dynamodb_table_name, "table_status": desc["Table"]["TableStatus"], "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
        except Exception as exc:
            checks["dynamodb"] = {"status": "fail", "message": str(exc)}

    # Bedrock check
    if settings.ai_mode != "aws":
        checks["bedrock"] = {"status": "not_aws", "message": "AI_MODE is demo (not calling AWS Bedrock)."}
    else:
        t0 = time.perf_counter()
        try:
            resp = boto3.client("bedrock-runtime", region_name=settings.aws_region).converse(
                modelId=settings.bedrock_model_id,
                messages=[{"role": "user", "content": [{"text": "Reply with OK"}]}],
                inferenceConfig={"maxTokens": 8, "temperature": 0.0},
            )
            checks["bedrock"] = {
                "status": "pass",
                "model_id": settings.bedrock_model_id,
                "usage": resp.get("usage", {}),
                "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
            }
        except Exception as exc:
            checks["bedrock"] = {"status": "fail", "model_id": settings.bedrock_model_id, "message": str(exc)}

    return {
        "region": settings.aws_region,
        "cloudwatch_log_group": settings.cloudwatch_log_group,
        "checks": checks,
    }


@router.get("/api/aws/activity")
def get_aws_activity(current_user: dict = Depends(get_current_user)):
    settings = get_settings()
    events = activity_tracker.list_for_user(current_user["user_id"], limit=60)
    return {
        "modes": settings.mode_badges(),
        "region": settings.aws_region,
        "cloudwatch_log_group": settings.cloudwatch_log_group,
        "events": events,
    }
