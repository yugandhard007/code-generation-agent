"""Save results. S3 in the cloud, a local folder otherwise."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

EXTENSIONS = {
    "python": "py", "javascript": "js", "typescript": "ts", "java": "java", "go": "go",
    "rust": "rs", "cpp": "cpp", "c": "c", "csharp": "cs", "ruby": "rb", "php": "php",
    "kotlin": "kt", "swift": "swift", "bash": "sh", "sql": "sql", "scala": "scala", "r": "r",
}


def object_prefix(now: datetime | None = None) -> str:
    """``code-output/2026/12/09/T053012Z-1a2b3c4d`` - sortable and collision-free.

    The starter used ``HHMMSS.py``, so two requests in the same second (or the
    same time on another day) overwrote each other.
    """
    now = now or datetime.now(timezone.utc)
    return f"code-output/{now:%Y/%m/%d}/T{now:%H%M%S}Z-{uuid.uuid4().hex[:8]}"


def extension_for(language: str) -> str:
    return EXTENSIONS.get(language, "txt")


class S3Store:
    def __init__(self, bucket: str, client=None):
        if client is None:
            import boto3

            client = boto3.client("s3")
        self.bucket, self._s3 = bucket, client

    def save(self, prefix: str, code: str, language: str, tests: str | None, meta: dict) -> dict:
        keys = {"code": f"{prefix}/solution.{extension_for(language)}", "meta": f"{prefix}/result.json"}
        self._s3.put_object(Bucket=self.bucket, Key=keys["code"], Body=code.encode(), ContentType="text/plain")
        if tests:
            keys["tests"] = f"{prefix}/test_solution.py"
            self._s3.put_object(Bucket=self.bucket, Key=keys["tests"], Body=tests.encode(), ContentType="text/plain")
        self._s3.put_object(
            Bucket=self.bucket, Key=keys["meta"], Body=json.dumps(meta, indent=2).encode(),
            ContentType="application/json",
        )
        return {k: f"s3://{self.bucket}/{v}" for k, v in keys.items()}


class LocalStore:
    def __init__(self, root: str | Path = "outputs"):
        self.root = Path(root)

    def save(self, prefix: str, code: str, language: str, tests: str | None, meta: dict) -> dict:
        folder = self.root / prefix
        folder.mkdir(parents=True, exist_ok=True)
        paths = {"code": folder / f"solution.{extension_for(language)}", "meta": folder / "result.json"}
        paths["code"].write_text(code, encoding="utf-8")
        if tests:
            paths["tests"] = folder / "test_solution.py"
            paths["tests"].write_text(tests, encoding="utf-8")
        paths["meta"].write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return {k: str(v) for k, v in paths.items()}
