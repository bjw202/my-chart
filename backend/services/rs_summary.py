"""SPEC-RS-READABILITY-001: 차트 응답용 RS 요약·52주 고점 순수 계산.

이미 읽은 행에서만 계산한다 — 추가 쿼리·DB 쓰기·새 열이 없다(SPEC A3).
RS 관련 숫자(REQ-RSRD-002~004)는 null 행을 건너뛴 RS 점 목록 P에서 세고,
52주 고점(REQ-RSRD-005)은 봉의 High 최댓값이다. 반올림은 Python 내장 round()
(swing-scan scripts/scan.py와 같은 함수)를 쓴다.
"""

from __future__ import annotations

from backend.schemas.chart import RsSummary

# 창·간격 상수(Q4=A, Q5=A 확정): 일봉 1개월 = 21점(기준점 P[-22]), 52주 = 250점·봉.
# 주봉 1개월 = 4점(기준점 P[-5]), 52주 = 52점·봉. 52주 창은 앱의 HIGH_52W 규약(250봉 High,
# my_chart/db/daily.py)과 같은 일봉 값이다.
_CHANGE_GAP_POINTS = {"daily": 21, "weekly": 4}
_WINDOW_52W = {"daily": 250, "weekly": 52}


def build_rs_summary(
    rs_by_bar: list[float | None],
    high_prices: list[float],
    timeframe: str,
) -> RsSummary:
    """RS 요약 네 필드를 계산해 RsSummary를 돌려준다.

    rs_by_bar는 봉 인덱스 RS 원본(RS가 null인 봉은 None)이다. 함수 안에서 None을
    건너뛴 값 목록이 RS 점 목록 P가 되며, 요구사항의 "n점 앞"은 이 P 안의 칸 수다.
    점·봉 수가 최소 개수에 못 미치면 해당 필드는 0이나 false가 아니라 null이다
    (REQ-RSRD-006). rs_summary 객체 자체는 항상 돌려준다.
    """
    gap = _CHANGE_GAP_POINTS[timeframe]
    window = _WINDOW_52W[timeframe]
    points = [v for v in rs_by_bar if v is not None]

    change = None
    if len(points) >= gap + 1:
        base = points[-(gap + 1)]
        if base > 0:  # 기준점이 0 이하면 0으로 나누지 않고 null(REQ-RSRD-002)
            change = round((points[-1] / base - 1) * 100, 1)

    new_high = None
    vs_max = None
    if len(points) >= window:
        window_max = max(points[-window:])
        # 신고가는 허용 오차 없는 정확 비교(>=, 같은 값 포함)다 — scan.py의
        # 0.999·260행 규약과 다르며 앱의 HIGH_52W 250 규약에 맞춘다(spec §1.3 F8).
        new_high = points[-1] >= window_max
        if window_max > 0:  # 창 최댓값이 0 이하면 0으로 나누지 않고 null(REQ-RSRD-004)
            vs_max = round(points[-1] / window_max, 3)

    high_52w = None
    if len(high_prices) >= window:
        high_52w = max(high_prices[-window:])

    return RsSummary(
        rs_line_change_1m_pct=change,
        rs_new_high_52w=new_high,
        rs_vs_52w_max=vs_max,
        high_52w_price=high_52w,
    )
