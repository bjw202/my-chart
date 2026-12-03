"""SPEC-STAGE-EARLY-SLOPE-001 — 서비스 시험 (AC-ESL-008·010).

AC-008: /api/stage/overview 의 distribution·all_stocks 가 Rebound 를 stage 4 로
집계하고 ``stage_detail="Stage 4 Rebound"`` 문자열을 내리며, 응답 키 집합(최상위·
all_stocks 항목)이 병합 main 35f864c 기준과 같은지(새 키 없음 — 결정 D6) 단언한다.
AC-010: 섹터 Stage 2 %(소분류 stage2_pct·sector_metrics 집계)가 Rebound 를
Stage 2 분자·분모 계산에서 자동으로 뺀다(코드 변경 없이 분류기만 따라감).
"""

from __future__ import annotations

import sqlite3
import tempfile

from backend.services.sector_detail_service import get_sector_detail
from backend.services.stage_service import get_stage_overview

# ---------------------------------------------------------------------------
# 합성 주봉 DB (backend/tests/test_stage_service.py 방식 — 33열, trend4m 비율)
# ---------------------------------------------------------------------------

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

_DATE = "2026-12-04"


def _row(name: str, close: float, sma10: float | None, sma40: float | None,
         sma40_trend_4m: float | None = None) -> tuple:
    return (
        name, _DATE,
        close * 0.99, close * 1.01, close * 0.98, close,
        1_000_000.0, 800_000.0,
        0.02, 0.05, 0.08, 0.12, 0.20, 0.25, 0.30,
        sma10, 92.0, sma40,
        sma40_trend_4m, None, None, sma40_trend_4m,
        close * 1.05, close * 1.2, close * 0.7, close - close * 0.7,
        50.0, 55.0, 60.0, 65.0, 70.0, 75.0, 1.1,
    )


def _make_db(rows: list[tuple], rs: dict[str, float] | None = None) -> str:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    conn = sqlite3.connect(tmp.name)
    conn.execute(_WEEKLY_DDL)
    conn.execute(_RS_DDL)
    conn.executemany(
        "INSERT INTO stock_prices VALUES (" + ",".join("?" * 33) + ")", rows)
    for name, rating in (rs or {}).items():
        conn.execute(
            "INSERT INTO relative_strength (Name, Date, RS_12M_Rating) VALUES (?, ?, ?)",
            (name, _DATE, rating))
    conn.commit()
    conn.close()
    return tmp.name


# AC-008 응답 키 집합 고정 — 병합 main 35f864c(=t52 병합 후) 실측값. 이 SPEC 은
# 키를 하나도 더하지 않는다(결정 D6). 키가 늘면 이 시험이 RED 가 된다.
_TOP_KEYS = frozenset({
    "all_stocks", "as_of_date", "as_of_is_partial_week", "baseline_date",
    "benchmark", "by_sector", "data", "distribution", "excluded",
    "grid_version", "market_filter", "pbg_thresholds", "return_window_days",
    "stage2_candidates", "stage_ma", "trading_value_window_days",
    "tv_thresholds", "tv_windows", "w1_definition_id", "w1_label",
    "w1_window_end", "w1_window_start", "warnings", "weak_base_thresholds",
    "weight_cap",
})
_STOCK_KEYS = frozenset({
    "avg_tv_5d", "avg_tv_60d", "chg_1m", "chg_1w", "chg_3m", "close", "code",
    "dd_52w_pct", "is_tv_leader", "market", "name", "near_52w_high",
    "overheat", "rs_12m", "rs_1m", "rs_missing_reason", "sector_major",
    "sector_minor", "sma200", "sma50", "stage", "stage_basis", "stage_detail",
    "stage_missing_reason", "trading_value", "tv_rank_in_group",
    "tv_share_in_group", "ud_tv_ratio", "volume_ratio",
    "volume_ratio_missing_reason", "weak_base", "weekly30", "weight_in_sector",
})


