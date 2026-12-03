"""t52 — 신규 상장주 volume_ratio 결함(거래량 그 자체로 나옴) 수정 시험.

VolumeSMA10 이 NULL/0 이하인 종목(상장 후 10주 미만 등)은 분모가 없으므로
volume_ratio 를 숫자로 내보내지 않는다. sector_advanced 의 AC-SAG-028 규칙과
같은 규칙이다:

* volume_ratio = None + volume_ratio_missing_reason = "insufficient_history"
* 진입 후보(volume 급증 조건)는 volume_ratio 가 None 이면 미충족으로 본다

t59 정정(2026-12-04 결정) — t52 가 거래정지 종목까지 덮어썼다. 12-03 null 83개 중
VolumeSMA10 NULL(진짜 신규 상장)은 6개뿐이고 77개는 VolumeSMA10=0(거래정지)이다.
* VolumeSMA10 NULL → None + "insufficient_history"(t52 규칙 유지)
* VolumeSMA10 ≤ 0 이고 Volume ≤ 0(또는 NULL, 거래정지) → 0.0 + 사유 없음(병합 전 표시)
* VolumeSMA10 ≤ 0 이고 Volume > 0(재개 직후) → None + "insufficient_history" 유지

고치기 전 관측(2026-12-03, .moai/state/verify/t52/repro_before.out):
신규상장 volume_ratio=1,657,078.0 · 신규상장2=2,423,265.0 — 거래량 그 자체가
배수로 나왔고 둘 다 진입 후보에 들어갔다.
"""

from __future__ import annotations

import sqlite3
import tempfile

from backend.services.stage_service import get_stage_overview
from my_chart.analysis.stage_classifier import classify_stage, screen_stage2_entry

_DATE = "2026-12-03"

_WEEKLY_DDL = """
CREATE TABLE IF NOT EXISTS stock_prices (
    Name TEXT NOT NULL,
    Date TEXT NOT NULL,
    Open REAL, High REAL, Low REAL, Close REAL,
    Volume REAL, VolumeSMA10 REAL,
    CHG_1W REAL, CHG_1M REAL, CHG_2M REAL, CHG_3M REAL,
    CHG_6M REAL, CHG_9M REAL, CHG_12M REAL,
    SMA10 REAL, SMA20 REAL, SMA40 REAL,
    SMA40_Trend_1M REAL, SMA40_Trend_2M REAL,
    SMA40_Trend_3M REAL, SMA40_Trend_4M REAL,
    MAX10 REAL, MAX52 REAL, min52 REAL, Close_52min REAL,
    RS_1M REAL, RS_2M REAL, RS_3M REAL,
    RS_6M REAL, RS_9M REAL, RS_12M REAL, RS_Line REAL,
    PRIMARY KEY (Name, Date)
)
"""

_RS_DDL = """
CREATE TABLE IF NOT EXISTS relative_strength (
    Name TEXT NOT NULL,
    Date TEXT NOT NULL,
    RS_12M_Rating REAL,
    RS_1M_Rating REAL,
    PRIMARY KEY (Name, Date)
)
"""


def _row(name: str, close: float, volume: float, vol_sma10: float | None,
         sma10: float = 100.0, sma40: float = 80.0) -> tuple:
    """Stage 2 분류 조건(Close > SMA10 > SMA40, 기울기 > 0.5%)을 충족하는 행."""
    return (
        name, _DATE,
        close * 0.99, close * 1.01, close * 0.98, close,
        volume, vol_sma10,
        0.02, 0.05, 0.08, 0.12, 0.20, 0.25, 0.30,
        sma10, 92.0, sma40,
        0.01, None, None, 0.01,
        close * 1.05, close * 1.2, close * 0.7, close - close * 0.7,
        50.0, 55.0, 60.0, 65.0, 70.0, 75.0, 1.1,
    )


