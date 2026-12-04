# coding: utf-8
"""t54 — ``sector_advanced._get_price_on_date`` 의 40주선 기울기 입력 결함 재현 시험.

저장 열 ``SMA40_Trend_4M`` 은 이미 "40주선의 16주 변화율" 비율이다. 종목 버블·
트리맵(``compute_stock_bubble`` 772-783행 · ``compute_treemap_data`` 870-881행)은
``_get_price_on_date`` 스냅숏의 ``SMA40_slope`` 를 종목 Stage 분류 입력으로 쓰는데,
이 함수는 같은 dict 에 ``"SMA40_Trend_4M": sma40_prev`` 도 넣으며(2026-12-03 확인 —
이 키를 읽는 소비자는 없다) ``SMA40_slope`` 에는 ``_compute_slope(sma40, 비율)`` 을
계산해 넣었다. 결과는 비율의 부호만 남은 거대한 값이라 기울기 기준이 사실상 부호
판정이 됐다.

이 시험은 비율 0.02(상승)·−0.003(평탄)·−0.03(하락) 픽스처로, ``_get_price_on_date``
경로의 Stage 판정이 종목 판정(classify_stage_or_none — 저장 비율을 기울기로 쓰는)
과 같은지 검증한다. SMA40_Trend_4M NULL 유지(t58 — 2026-12-04 사용자 결정 D1/D2):
신규 상장의 NULL 기울기는 0.0 으로 접지 않고 분류 불가(None)로 둔다 — 버블·트리맵은
classify_stage_or_none 위임으로 stage=None 이 된다.
"""
from __future__ import annotations

import sqlite3

import pytest

from my_chart.analysis.sector_advanced import _get_price_on_date
from my_chart.analysis.stage_classifier import classify_stage_or_none

SNAPSHOT_DATE = "2026-11-27"