class TestOverviewDistributionAndKeys:
    def test_rebound_counted_as_stage4_with_new_detail(self) -> None:
        """AC-ESL-008: Rebound 1·Early 1·정식 Stage 2 1·Stage 4 1 합성 DB 에서
        distribution.stage2=2·stage4=2, Rebound 행 stage_detail 은
        "Stage 4 Rebound" 다.
        """
        db_path = _make_db([
            # Rebound: close>sma40(105>100), slope -0.21, close<sma10(105<110)
            _row("리바운드", close=105.0, sma10=110.0, sma40=100.0,
                 sma40_trend_4m=-0.21),
            # Early(완만): slope -0.07
            _row("얼리", close=105.0, sma10=110.0, sma40=100.0,
                 sma40_trend_4m=-0.07),
            # 정식 Stage 2 Strong
            _row("정식이", close=120.0, sma10=100.0, sma40=80.0,
                 sma40_trend_4m=0.02),
            # 우선순위 1 Stage 4
            _row("사분기", close=70.0, sma10=90.0, sma40=100.0,
                 sma40_trend_4m=-0.21),
        ], rs={"리바운드": 75.0, "얼리": 75.0, "정식이": 80.0, "사분기": 30.0})

        resp = get_stage_overview(db_path)

        assert resp.distribution.stage2 == 2
        assert resp.distribution.stage4 == 2
        by_name = {s.name: s for s in resp.all_stocks}
        assert by_name["리바운드"].stage == 4
        assert by_name["리바운드"].stage_detail == "Stage 4 Rebound"
        assert by_name["얼리"].stage == 2
        assert by_name["얼리"].stage_detail == "Stage 2 Early"
        assert by_name["정식이"].stage_detail == "Stage 2 Strong"
        assert by_name["사분기"].stage_detail == "Stage 4"

    def test_response_key_sets_unchanged(self) -> None:
        """AC-ESL-008(결정 D6): 응답 최상위·all_stocks 항목의 키 집합이 병합 main
        기준과 같다 — 새 키 없음.
        """
        db_path = _make_db([
            _row("리바운드", close=105.0, sma10=110.0, sma40=100.0,
                 sma40_trend_4m=-0.21),
        ], rs={"리바운드": 75.0})

        resp = get_stage_overview(db_path)

        assert set(resp.model_dump().keys()) == _TOP_KEYS
        assert set(resp.all_stocks[0].model_dump().keys()) == _STOCK_KEYS


# ---------------------------------------------------------------------------
# AC-ESL-010 — 섹터 Stage 2 % 는 Rebound 를 뺀다
# ---------------------------------------------------------------------------

_STOCK_META_ROWS = [
    # (code, name, sector_major, sector_minor, rs_12m, close, sma50, sma200, chg_1m)
    ("B001", "정식이", "IT", "소프트웨어", 80.0, 120.0, 100.0, 80.0, 5.0),
    ("B002", "얼리", "IT", "소프트웨어", 75.0, 105.0, 110.0, 100.0, 5.0),
    ("B003", "리바운드", "IT", "소프트웨어", 75.0, 105.0, 110.0, 100.0, 5.0),
    ("B004", "사분기", "IT", "소프트웨어", 30.0, 70.0, 90.0, 100.0, -3.0),
    ("B005", "결측이", "IT", "소프트웨어", 50.0, 50.0, None, None, 1.0),
]


def _make_stock_meta_db() -> str:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    conn = sqlite3.connect(tmp.name)
    conn.execute(
        """CREATE TABLE stock_meta (
            code TEXT, name TEXT, sector_major TEXT, sector_minor TEXT,
            rs_12m REAL, close REAL, sma50 REAL, sma200 REAL, chg_1m REAL
        )""")
    conn.executemany("INSERT INTO stock_meta VALUES (?,?,?,?,?,?,?,?,?)",
                     _STOCK_META_ROWS)
    conn.commit()
    conn.close()
    return tmp.name


