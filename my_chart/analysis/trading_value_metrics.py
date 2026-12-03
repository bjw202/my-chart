# coding: utf-8
"""거래대금 지표 계산 엔진 (SPEC-VALUE-LEADERS-001 M4).

종목 단위 지표(5일·60일 평균 거래대금, 5일 등락률, 상승/하락일 거래대금 비)와
그룹 단위 지표(비중·순위·대장·쏠림·동반 상승·배수·액션·비중 주간 변화)를 계산한다.
요구사항은 spec.md §1.4·§1.5·§3, 설계는 design.md §1·§2·§5, 기준값은 plan.md §G
D-1·D-6·D-11 확정값(θr5 = +5%, θb = 50%, θx = 1.3, θc = 80%, L = 50.0억, Nud = 50)이다.

두 층으로 나뉜다(design.md §1).
- DB 층 :func:`load_daily_window` — 일봉 창 W(t, max(60, Nud))을 한 번의 날짜 범위
  조회로 읽는다. 원천은 일봉 ``stock_prices.VolumeWon`` (억원) 단 하나다.
- 순수 계산 층 :func:`compute_stock_metrics` / :func:`compute_group_metrics` —
  DB를 모른다. 단위 테스트는 이 층을 직접 부른다(acceptance.md §1.1 픽스처 F1).

결측 표현은 ``{value, reason}`` 3상태다. 이유 코드 7개는 이 모듈의 별도 상수이며
``my_chart.analysis.aggregate_types.VALID_REASONS``(허용 목록 밖)는 고치지 않는다
(design.md §5 run 단계 보정).
"""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 결측 이유 코드 (design.md §5)
# ---------------------------------------------------------------------------

REASON_INSUFFICIENT_HISTORY = "insufficient_history"
REASON_ZERO_DENOMINATOR = "zero_denominator"
REASON_NO_VALID_MEMBERS = "no_valid_members"
REASON_NO_DOWN_DAYS = "no_down_days"
REASON_NO_TRADES = "no_trades"
REASON_BELOW_LIQUIDITY_FLOOR = "below_liquidity_floor"
REASON_NOT_IN_GROUP_UNIVERSE = "not_in_group_universe"

#: 경계 비교("이상")용 부동소수 허용 오차 — 100→105의 r5는 5.000000000000004다.
_EPS = 1e-9


@dataclass(frozen=True)
class TvThresholds:
    """판정 기준값 (plan.md §G D-1 확정값). 모든 비교는 "이상"이다."""

    r5_pct: float = 5.0
    breadth_pct: float = 50.0
    multiple_x: float = 1.3
    concentration_pct: float = 80.0
    leader_floor: float = 50.0


DEFAULT_THRESHOLDS = TvThresholds()
DEFAULT_WINDOWS = {"avg5": 5, "avg60": 60, "ud_ratio": 50}


@dataclass(frozen=True)
class TvMetric:
    """float 값 결측 3상태 — ``{value, reason}``."""

    value: float | None = None
    reason: str | None = None


@dataclass(frozen=True)
class StrTvMetric:
    """문자열 값 결측 3상태(대장 이름용) — ``tv_leader_name``은 값이 문자열이라
    float 값 모델에 담지 못한다(design.md §3 run 단계 보정)."""

    value: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class TvDailyWindow:
    """일봉 창 — W(t,60) 달력과 종목별 일봉 행.

    ``prices[name][date] = (종가, 등락률, 거래대금 억원)``. 창별 슬라이스는
    달력에서 뽑는다: W(t,5) = 마지막 5일, W(t5,5) = 마지막 6~10번째 5일,
    W(t,60) = 마지막 60일, W(t,Nud) = 마지막 Nud일.
    """

    calendar: tuple[str, ...]
    prices: dict[str, dict[str, tuple[float | None, float | None, float | None]]]

    @property
    def t(self) -> str | None:
        return self.calendar[-1] if self.calendar else None

    @property
    def t5(self) -> str | None:
        return self.calendar[-6] if len(self.calendar) >= 6 else None

    def dates_back(self, n: int) -> tuple[str, ...] | None:
        """끝에서 ``n``거래일 창. 달력이 ``n``개 미만이면 None(창 불성립)."""
        if len(self.calendar) < n:
            return None
        return tuple(self.calendar[-n:])


