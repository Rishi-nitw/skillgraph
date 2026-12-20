import os
from functools import lru_cache
from typing import Dict, List
from pydantic_settings import BaseSettings, SettingsConfigDict


# Configurable, versioned gap scoring weights (deterministic Python)
SCORING_METHODOLOGY = {
    "version": "1.0",
    "importance_weights": {
        "must_have": 3.0,
        "preferred": 2.0,
        "nice_to_have": 1.0,
    },
    "evidence_multipliers": {
        "claimed": 0.4,
        "demonstrated": 0.8,
        "verified": 1.0,
    },
    "proficiency_caps": {
        "claimed_max": 2.0,      # Resume keyword alone cannot claim mastery
        "demonstrated_max": 3.5, # GitHub evidence / project
        "verified_max": 4.0,     # Passed assessment quiz
    },
    "default_required_proficiency": {
        "must_have": 3.0,
        "preferred": 2.0,
        "nice_to_have": 1.5,
    },
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Mode switches
    storage_mode: str = "local"   # local | aws
    db_mode: str = "local"        # local | aws
    ai_mode: str = "demo"         # demo | aws
    auth_mode: str = "local"      # local | aws

    # App
    app_env: str = "development"
    app_secret_key: str = "dev-only-secret-change-in-production-skillgraph-2026"
    jwt_expire_minutes: int = 1440
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_mb: int = 5

    # Local paths
    local_db_path: str = "./local_data.db"
    local_storage_dir: str = "./local_storage"

    # AWS
    aws_region: str = "us-east-1"
    s3_bucket_name: str = ""
    dynamodb_table_name: str = "skillgraph-main"
    bedrock_model_id: str = "amazon.nova-lite-v1:0"
    bedrock_max_tokens: int = 2048
    bedrock_daily_call_cap: int = 50
    quiz_cross_check: bool = True
    cloudwatch_log_group: str = "/aws/lambda/skillgraph-api"
    kms_key_id: str = ""

    # Cognito
    cognito_user_pool_id: str = ""
    cognito_client_id: str = ""

    # GitHub
    github_token: str = ""

    # Scoring
    scoring_version: str = "1.0"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def mode_badges(self) -> Dict[str, str]:
        return {
            "storage": "AWS Connected" if self.storage_mode == "aws" else "Local Development Mode",
            "db": "AWS Connected" if self.db_mode == "aws" else "Local Development Mode",
            "ai": "AWS Connected" if self.ai_mode == "aws" else "AI Demo Mode",
            "auth": "AWS Connected" if self.auth_mode == "aws" else "Local Development Mode",
        }


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.app_env == "production" and settings.app_secret_key == "dev-only-secret-change-in-production-skillgraph-2026":
        raise RuntimeError("APP_SECRET_KEY must be set to a strong secret when APP_ENV=production.")
    return settings
