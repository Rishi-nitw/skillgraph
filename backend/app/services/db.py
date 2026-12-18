from abc import ABC, abstractmethod
from datetime import datetime, timezone
import json
import sqlite3
import threading
import time
from typing import Any, Dict, List, Optional

import boto3
from boto3.dynamodb.conditions import Key

from app.config import get_settings
from app.core.activity import activity_tracker


class DatabaseAdapter(ABC):
    """Single-table design interface matching DynamoDB PK/SK + GSI1 access patterns."""

    @abstractmethod
    def put_item(self, item: Dict[str, Any], user_id: Optional[str] = None) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_item(self, pk: str, sk: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def query_by_prefix(self, pk: str, sk_prefix: str, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def query_gsi1(self, gsi1pk: str, gsi1sk_prefix: str = "", user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def delete_item(self, pk: str, sk: str, user_id: Optional[str] = None) -> bool:
        pass

    @abstractmethod
    def delete_all_for_user(self, user_id: str) -> int:
        pass


class LocalSQLiteDB(DatabaseAdapter):
    """Local SQLite adapter implementing the exact DynamoDB single-table PK/SK + GSI1 model."""

    def __init__(self, db_path: str):
        self._db_path = db_path
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS items (
                        pk TEXT NOT NULL,
                        sk TEXT NOT NULL,
                        gsi1pk TEXT,
                        gsi1sk TEXT,
                        data TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        PRIMARY KEY (pk, sk)
                    )
                    """
                )
                conn.execute("CREATE INDEX IF NOT EXISTS idx_gsi1 ON items (gsi1pk, gsi1sk)")
                conn.commit()
            finally:
                conn.close()

    def put_item(self, item: Dict[str, Any], user_id: Optional[str] = None) -> Dict[str, Any]:
        t0 = time.perf_counter()
        pk = item["PK"]
        sk = item["SK"]
        gsi1pk = item.get("GSI1PK")
        gsi1sk = item.get("GSI1SK")
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO items (pk, sk, gsi1pk, gsi1sk, data, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(pk, sk) DO UPDATE SET
                        gsi1pk=excluded.gsi1pk,
                        gsi1sk=excluded.gsi1sk,
                        data=excluded.data,
                        updated_at=excluded.updated_at
                    """,
                    (pk, sk, gsi1pk, gsi1sk, json.dumps(item, default=str), now),
                )
                conn.commit()
            finally:
                conn.close()
        activity_tracker.record(
            user_id=user_id,
            service="Database",
            operation="PutItem",
            mode="local",
            region="local",
            table_name="local_sqlite:items",
            latency_ms=(time.perf_counter() - t0) * 1000,
            note=f"SK prefix {sk.split('#')[0]}",
        )
        return item

    def get_item(self, pk: str, sk: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        t0 = time.perf_counter()
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT data FROM items WHERE pk = ? AND sk = ?", (pk, sk)).fetchone()
            finally:
                conn.close()
        activity_tracker.record(
            user_id=user_id,
            service="Database",
            operation="GetItem",
            mode="local",
            region="local",
            table_name="local_sqlite:items",
            latency_ms=(time.perf_counter() - t0) * 1000,
        )
        return json.loads(row["data"]) if row else None

    def query_by_prefix(self, pk: str, sk_prefix: str, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        t0 = time.perf_counter()
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT data FROM items WHERE pk = ? AND sk LIKE ? ORDER BY sk ASC",
                    (pk, f"{sk_prefix}%"),
                ).fetchall()
            finally:
                conn.close()
        activity_tracker.record(
            user_id=user_id,
            service="Database",
            operation="QueryPrefix",
            mode="local",
            region="local",
            table_name="local_sqlite:items",
            latency_ms=(time.perf_counter() - t0) * 1000,
            note=f"prefix={sk_prefix}",
        )
        return [json.loads(r["data"]) for r in rows]

    def query_gsi1(self, gsi1pk: str, gsi1sk_prefix: str = "", user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                if gsi1sk_prefix:
                    rows = conn.execute(
                        "SELECT data FROM items WHERE gsi1pk = ? AND gsi1sk LIKE ?",
                        (gsi1pk, f"{gsi1sk_prefix}%"),
                    ).fetchall()
                else:
                    rows = conn.execute("SELECT data FROM items WHERE gsi1pk = ?", (gsi1pk,)).fetchall()
            finally:
                conn.close()
        return [json.loads(r["data"]) for r in rows]

    def delete_item(self, pk: str, sk: str, user_id: Optional[str] = None) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute("DELETE FROM items WHERE pk = ? AND sk = ?", (pk, sk))
                conn.commit()
                deleted = cur.rowcount > 0
            finally:
                conn.close()
        activity_tracker.record(
            user_id=user_id,
            service="Database",
            operation="DeleteItem",
            mode="local",
            region="local",
            table_name="local_sqlite:items",
        )
        return deleted

    def delete_all_for_user(self, user_id: str) -> int:
        pk = f"USER#{user_id}"
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute("DELETE FROM items WHERE pk = ?", (pk,))
                conn.commit()
                return cur.rowcount
            finally:
                conn.close()


class DynamoDBAdapter(DatabaseAdapter):
    """Real AWS DynamoDB single-table adapter with GSI1."""

    def __init__(self, table_name: str, region: str):
        self._table_name = table_name
        self._region = region
        self._ddb = boto3.resource("dynamodb", region_name=region)
        self._table = self._ddb.Table(table_name)

    def put_item(self, item: Dict[str, Any], user_id: Optional[str] = None) -> Dict[str, Any]:
        t0 = time.perf_counter()
        self._table.put_item(Item=item)
        activity_tracker.record(
            user_id=user_id,
            service="DynamoDB",
            operation="PutItem",
            mode="aws",
            region=self._region,
            table_name=self._table_name,
            latency_ms=(time.perf_counter() - t0) * 1000,
            note=f"SK prefix {item.get('SK', '').split('#')[0]}",
        )
        return item

    def get_item(self, pk: str, sk: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        t0 = time.perf_counter()
        resp = self._table.get_item(Key={"PK": pk, "SK": sk})
        activity_tracker.record(
            user_id=user_id,
            service="DynamoDB",
            operation="GetItem",
            mode="aws",
            region=self._region,
            table_name=self._table_name,
            latency_ms=(time.perf_counter() - t0) * 1000,
        )
        return resp.get("Item")

    def query_by_prefix(self, pk: str, sk_prefix: str, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        t0 = time.perf_counter()
        resp = self._table.query(
            KeyConditionExpression=Key("PK").eq(pk) & Key("SK").begins_with(sk_prefix)
        )
        activity_tracker.record(
            user_id=user_id,
            service="DynamoDB",
            operation="Query",
            mode="aws",
            region=self._region,
            table_name=self._table_name,
            latency_ms=(time.perf_counter() - t0) * 1000,
            note=f"prefix={sk_prefix}",
        )
        return resp.get("Items", [])

    def query_gsi1(self, gsi1pk: str, gsi1sk_prefix: str = "", user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        t0 = time.perf_counter()
        expr = Key("GSI1PK").eq(gsi1pk)
        if gsi1sk_prefix:
            expr = expr & Key("GSI1SK").begins_with(gsi1sk_prefix)
        resp = self._table.query(IndexName="GSI1", KeyConditionExpression=expr)
        activity_tracker.record(
            user_id=user_id,
            service="DynamoDB",
            operation="QueryGSI1",
            mode="aws",
            region=self._region,
            table_name=self._table_name,
            latency_ms=(time.perf_counter() - t0) * 1000,
        )
        return resp.get("Items", [])

    def delete_item(self, pk: str, sk: str, user_id: Optional[str] = None) -> bool:
        self._table.delete_item(Key={"PK": pk, "SK": sk})
        activity_tracker.record(
            user_id=user_id,
            service="DynamoDB",
            operation="DeleteItem",
            mode="aws",
            region=self._region,
            table_name=self._table_name,
        )
        return True

    def delete_all_for_user(self, user_id: str) -> int:
        items = self.query_by_prefix(f"USER#{user_id}", "", user_id=user_id)
        with self._table.batch_writer() as batch:
            for item in items:
                batch.delete_item(Key={"PK": item["PK"], "SK": item["SK"]})
        return len(items)


_db_instance: Optional[DatabaseAdapter] = None


def get_db() -> DatabaseAdapter:
    global _db_instance
    if _db_instance is None:
        settings = get_settings()
        if settings.db_mode == "aws":
            _db_instance = DynamoDBAdapter(settings.dynamodb_table_name, settings.aws_region)
        else:
            _db_instance = LocalSQLiteDB(settings.local_db_path)
    return _db_instance