@dataclass
class StockTvMetrics:
    """종목 단위 지표 (REQ-VLD-001~004)."""

    avg5: TvMetric
    avg60: TvMetric
    r5: TvMetric
    ud_ratio: TvMetric
    #: W(t,5) 다섯 날 전부 거래정지(VolumeWon = 0) — 동반 상승 분모에서 뺀다.
    halted_5d: bool


@dataclass
class GroupTvMetrics:
    """그룹 단위 지표 (REQ-VLD-005~011). 값 단위: 비중·쏠림·동반 상승은 %(0~100),
    비중 변화는 %p, 배수는 배."""

    members: list[str] = field(default_factory=list)
    shares: dict[str, TvMetric] = field(default_factory=dict)
    ranks: dict[str, int | None] = field(default_factory=dict)
    leader: StrTvMetric = field(default_factory=StrTvMetric)
    #: 종목별 대장 표지 — 1위이면서 avg5 ≥ L인 종목만 참.
    is_leader: dict[str, bool] = field(default_factory=dict)
    #: 쏠림 = 1위 비중(%) — 대장 종목의 비중과 같다.
    top1_share: TvMetric = field(default_factory=TvMetric)
    concentrated: bool = False
    single_member: bool = False
    breadth: TvMetric = field(default_factory=TvMetric)
    multiple: TvMetric = field(default_factory=TvMetric)
    #: 그룹 액션 — 동반 상승 ≥ θb 그리고 배수 ≥ θx. 판정 불가면 None.
    action: bool | None = None
    #: 섹터 비중 주간 변화(%p) — W(t,5) 대비 W(t5,5).
    share_change: TvMetric = field(default_factory=TvMetric)


# ---------------------------------------------------------------------------
# DB 층 — 일봉 창 한 번 조회 (design.md §1)
# ---------------------------------------------------------------------------

# @MX:ANCHOR: [AUTO] 일봉 창 조회의 단일 입구 — 섹터 표·종목 표·스크린 세 서비스가 같은
#             창(같은 달력·같은 행 집합)을 받아 지표가 어긋나지 않게 한다.
# @MX:REASON: fan_in ≥ 3(sector_ranking_service·stage_service·screen_service·테스트).
#             여기서 원천을 늘리면(주봉 근사 등) AC-VLD-003 원천 단일성 계약이 깨진다 —
#             새 소비자는 이 함수만 쓰고, 날짜 소비 관용구는 파일 안 이 한 지점에만 둔다
#             (AC-SGR-005.2 허용 목록 등재 지점).
# @MX:SPEC: SPEC-VALUE-LEADERS-001 (acceptance.md AC-VLD-003·013)
def load_daily_window(
    daily_db_path: str,
    upper_bound_date: str | None = None,
    *,
    avg60_days: int = 60,
    ud_ratio_days: int = 50,
) -> TvDailyWindow:
    """일봉 창을 한 번 읽는다.

    이 함수가 여는 DB는 인자로 받은 일봉 DB 파일 하나뿐이다 — 주봉 ``stock_prices``는
    읽지 않는다(단위 테스트 ``test_load_daily_window_reads_calendar_and_rows``가
    임시 일봉 DB로 이를 본다). 달력은 ``Date <= upper_bound_date`` 최근
    ``max(60, Nud)``거래일, 행은 그 구간 전체를 날짜 범위 조회 한 번으로 가져온다.
    ``upper_bound_date``가 None이면 DB의 최신일까지다.
    """
    limit = max(avg60_days, ud_ratio_days)
    conn = sqlite3.connect(daily_db_path, check_same_thread=False)
    try:
        # 달력 조회 — 이 파일에서 날짜 소비 관용구는 이 한 지점뿐이다
        # (AC-SGR-005.2 잔류 집합 동등 검사가 다중집합으로 검사한다).
        rows = conn.execute(
            "SELECT DISTINCT Date FROM stock_prices "
            "WHERE (? IS NULL OR Date <= ?) "
            "ORDER BY Date DESC LIMIT ?",
            (upper_bound_date, upper_bound_date, limit)).fetchall()
        calendar = tuple(str(r[0]) for r in reversed(rows))
        prices: dict[str, dict[str, tuple]] = {}
        if calendar:
            data_rows = conn.execute(
                "SELECT Name, Date, Close, Change, VolumeWon FROM stock_prices "
                "WHERE Date BETWEEN ? AND ?",
                (calendar[0], calendar[-1])).fetchall()
            for name, d, close, change, volume_won in data_rows:
                prices.setdefault(str(name), {})[str(d)] = (
                    close, change, volume_won)
    finally:
        conn.close()
    return TvDailyWindow(calendar=calendar, prices=prices)


