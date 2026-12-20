import base64
import hashlib
import hmac
import json
from typing import Any, Dict, Tuple

import boto3

from app.config import get_settings


def _canonical_json(payload: Dict[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _hmac_key() -> bytes:
    settings = get_settings()
    return hashlib.sha256(settings.app_secret_key.encode("utf-8")).digest()


def sign_payload(payload: Dict[str, Any]) -> Tuple[str, str]:
    """Return (signature_b64, algorithm). Uses KMS if configured in AWS mode, else HMAC-SHA256."""
    settings = get_settings()
    data = _canonical_json(payload)
    if settings.storage_mode == "aws" and settings.kms_key_id:
        client = boto3.client("kms", region_name=settings.aws_region)
        resp = client.sign(
            KeyId=settings.kms_key_id,
            Message=data,
            MessageType="RAW",
            SigningAlgorithm="RSASSA_PKCS1_V1_5_SHA_256",
        )
        return base64.b64encode(resp["Signature"]).decode("ascii"), "KMS_RSASSA_PKCS1_V1_5_SHA_256"

    sig = hmac.new(_hmac_key(), data, hashlib.sha256).digest()
    return base64.b64encode(sig).decode("ascii"), "HMAC_SHA256"


def verify_payload(payload: Dict[str, Any], signature_b64: str, algorithm: str) -> bool:
    """Verify signature against canonical JSON payload."""
    settings = get_settings()
    data = _canonical_json(payload)
    if algorithm == "KMS_RSASSA_PKCS1_V1_5_SHA_256" and settings.kms_key_id:
        try:
            client = boto3.client("kms", region_name=settings.aws_region)
            resp = client.verify(
                KeyId=settings.kms_key_id,
                Message=data,
                MessageType="RAW",
                Signature=base64.b64decode(signature_b64),
                SigningAlgorithm="RSASSA_PKCS1_V1_5_SHA_256",
            )
            return bool(resp.get("SignatureValid", False))
        except Exception:
            return False

    expected = hmac.new(_hmac_key(), data, hashlib.sha256).digest()
    try:
        provided = base64.b64decode(signature_b64)
    except Exception:
        return False
    return hmac.compare_digest(expected, provided)