def _make_db(extra_vol_sma10_zero: bool = False) -> str:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    conn = sqlite3.connect(tmp.name)
    conn.execute(_WEEKLY_DDL)
    conn.execute(_RS_DDL)
    rows = [
        # 정상: 평균 거래량 80만주, 당일 160만주 → 배수 2.0 (불변 확인용)
        _row("정상", 120.0, 1_600_000.0, 800_000.0),
        # 신규 상장(동원파츠 모사): SMA 는 있으나 평균 거래량 NULL
        _row("신규상장", 50.0, 1_657_078.0, None, 48.0, 45.0),
        # 신규 상장 2(래블업 모사)
        _row("신규상장2", 30.0, 2_423_265.0, None, 29.0, 27.0),
    ]
    if extra_vol_sma10_zero:
        # 재개 직후 모사: 평균이 0인데 당일 거래량 > 0 → 결측 사유 유지(t59)
        rows.append(_row("평균제로", 70.0, 900_000.0, 0.0, 68.0, 66.0))
        # 거래정지 모사: 평균도 0, 당일 거래량도 0 → 0.0 으로 돌아간다(t59)
        rows.append(_row("거래정지", 70.0, 0.0, 0.0, 68.0, 66.0))
        # 거래량 NULL 도 0 으로 접혀 거래정지 취급이다(t59 결정 "또는 NULL").
        # 평균은 0 이므로 NULL 이 아니다 — 이름을 정정했다(리더 검토 46fa565).
        rows.append(_row("거래정지거래량NULL", 70.0, None, 0.0, 68.0, 66.0))
        # 평균 자체가 없는 신규 상장에 당일 거래량 0 — 평균 NULL 은 거래량과
        # 무관하게 결측 사유를 유지한다(리더 검토 정정, 2026-12-04 결정).
        rows.append(_row("신규상장거래0", 40.0, 0.0, None, 38.0, 36.0))
    conn.executemany(
        "INSERT INTO stock_prices VALUES (" + ",".join("?" * 33) + ")", rows)
    for name in {r[0] for r in rows}:
        conn.execute(
            "INSERT INTO relative_strength (Name, Date, RS_12M_Rating) VALUES (?, ?, ?)",
            (name, _DATE, 85.0))
    conn.commit()
    conn.close()
    return tmp.name


# ---------------------------------------------------------------------------
# 고친 뒤 — null + 사유 (AC 방향)
# ---------------------------------------------------------------------------

def test_volratio_null_all_stocks_null_with_reason() -> None:
    """VolumeSMA10 NULL 종목은 volume_ratio=None + 사유, 정상 종목은 값 불변."""
    resp = get_stage_overview(_make_db())
    by_name = {s.name: s for s in resp.all_stocks}

    assert by_name["신규상장"].volume_ratio is None
    assert by_name["신규상장"].volume_ratio_missing_reason == "insufficient_history"
    assert by_name["신규상장2"].volume_ratio is None
    assert by_name["신규상장2"].volume_ratio_missing_reason == "insufficient_history"

    # 정상 종목 — 기존 값(2.0) 그대로, 사유 없음
    assert by_name["정상"].volume_ratio == 2.0
    assert by_name["정상"].volume_ratio_missing_reason is None


def test_volratio_zero_denominator_volume_stays_null_resume() -> None:
    """VolumeSMA10 이 0 이하인데 거래량 > 0(재개 직후)이면 None + 사유를 유지한다(t59)."""
    resp = get_stage_overview(_make_db(extra_vol_sma10_zero=True))
    by_name = {s.name: s for s in resp.all_stocks}

    assert by_name["평균제로"].volume_ratio is None
    assert by_name["평균제로"].volume_ratio_missing_reason == "insufficient_history"


def test_volratio_zero_denominator_halted_returns_zero() -> None:
    """VolumeSMA10 이 0 이하이고 거래량도 0 이하(거래정지)면 0.0 + 사유 없음(t59)."""
    resp = get_stage_overview(_make_db(extra_vol_sma10_zero=True))
    by_name = {s.name: s for s in resp.all_stocks}

    assert by_name["거래정지"].volume_ratio == 0.0
    assert by_name["거래정지"].volume_ratio_missing_reason is None
    # 거래량 NULL 은 0 으로 접혀 거래정지 취급이다(평균은 0 — NULL 아님).
    assert by_name["거래정지거래량NULL"].volume_ratio == 0.0
    assert by_name["거래정지거래량NULL"].volume_ratio_missing_reason is None