# ---------------------------------------------------------------------------
# 순수 계산 층 — 종목 단위
# ---------------------------------------------------------------------------

def _mean_volume_metric(
    series: dict, dates: tuple[str, ...] | None, expected_len: int,
) -> TvMetric:
    """창 평균 거래대금. 행 결측·NULL·음수는 결측이고, 거래정지 0은 값이다(D-3)."""
    if dates is None or len(dates) != expected_len:
        return TvMetric(reason=REASON_INSUFFICIENT_HISTORY)
    total = 0.0
    for d in dates:
        row = series.get(d)
        if row is None:
            return TvMetric(reason=REASON_INSUFFICIENT_HISTORY)
        v = row[2]
        if v is None or v < 0:
            return TvMetric(reason=REASON_INSUFFICIENT_HISTORY)
        total += float(v)
    return TvMetric(value=total / expected_len)


def compute_stock_metrics(
    window: TvDailyWindow,
    *,
    avg5_days: int = 5,
    avg60_days: int = 60,
    ud_ratio_days: int = 50,
) -> dict[str, StockTvMetrics]:
    """종목 단위 지표. 기준일 ``t``에 일봉 행이 없는 종목은 결과에 넣지 않는다
    (상장폐지, AC-VLD-002b)."""
    t = window.t
    if t is None:
        return {}
    dates5 = window.dates_back(avg5_days)
    dates60 = window.dates_back(avg60_days)
    dates_ud = window.dates_back(ud_ratio_days)
    t5 = window.t5

    out: dict[str, StockTvMetrics] = {}
    for name, series in window.prices.items():
        if t not in series:
            continue
        avg5 = _mean_volume_metric(series, dates5, avg5_days)
        avg60 = _mean_volume_metric(series, dates60, avg60_days)

        # r5 — t와 t5의 종가로 등락률(%).
        r5 = TvMetric(reason=REASON_INSUFFICIENT_HISTORY)
        if t5 is not None:
            row_t = series.get(t)
            row_t5 = series.get(t5)
            if row_t is not None and row_t5 is not None \
                    and row_t[0] is not None and row_t5[0] is not None \
                    and float(row_t5[0]) != 0:
                r5 = TvMetric(value=(float(row_t[0]) / float(row_t5[0]) - 1.0) * 100.0)

        # 상승/하락일 거래대금 비 — W(t, Nud) 창, 보합일은 분모·분자 모두 제외.
        ud = TvMetric(reason=REASON_INSUFFICIENT_HISTORY)
        if dates_ud is not None:
            up = 0.0
            down = 0.0
            complete = True
            for d in dates_ud:
                row = series.get(d)
                if row is None or row[1] is None or row[2] is None or row[2] < 0:
                    complete = False
                    break
                v = float(row[2])
                if row[1] > 0:
                    up += v
                elif row[1] < 0:
                    down += v
            if complete:
                if up <= 0 and down <= 0:
                    ud = TvMetric(reason=REASON_NO_TRADES)
                elif down <= 0:
                    ud = TvMetric(reason=REASON_NO_DOWN_DAYS)
                else:
                    ud = TvMetric(value=up / down)

        # W(t,5) 전부 거래정지인지 — 행 하나라도 없으면 거짓(판정 근거 없음).
        halted = bool(dates5) and all(
            series.get(d) is not None and series[d][2] is not None
            and float(series[d][2]) == 0.0
            for d in (dates5 or ()))

        out[name] = StockTvMetrics(
            avg5=avg5, avg60=avg60, r5=r5, ud_ratio=ud, halted_5d=halted)
    return out