def _build_db(db_path: str) -> None:
    """t54 픽스처 — 비율 3종 + NULL 1종 종목의 주봉 스냅숏 한 날짜."""
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE stock_prices (
            Name TEXT, Date TEXT, Close REAL, Volume REAL, SMA10 REAL,
            SMA40 REAL, SMA40_Trend_4M REAL, CHG_1W REAL, CHG_1M REAL,
            CHG_3M REAL, MAX52 REAL, VolumeSMA10 REAL
        );
        """
    )
    # (Name, Close, SMA10, SMA40, SMA40_Trend_4M 저장 비율, RS_12M_Rating)
    stocks = [
        # 상승: 진짜 판정 Stage 2 Strong(비율 0.02 > 0.5%)
        ("상승종목", 110.0, 108.0, 100.0, 0.02, 80.0),
        # 평탄: 진짜 판정 Stage 1(비율 −0.003). 결함이 있으면 부호만 남아 Stage 4.
        ("평탄종목", 97.0, 101.0, 100.0, -0.003, 50.0),
        # 하락: 진짜 판정 Stage 4(비율 −0.03) — 부호 판정과 같아 결함에도 올바름
        ("하락종목", 90.0, 95.0, 100.0, -0.03, 30.0),
        # 신규상장: SMA40_Trend_4M NULL → 0.0 접기(기존 동작 유지)
        ("신규상장", 100.0, 101.0, 100.0, None, 50.0),
    ]
    for name, close, sma10, sma40, trend, _rs in stocks:
        conn.execute(
            "INSERT INTO stock_prices VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (name, SNAPSHOT_DATE, close, 1_000_000.0, sma10, sma40, trend,
             0.01, 0.04, 0.10, close * 1.10, 900_000.0),
        )
    conn.commit()
    conn.close()


@pytest.fixture()
def price_data(tmp_path) -> dict[str, dict]:
    db_path = str(tmp_path / "weekly_t54_adv.db")
    _build_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        return _get_price_on_date(conn, SNAPSHOT_DATE)
    finally:
        conn.close()


# 픽스처 원본 저장 비율(이름 → 비율) — 종목 Stage 기준 판정(진실)에 쓴다.
# _get_price_on_date 반환 dict 에는 원본 열이 없으므로 테스트가 소유한다.
_RATIO_BY_NAME = {
    "상승종목": 0.02,
    "평탄종목": -0.003,
    "하락종목": -0.03,
    "신규상장": None,  # t58 — NULL 유지 → classify_stage_or_none (None, None)
}

# compute_stock_bubble(772-782행)과 같은 종목 Stage 분류 입력 구성 — RS 만 픽스처 값.
_STOCK_RS = {"상승종목": 80.0, "평탄종목": 50.0, "하락종목": 30.0, "신규상장": 50.0}


def _stock_row(price_row: dict, name: str) -> dict:
    """compute_stock_bubble 이 classify_stage 에 넘기는 것과 같은 모양의 입력."""
    raw_volume_sma10 = price_row.get("VolumeSMA10")
    stage_volume_sma10 = (
        1.0 if raw_volume_sma10 is None or float(raw_volume_sma10) == 0
        else float(raw_volume_sma10))
    return {
        "Name": name,
        "Close": price_row["Close"],
        "SMA10": price_row["SMA10"],
        "SMA40": price_row["SMA40"],
        "SMA40_slope": price_row["SMA40_slope"],
        "RS_12M_Rating": _STOCK_RS.get(name, 0.0),
        "CHG_1M": price_row["CHG_1M"],
        "Volume": price_row["Volume"],
        "VolumeSMA10": stage_volume_sma10,
    }


def _truth_stage(name: str, price_row: dict) -> tuple[int | None, str | None]:
    """종목 판정 기준 — 저장 비율을 기울기에 그대로 넣어 classify_stage_or_none."""
    row = _stock_row(price_row, name)
    row["SMA40_slope"] = _RATIO_BY_NAME[name]
    return classify_stage_or_none(row)


def test_price_row_slope_is_stored_ratio(price_data) -> None:
    """스냅숏 SMA40_slope 는 저장 비율(SMA40_Trend_4M) 그대로여야 한다(NULL 유지)."""
    for name, ratio in _RATIO_BY_NAME.items():
        if ratio is None:
            assert price_data[name]["SMA40_slope"] is None, (
                f"{name}: 기울기 NULL 이 유지되지 않았다 — "
                f"got {price_data[name]['SMA40_slope']!r} (t58)")
        else:
            assert price_data[name]["SMA40_slope"] == pytest.approx(ratio), (
                f"{name}: SMA40_slope 가 저장 비율({ratio})이 아니다 — "
                f"got {price_data[name]['SMA40_slope']}"
            )


def test_stage_judgment_matches_stock_stage(price_data) -> None:
    """_get_price_on_date 경로의 Stage 판정이 종목 판정과 같아야 한다.

    compute_stock_bubble·compute_treemap_data 와 같은 입력 구성으로 분류한다.
    t58 — 두 경로 모두 classify_stage_or_none 위임이므로 신규상장(기울기 NULL)은
    (None, None) 분류 불가로 일치한다.
    """
    for name in _RATIO_BY_NAME:
        price_row = price_data[name]
        truth_stage, truth_detail = _truth_stage(name, price_row)
        sector_stage, sector_detail = classify_stage_or_none(
            _stock_row(price_row, name))
        assert (sector_stage, sector_detail) == (truth_stage, truth_detail), (
            f"{name}: 섹터 경로 판정({sector_stage}/{sector_detail}) != "
            f"종목 판정({truth_stage}/{truth_detail})"
        )
    # t58 — 신규상장은 분류 불가다.
    assert classify_stage_or_none(
        _stock_row(price_data["신규상장"], "신규상장")) == (None, None)


def test_flat_ratio_stock_is_not_stage4(price_data) -> None:
    """평탄 종목(비율 −0.003)은 Stage 4 가 아니라 Stage 1 이다(부호 판정 배제)."""
    stage, _detail = classify_stage_or_none(_stock_row(price_data["평탄종목"], "평탄종목"))
    assert stage == 1, (
        f"평탄종목(비율 −0.003)이 Stage {stage} 로 판정됐다 — "
        "부호만으로 판정한 결함의 재현"
    )