def test_volratio_null_sma10_volume_zero_stays_null() -> None:
    """VolumeSMA10 NULL 이면 거래량 0 이어도 null + 사유다(리더 검토 정정 t59)."""
    resp = get_stage_overview(_make_db(extra_vol_sma10_zero=True))
    by_name = {s.name: s for s in resp.all_stocks}

    assert by_name["신규상장거래0"].volume_ratio is None
    assert by_name["신규상장거래0"].volume_ratio_missing_reason == "insufficient_history"


def test_volratio_null_excluded_from_entry_candidates() -> None:
    """volume_ratio 가 None 이면 거래량 급증 조건 미충족 — 진입 후보에서 빠진다."""
    db = _make_db()
    names = [c["name"] for c in screen_stage2_entry(db, _DATE)]
    assert "신규상장" not in names
    assert "신규상장2" not in names
    assert "정상" in names  # 배수 2.0 ≥ 1.5 — 정상 종목은 그대로 후보

    resp = get_stage_overview(db)
    cand_names = [c.name for c in resp.stage2_candidates]
    assert "신규상장" not in cand_names
    assert "정상" in cand_names
    # 후보는 항상 숫자 배수를 갖는다(None 이면 애초에 후보가 아님)
    assert all(c.volume_ratio is not None for c in resp.stage2_candidates)
    assert all(c.volume_ratio_missing_reason is None for c in resp.stage2_candidates)


# ---------------------------------------------------------------------------
# 분류기 수준 — classify_stage 의 volume_ratio 도 같은 규칙
# ---------------------------------------------------------------------------

def test_classify_stage_volume_ratio_none_on_missing_sma10() -> None:
    """classify_stage: VolumeSMA10 NULL → StageResult.volume_ratio None."""
    base = {
        "Name": "신규상장", "Close": 50.0, "SMA10": 48.0, "SMA40": 45.0,
        "SMA40_slope": 0.01, "RS_12M_Rating": 85.0, "CHG_1M": 0.05,
        "Volume": 1_657_078.0, "VolumeSMA10": None,
    }
    assert classify_stage(dict(base)).volume_ratio is None

    normal = dict(base, Name="정상", Volume=1_600_000.0, VolumeSMA10=800_000.0)
    assert classify_stage(normal).volume_ratio == 2.0


def test_classify_stage_volume_ratio_none_on_zero_sma10() -> None:
    """classify_stage: VolumeSMA10 0 이하 + 거래량 > 0(재개 직후)는 None 을 유지한다(t59)."""
    row = {
        "Name": "평균제로", "Close": 70.0, "SMA10": 68.0, "SMA40": 66.0,
        "SMA40_slope": 0.01, "RS_12M_Rating": 85.0, "CHG_1M": 0.05,
        "Volume": 900_000.0, "VolumeSMA10": 0.0,
    }
    assert classify_stage(row).volume_ratio is None


def test_classify_stage_volume_ratio_zero_on_halted() -> None:
    """classify_stage: VolumeSMA10 0 이하 + 거래량 0 이하(거래정지)는 0.0 이다(t59)."""
    halted = {
        "Name": "거래정지", "Close": 70.0, "SMA10": 68.0, "SMA40": 66.0,
        "SMA40_slope": 0.01, "RS_12M_Rating": 85.0, "CHG_1M": 0.05,
        "Volume": 0.0, "VolumeSMA10": 0.0,
    }
    assert classify_stage(dict(halted)).volume_ratio == 0.0
    # 거래량 NULL 도 0 으로 접혀 거래정지 취급이다(t59 결정 "또는 NULL")
    assert classify_stage(dict(halted, Volume=None)).volume_ratio == 0.0
    # 평균 자체가 없는 신규 상장은 거래량 0 이어도 결측이다(리더 검토 정정)
    assert classify_stage(dict(halted, VolumeSMA10=None)).volume_ratio is None