# ---------------------------------------------------------------------------
# 순수 계산 층 — 그룹 단위
# ---------------------------------------------------------------------------

def _sum_window_volume(window: TvDailyWindow, name: str, dates: tuple[str, ...]) -> float:
    """그룹 합계용 창 거래대금 합. 행 결측·NULL·음수는 0을 기여한다(D-3·E2)."""
    series = window.prices.get(name, {})
    total = 0.0
    for d in dates:
        row = series.get(d)
        if row is None or row[2] is None:
            continue
        v = float(row[2])
        if v > 0:
            total += v
    return total


def compute_group_metrics(
    window: TvDailyWindow,
    stock_metrics: dict[str, StockTvMetrics],
    sector_of: dict[str, str],
    members: list[str],
    thresholds: TvThresholds = DEFAULT_THRESHOLDS,
) -> dict[str, GroupTvMetrics]:
    """그룹 단위 지표.

    Args:
        stock_metrics: :func:`compute_stock_metrics` 결과.
        sector_of: 종목 → 섹터 이름.
        members: 그룹 유니버스 U(m)의 종목 목록. 그중 기준일 행이 있어
            종목 지표가 계산된 종목만 계산에 들어간다(AC-VLD-002b).
        thresholds: 판정 기준값(기본 plan.md §G 확정값).

    Returns:
        ``{섹터: GroupTvMetrics}`` — 섹터 표와 종목 표가 같은 결과를 쓴다.
    """
    valid = [m for m in members if m in stock_metrics]
    by_sector: dict[str, list[str]] = {}
    for m in valid:
        by_sector.setdefault(sector_of[m], []).append(m)

    dates5 = window.dates_back(5) or ()
    # W(t5,5) = t5로 끝나는 5일 = 달력의 마지막 6~10번째.
    dates_prev5 = tuple(window.calendar[-10:-5]) if len(window.calendar) >= 10 else ()
    total_cur = sum(_sum_window_volume(window, m, dates5) for m in valid)
    total_prev = sum(_sum_window_volume(window, m, dates_prev5) for m in valid)

    out: dict[str, GroupTvMetrics] = {}
    for sector, sec_members in by_sector.items():
        g = GroupTvMetrics(members=list(sec_members))
        sm = stock_metrics
        entries = [m for m in sec_members if sm[m].avg5.value is not None]

        # --- 비중·순위·대장·쏠림 (REQ-VLD-005·006) ----------------------------
        denom = sum(float(sm[m].avg5.value) for m in entries)
        top1: str | None = None
        top1_qualifies = False
        if denom <= 0:
            reason = REASON_ZERO_DENOMINATOR
            g.shares = {m: TvMetric(reason=reason) for m in sec_members}
            g.ranks = {m: None for m in sec_members}
            g.leader = StrTvMetric(reason=reason)
            g.top1_share = TvMetric(reason=reason)
            # 분모 0 규칙이 단일 종목·쏠림 표지보다 우선한다(AC-VLD-005c).
            g.concentrated = False
            g.single_member = False
        else:
            ordered = sorted(
                entries, key=lambda m: (-float(sm[m].avg5.value), m))
            g.ranks = {m: None for m in sec_members}
            for i, m in enumerate(ordered, start=1):
                g.ranks[m] = i
            g.shares = {
                m: (TvMetric(value=float(sm[m].avg5.value) / denom * 100.0)
                    if sm[m].avg5.value is not None
                    else TvMetric(reason=REASON_INSUFFICIENT_HISTORY))
                for m in sec_members
            }
            top1 = ordered[0]
            top1_share_value = float(sm[top1].avg5.value) / denom * 100.0
            g.top1_share = TvMetric(value=top1_share_value)
            g.single_member = len(entries) == 1
            top1_qualifies = float(sm[top1].avg5.value) >= (
                thresholds.leader_floor - _EPS)
            if top1_qualifies:
                g.leader = StrTvMetric(value=top1)
            else:
                g.leader = StrTvMetric(reason=REASON_BELOW_LIQUIDITY_FLOOR)
            g.concentrated = (
                (not g.single_member)
                and top1_share_value >= thresholds.concentration_pct - _EPS)
        g.is_leader = {
            m: bool(top1_qualifies and m == top1) for m in sec_members}

        # --- 동반 상승 (REQ-VLD-007) ------------------------------------------
        b_valid = [m for m in sec_members
                   if sm[m].r5.value is not None and not sm[m].halted_5d]
        if not b_valid:
            g.breadth = TvMetric(reason=REASON_NO_VALID_MEMBERS)
        else:
            rising = sum(
                1 for m in b_valid
                if sm[m].r5.value >= thresholds.r5_pct - _EPS)
            g.breadth = TvMetric(value=rising / len(b_valid) * 100.0)

        # --- 배수 (REQ-VLD-008) — 같은 구성원 집합 규칙(AC-VLD-007a) -----------
        mult_members = [m for m in sec_members
                        if sm[m].avg5.value is not None
                        and sm[m].avg60.value is not None]
        if not mult_members:
            g.multiple = TvMetric(reason=REASON_INSUFFICIENT_HISTORY)
        else:
            den = sum(float(sm[m].avg60.value) for m in mult_members)
            if den == 0:
                g.multiple = TvMetric(reason=REASON_ZERO_DENOMINATOR)
            else:
                num = sum(float(sm[m].avg5.value) for m in mult_members)
                g.multiple = TvMetric(value=num / den)

        # --- 액션 (REQ-VLD-009) ------------------------------------------------
        if g.breadth.value is None or g.multiple.value is None:
            g.action = None
        else:
            g.action = bool(
                g.breadth.value >= thresholds.breadth_pct - _EPS
                and g.multiple.value >= thresholds.multiple_x - _EPS)

        # --- 비중 주간 변화 (REQ-VLD-010, D-11) — 분모는 U(m) 전체 --------------
        if total_cur <= 0 or total_prev <= 0:
            g.share_change = TvMetric(reason=REASON_ZERO_DENOMINATOR)
        else:
            sec_cur = sum(_sum_window_volume(window, m, dates5)
                          for m in sec_members)
            sec_prev = sum(_sum_window_volume(window, m, dates_prev5)
                           for m in sec_members)
            change = (sec_cur / total_cur - sec_prev / total_prev) * 100.0
            g.share_change = TvMetric(value=change)

        out[sector] = g
    return out


