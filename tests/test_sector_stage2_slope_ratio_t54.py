# coding: utf-8
"""t54 — 섹터 집계(Stage 2 %)의 40주선 기울기 입력 결함 재현 시험.

저장 열 ``SMA40_Trend_4M`` 은 이미 "40주선의 16주 변화율" 비율이다(운영 DB 실측:
삼성전자 2026-12-03 기준일 저장값 0.184620 = (247,822.5 − 209,200.0) / 209,200.0).
종목 Stage 로더(``stage_classifier._load_stocks_for_classification``)는 이 저장
비율을 기울기 입력으로 그대로 쓴다.

그런데 섹터 집계(``sector_metrics._load_weekly_snapshot``)는 이 비율을
"16주 전 40주선 가격"으로 보고 ``_compute_slope(sma40, 비율)`` 을 계산해 왔다.
결과는 비율의 부호만 남은 거대한 값이라, 기울기 기준(> 0.5%, < −1%,
|x| < 0.5%)이 사실상 부호 판정이 됐다.

이 시험은 비율 0.02(상승)·−0.003(평탄)·−0.03(하락) 픽스처로, 섹터 경로의 Stage
판정이 종목 Stage(classify_stage — 저장 비율을 기울기로 쓰는)와 같은지 검증한다.
평탄 종목(−0.003)은 결함이 있으면 부호만으로 Stage 4 로 판정되지만(진짜 판정은
Stage 1), 고친 뒤에는 두 경로가 같은 판정에 도달한다.

SMA40_Trend_4M NULL 유지(t58 — 2026-12-04 사용자 결정 D1/D2): 신규 상장의 NULL
기울기는 0.0 으로 접지 않고 분류 불가(None)로 둔다 — 종목 40주 로더와 같은 규칙이며
섹터 Stage 2 % 분모에서도 SMA10/SMA40 결측과 똑같이 제외된다.
"""
from __future__ import annotations

import sqlite3

import pytest

from my_chart.analysis.sector_metrics import _build_member, _load_weekly_snapshot
from my_chart.analysis.stage_classifier import classify_stage, classify_stage_or_none

SNAPSHOT_DATE = "2026-11-27"


