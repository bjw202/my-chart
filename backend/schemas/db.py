"""Pydantic schemas for /api/db endpoints (DB update, status, metadata)."""

from __future__ import annotations

from pydantic import BaseModel


class UpdateProgress(BaseModel):
    """SSE event payload for GET /api/db/status progress stream.

    SPEC-DATA-FRESHNESS-001 REQ-DFR-001/002 — 종결 상태는 진행률 추정이 아니라
    명시적 필드로 전달한다. 기존 5개 필드는 그대로 두고 추가만 한다(REQ-DFR-002).
    """

    phase: str
    progress: float  # 0.0 - 100.0
    current_stock: str | None = None
    total: int
    eta_seconds: float | None = None
    # 진행 중 None, 성공 종결 "success", 실패 종결 "failure" (REQ-DFR-001/002).
    status: str | None = None
    # 실패 종결 때 백엔드 오류 문구 (REQ-DFR-002). 성공·진행 중 None.
    error_message: str | None = None


class LastUpdated(BaseModel):
    """Response payload for GET /api/db/last-updated."""

    last_updated: str | None = None  # ISO timestamp of last DB update
    latest_data_date: str | None = None  # Latest date in stock_prices (YYYY-MM-DD)
    daily_db_size: int  # bytes
    weekly_db_size: int  # bytes


class UpdateResult(BaseModel):
    """Final result summary emitted when DB update completes."""

    status: str  # "completed" | "error"
    success_count: int
    skipped_count: int
    error_count: int
    skipped_codes: list[str]