class TestSectorStage2PctExcludesRebound:
    def test_minor_group_stage2_pct_excludes_rebound(self) -> None:
        """AC-ESL-010: 같은 섹터 5종목(정식 2·Early 완만 1·Rebound 1·Stage 4 1·
        SMA40 None 1)에서 소분류 stage2_pct 는 50.0 이다(분모 4, 분자 2).
        Rebound 를 포함하면 75.0 이다. SMA40 None 은 분모에서 빠진다(5 분모면 40.0).
        """
        db_path = _make_stock_meta_db()
        weekly_db_path = _make_db([
            _row("정식이", close=120.0, sma10=100.0, sma40=80.0,
                 sma40_trend_4m=0.02),
            _row("얼리", close=105.0, sma10=110.0, sma40=100.0,
                 sma40_trend_4m=-0.07),
            _row("리바운드", close=105.0, sma10=110.0, sma40=100.0,
                 sma40_trend_4m=-0.21),
            _row("사분기", close=70.0, sma10=90.0, sma40=100.0,
                 sma40_trend_4m=-0.21),
            _row("결측이", close=50.0, sma10=None, sma40=None),
        ], rs={"정식이": 80.0, "얼리": 75.0, "리바운드": 75.0, "사분기": 30.0,
               "결측이": 50.0})

        result = get_sector_detail(db_path, "IT", weekly_db_path=weekly_db_path)

        sw = next(s for s in result.sub_sectors if s.name == "소프트웨어")
        assert sw.stock_count == 5
        assert abs(sw.stage2_pct - 50.0) < 0.01, (
            f"stage2_pct={sw.stage2_pct}, 기대 50.0 (Rebound 포함 시 75.0, "
            f"결측 포함 시 40.0)")

    def test_sector_metrics_aggregation_excludes_rebound(self) -> None:
        """AC-ESL-010 집계 경로: sector_metrics._build_member 의 stage2 플래그는
        classify_stage 를 따라 Rebound 를 False 로 만들고, _aggregate_members 의
        stage2_pct 는 50.0 이다(476행 정의 — sum(True)/len(valid)*100).
        """
        from my_chart.analysis.sector_metrics import (
            _aggregate_members,
            _build_member,
        )

        rows = {
            "정식이": dict(Name="정식이", Close=120.0, SMA10=100.0, SMA40=80.0,
                           SMA40_slope=0.02, RS_12M_Rating=80.0),
            "얼리": dict(Name="얼리", Close=105.0, SMA10=110.0, SMA40=100.0,
                         SMA40_slope=-0.07, RS_12M_Rating=75.0),
            "리바운드": dict(Name="리바운드", Close=105.0, SMA10=110.0, SMA40=100.0,
                             SMA40_slope=-0.21, RS_12M_Rating=75.0),
            "사분기": dict(Name="사분기", Close=70.0, SMA10=90.0, SMA40=100.0,
                           SMA40_slope=-0.21, RS_12M_Rating=30.0),
            "결측이": dict(Name="결측이", Close=50.0, SMA10=None, SMA40=None,
                           SMA40_slope=None, RS_12M_Rating=50.0),
        }
        members = [
            _build_member(name, row, caps={}, high52_map={})
            for name, row in rows.items()
        ]
        # 플래그 관측: 정식·Early True, Rebound·Stage4 False, 결측 None
        flags = {m.name: m.stage2 for m in members}
        assert flags == {"정식이": True, "얼리": True, "리바운드": False,
                         "사분기": False, "결측이": None}

        aggregate, _fallback = _aggregate_members("소프트웨어", members)
        stage2_pct = aggregate.stage2_pct
        value = None if stage2_pct is None else stage2_pct.value
        assert abs(value - 50.0) < 0.01, (
            f"집계 stage2_pct={value}, 기대 50.0")