# ---------------------------------------------------------------------------
# 서비스 배선용 스냅숏 — U(m) 산출부터 flat 종목 지도까지 한 번에
# ---------------------------------------------------------------------------

@dataclass
class TvSnapshot:
    """한 요청의 거래대금 지표 묶음 — 섹터 표·종목 표가 같은 결과를 쓴다."""

    window: TvDailyWindow
    stock_metrics: dict[str, StockTvMetrics]
    group_metrics: dict[str, GroupTvMetrics]
    #: 종목 → (비중, 순위, 대장 표지) flat 지도 — U(m) 구성원만 있다.
    per_stock: dict[str, tuple[TvMetric, int | None, bool]] = field(default_factory=dict)


# @MX:NOTE: [AUTO] 요청당 1회 스냅숏 — 섹터 표(sectors[]·data[] 두 표면)와 종목 표가
#   이 한 번의 결과를 나눠 쓴다(AC-VLD-004d 대장 일치의 근거). 서비스가 응답마다
#   따로 계산하면 두 표면·두 엔드포인트의 값이 어긋난다. 예외 처리는 호출자 소관
#   (기존 필드 보호 + WARNING).
# @MX:SPEC: SPEC-VALUE-LEADERS-001 (design.md §2)
def compute_tv_snapshot(
    weekly_db_path: str,
    daily_db_path: str,
    upper_bound_date: str | None,
    market: str = "all",
    thresholds: TvThresholds = DEFAULT_THRESHOLDS,
    group_level: str = "major",
) -> TvSnapshot:
    """U(m) 구성원(``sector_metrics.compute_group_universe``)과 일봉 창을 읽어
    종목·그룹 지표를 함께 계산한다(design.md §2 방안 1).

    서비스 계층은 이 함수 한 번을 부르고 결과를 두 응답 표면에 나른다. 예외는
    호출자가 잡아 기존 필드를 지킨다(계정 창조 비용 없음 — 결측 기본값).

    ``group_level`` — U(m) 그룹 키 단위("major"|"minor", 기본 "major" —
    SPEC-SECTOR-MINOR-GROUPS-001 REQ-SMG-006). minor 면 종목별 tv_share·rank·대장
    표지가 중분류 스냅숏 기준이 된다.
    """
    from my_chart.analysis.sector_metrics import compute_group_universe

    members_by_sector = compute_group_universe(
        weekly_db_path, upper_bound_date, daily_db_path=daily_db_path,
        market=market, group_level=group_level)
    window = load_daily_window(daily_db_path, upper_bound_date)
    stock_metrics = compute_stock_metrics(window)
    sector_of: dict[str, str] = {}
    members: list[str] = []
    for sector, names in members_by_sector.items():
        for n in names:
            sector_of[n] = sector
            members.append(n)
    group_metrics = compute_group_metrics(
        window, stock_metrics, sector_of, members, thresholds)
    per_stock: dict[str, tuple[TvMetric, int | None, bool]] = {}
    for g in group_metrics.values():
        for m in g.members:
            per_stock[m] = (
                g.shares.get(m, TvMetric(reason=REASON_NOT_IN_GROUP_UNIVERSE)),
                g.ranks.get(m), g.is_leader.get(m, False))
    return TvSnapshot(
        window=window, stock_metrics=stock_metrics,
        group_metrics=group_metrics, per_stock=per_stock)


def tv_metric_model(m: TvMetric):
    """``TvMetric`` → 응답 모델(lazy import — 순환 임포트 회피). 원시 값(무반올림)을
    유지한다 — AC-VLD-012a 의 비중 합 100%(1e-9)이 반올림으로 깨지지 않게 한다."""
    from backend.schemas.envelope import tv_metric_model as _model

    return _model(m)


def tv_response_meta(snapshot: TvSnapshot) -> tuple[dict[str, float], dict[str, object]]:
    """응답 메타 ``tv_thresholds``·``tv_windows``(REQ-VLD-016 (2)) — 실제 t·t5 포함."""
    thresholds = DEFAULT_THRESHOLDS
    tv_thresholds = {
        "r5_pct": thresholds.r5_pct,
        "breadth_pct": thresholds.breadth_pct,
        "multiple_x": thresholds.multiple_x,
        "concentration_pct": thresholds.concentration_pct,
        "leader_floor": thresholds.leader_floor,
    }
    tv_windows = {
        "avg5_days": 5, "avg60_days": 60, "ud_ratio_days": 50,
        "t": snapshot.window.t, "t5": snapshot.window.t5,
    }
    return tv_thresholds, tv_windows