def _build_db(db_path: str) -> None:
    """t54 픽스처 — 비율 3종 + NULL 1종 종목의 주봉 스냅숏 한 날짜."""
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE stock_prices (
            Name TEXT, Date TEXT, Close REAL, Volume REAL, SMA10 REAL,
            SMA40 REAL, SMA40_Trend_4M REAL, CHG_1W REAL, CHG_1M REAL,
            CHG_3M REAL, VolumeSMA10 REAL, MAX52 REAL
        );
        CREATE TABLE relative_strength (
            Name TEXT, Date TEXT, RS_12M_Rating REAL
        );
        """
    )
    # (Name, Close, SMA10, SMA40, SMA40_Trend_4M 저장 비율, RS_12M_Rating)
    stocks = [
        # 상승: 진짜 판정 Stage 2 Strong(비율 0.02 > 0.5%)
        ("상승종목", 110.0, 108.0, 100.0, 0.02, 80.0),
        # 평탄: 진짜 판정 Stage 1(비율 −0.003 → |slope| < 0.5%).
        # 결함이 있으면 부호만 남아 (100 − (−0.003)) / (−0.003) ≈ −33,343 → Stage 4.
        # Stage 3 회피를 위해 SMA10 > SMA40(골든크로스 유지), 근접 3%로 Stage 1 창 진입.
        ("평탄종목", 97.0, 101.0, 100.0, -0.003, 50.0),
        # 하락: 진짜 판정 Stage 4(비율 −0.03 < −1%) — 부호 판정과 같아 결함에도 올바름
        ("하락종목", 90.0, 95.0, 100.0, -0.03, 30.0),
        # 신규상장: SMA40_Trend_4M NULL → 0.0 접기(종목 40주 로더와 동일, 유지)
        ("신규상장", 100.0, 101.0, 100.0, None, 50.0),
    ]
    for name, close, sma10, sma40, trend, rs in stocks:
        conn.execute(
            "INSERT INTO stock_prices VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (name, SNAPSHOT_DATE, close, 1_000_000.0, sma10, sma40, trend,
             0.01, 0.04, 0.10, 900_000.0, close * 1.10),
        )
        conn.execute(
            "INSERT INTO relative_strength VALUES (?,?,?)", (name, SNAPSHOT_DATE, rs))
    conn.commit()
    conn.close()


@pytest.fixture()
def snapshot(tmp_path) -> dict[str, dict]:
    db_path = str(tmp_path / "weekly_t54.db")
    _build_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        return _load_weekly_snapshot(conn, SNAPSHOT_DATE)
    finally:
        conn.close()


# 픽스처 원본 저장 비율(이름 → 비율). 스냅숏 dict 에는 SMA40_Trend_4M 열이 없으므로
# 종목 Stage 기준 판정(진실)에 쓴다. 신규상장은 t58 로 NULL 유지다(0 접기 폐기).
_RATIO_BY_NAME = {
    "상승종목": 0.02,
    "평탄종목": -0.003,
    "하락종목": -0.03,
    "신규상장": None,  # t58 — NULL 유지 → classify_stage_or_none (None, None)
}


def _stock_truth_stage(name: str, row: dict) -> tuple[int | None, str | None]:
    """종목 Stage 기준 판정 — 저장 비율을 기울기에 그대로 넣어 classify_stage_or_none.

    40주 로더와 같은 규칙(t58): NULL 비율은 분류 불가 (None, None) 다.
    스냅숏 dict에는 원본 열과 Name 이 없어 (호출부 ``_build_member`` 가
    ``{**row, "Name": name}`` 으로 보완한다) 둘 다 여기서 채운다.
    """
    truth_row = {**row, "Name": name}
    truth_row["SMA40_slope"] = _RATIO_BY_NAME[name]
    return classify_stage_or_none(truth_row)


def test_snapshot_slope_is_stored_ratio(snapshot) -> None:
    """스냅숏 SMA40_slope 는 저장 비율(SMA40_Trend_4M) 그대로여야 한다(NULL 유지)."""
    for name, ratio in _RATIO_BY_NAME.items():
        if ratio is None:
            assert snapshot[name]["SMA40_slope"] is None, (
                f"{name}: 기울기 NULL 이 유지되지 않았다 — "
                f"got {snapshot[name]['SMA40_slope']!r} (t58)")
        else:
            assert snapshot[name]["SMA40_slope"] == pytest.approx(ratio), (
                f"{name}: SMA40_slope 가 저장 비율({ratio})이 아니다 — "
                f"got {snapshot[name]['SMA40_slope']}"
            )


def test_sector_stage_judgment_matches_stock_stage(snapshot) -> None:
    """섹터 경로의 Stage 판정이 종목 판정(classify_stage_or_none)과 같아야 한다."""
    for name in _RATIO_BY_NAME:
        row = snapshot[name]
        truth_stage, truth_detail = _stock_truth_stage(name, row)
        sector_stage, sector_detail = classify_stage_or_none({**row, "Name": name})
        assert (sector_stage, sector_detail) == (truth_stage, truth_detail), (
            f"{name}: 섹터 경로 판정({sector_stage}/{sector_detail}) != "
            f"종목 판정({truth_stage}/{truth_detail})"
        )
    # t58 — 신규상장은 분류 불가다.
    assert classify_stage_or_none(
        {**snapshot["신규상장"], "Name": "신규상장"}) == (None, None)


def test_member_stage2_flag_matches_stock_stage(snapshot) -> None:
    """집계 멤버의 stage2 플래그(Stage 2 % 분자·분모)도 종목 판정과 같아야 한다.

    t58 — 신규상장(기울기 NULL)은 truth도 분류 불가이므로 member.stage2는
    None(분모 제외)이어야 한다.
    """
    for name in _RATIO_BY_NAME:
        row = snapshot[name]
        truth_stage, _detail = _stock_truth_stage(name, row)
        member = _build_member(name, row, caps={}, high52_map={})
        if truth_stage is None:
            assert member.stage2 is None, (
                f"{name}: 분류 불가 종목의 stage2가 None 이 아니다 — "
                f"got {member.stage2!r} (t58: 분모 제외)")
        else:
            assert member.stage2 == (truth_stage == 2), (
                f"{name}: 집계 stage2={member.stage2} != 종목 Stage {truth_stage}"
            )


def test_flat_ratio_stock_is_not_stage4(snapshot) -> None:
    """평탄 종목(비율 −0.003)은 Stage 4 가 아니라 Stage 1 이다(부호 판정 배제)."""
    result = classify_stage(snapshot["평탄종목"])
    assert result.stage == 1, (
        f"평탄종목(비율 −0.003)이 Stage {result.stage} 로 판정됐다 — "
        "부호만으로 판정한 결함의 재현"
    )
