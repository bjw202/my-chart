# SPEC-PRICE-BADGES-001 구현 계획

> 이 문서는 계획이다. **run(구현) 단계는 이 SPEC 작성 범위 밖이며 코드는 변경하지 않았다.** 구현은 plan-audit와 Implementation Kickoff Approval 이후 `/moai run SPEC-PRICE-BADGES-001`에서 수행한다. 조사 근거는 `research.md`, 요구사항은 `spec.md`, 검증은 `acceptance.md`에 있다. 이 문서는 순서·파일·위험·결정만 다룬다.
>
> 이 문서의 §A~§G는 결정 가능성이 큰 것부터(응답 형태·타입 → 화면 → 계산 → 배선 → 회귀 → 기계적 정리) 놓았다.
>
> **실행 순서(HARD)는 M0이 맨 먼저다.** 아래 §E의 M1~M6은 "결정이 바뀔 가능성이 큰 순"으로 나열한 것이고 실행 순서가 아니다. M0(변경 전 기준선 캡처)은 어떤 애플리케이션 코드 수정보다 먼저 끝낸다. M5는 M0에서 만든 캡처 스크립트로 비교 테스트를 붙이는 단계다.

## §A. 맥락

### A.1 조사 요약

- 분류기 구성요소는 이미 분류 코드 안에 있지만(`stage_classifier.py:32-45`) 응답에는 종가·SMA10·SMA40만 `close`·`sma50`·`sma200`으로 나가고 **기울기와 거리는 나가지 않는다**(`schemas/stage.py:38-70`).
- 주봉 DB에는 `SMA30`이 있고 `SMA30` 기울기 열은 없다. 4칸 전 막대 규칙으로 계산하면 저장된 `SMA40_Trend_1M`을 오차 0으로 재현한다(research.md §3).
- 일봉 `FromSMA50`은 일봉 DB에 있고 읽는 코드가 없다. 안랩 값이 보고서와 일치한다.
- t34(VALUE-LEADERS)가 만든 패턴을 그대로 쓴다: `MetricValueModel` `{value, reason}` 3상태, `stage_service`의 `daily_db_path` 배선, 계산 예외 흡수, 열 접기 불변 열, 행 제목 요약, 응답 메타.

### A.2 PRESERVE (수정 금지)

- `my_chart/analysis/stage_classifier.py` 전체(특히 `_load_stocks_for_classification` @MX:ANCHOR, `classify_stage`).
- `my_chart/price.py`, `my_chart/db/weekly.py`, `my_chart/db/daily.py`, `my_chart/analysis/weekly_grid.py`.
- `backend/services/screen_service.py`, 섹터 집계 모듈, 기존 응답 필드·순서.
- 운영 DB 파일(읽기 전용 접속만).

## §B. 알려진 위험 (코드로 확인한 것)

| # | 위험 | 근거 | 대응 |
|---|------|------|------|
| B1 | 주봉 픽스처 11개 파일의 테이블 정의에 `SMA30` 열이 없다 | `grep "SMA20 REAL, SMA40 REAL"` → `tests/` 8개·`backend/tests/` 3개, 합 11개(research.md §2) | 새 조회가 `SMA30` 열 없음(`sqlite3.OperationalError`)을 흡수해 결측 이유 `weekly_sma30_unavailable`로 내려가게 한다. 기존 픽스처 수정 0건이 목표(AC-PBG-014, AC-PBG-015) |
| B2 | 날짜 관용구 가드 `tests/test_consumer_dates.py`가 `MAX(Date)` 류 3종 관용구를 소비자 파일에서 금지한다(t34에서 allowlist 갱신이 필요했음) | `test_consumer_dates.py:150-173` | 새 조회는 `WHERE Date = ?`와 이미 해석된 기준일만 쓴다. 가드를 run 단계에서 먼저 돌려 확인(미검증) |
| B3 | "4칸 전" 정의가 `anchor(…,28)`(일수 기준)과 달라 미완성 최신 주에서 5칸이 된다 | research.md §3 (diff 5.47e-02) | 격자 날짜 목록의 위치 기준 4칸. AC-PBG-005가 부분 주·완성 주 두 경우를 모두 고정 |
| B4 | `sma50`·`sma200` 필드 이름이 일봉 이평선처럼 읽힌다 | `stage_service.py:320-321,365-366` | 이름은 바꾸지 않는다(PRESERVE). 새 필드는 `sma10`/`sma40`처럼 실제 창을 이름에 넣는다. 화면 툴팁에 "주봉 10주/40주" 표기 |
| B5 | `close==SMA30`이 실재(전체 68개) | research.md §4 | 위치 3상태(위·같음·아래) |
| B6 | 종목 표는 열 접기와 행 제목 요약이 이미 복잡하다 | `StockTable.tsx:245-253`, `stockTableColumns.ts` | 새 열을 만들지 않고 Stage 칸 옆 배지 + 행 상세로 표시(D4). 열을 추가한다면 `COLLAPSE_ORDER`에 넣고 불변 열 목록에는 넣지 않는다 |

## §C. 사전 점검 (run 착수 직후)

```bash
git branch --show-current && git rev-parse --short HEAD
.venv/bin/pytest backend/tests/test_stage_service.py tests/test_stage_classifier.py tests/test_consumer_dates.py -q
npm --prefix frontend run test -- StockTable ChartCell
```

기준선(현재 통과 수)을 §E.2에 적는다. 이 SPEC 작성 중에는 위 명령을 **실행하지 않았다**(미검증).

## §D. SMA30 기울기: 저장 vs 요청 시 계산 (필수 비교)

| 항목 | A. 요청 시 계산 (권장) | B. 주봉 DB에 열 저장 |
|------|------------------------|----------------------|
| 변경 파일 | `my_chart/analysis/price_badges.py`(신규), `stage_service.py`, `schemas/stage.py` | A의 파일 + `my_chart/price.py`(`SMA30_Trend` 추가), `my_chart/db/weekly.py`(`_STOCK_PRICES_COLS` 2곳, `_REQUIRED_COLS`, DDL), 수집 스크립트, 픽스처 DDL 11개 파일 |
| 운영 DB 위험 | 없음. 읽기 전용 조회만 | **높음.** `weekly.py:78`의 필수 열이 없으면 DROP 후 전체 재수집한다(research.md §6). 열 추가 시 운영 DB 전체 재수집 또는 마이그레이션 필요 |
| 되돌리기 | 코드 되돌림만으로 완료 | 아래 "B 되돌리기 절차" 4단계가 필요하다. 수집 중 실패 시 DB 손상 위험 |
| 요청당 비용 | 주봉 날짜 조회 2회(기준일, 4칸 전) 각 약 3.9ms(2,5xx행, best-of-3 실측) + 일봉 1회 약 3.0ms. 합계 약 11ms 수준(research.md §5) | 0 (같은 SELECT에 열 추가) |
| 정확성 | 4칸 규칙으로 `SMA40_Trend_1M` 오차 0 재현(n=2,513). 부분 주 처리는 AC로 고정 | 수집 시점 규칙에 고정되어 소급 불가. 과거 주에는 값이 없다 |
| 되돌림 불가 요소 | 없음 | 있음(스키마·재수집) |
| 워커 권고 | **A.** 비용이 작고 운영 DB를 건드리지 않는다. 단, 응답 시간이 목표를 넘으면 후속 카드로 B | — |

### B 되돌리기 절차 (D2에서 저장안이 선택된 경우에만)

저장안(B)을 고르면 아래 4단계를 run 계획에 넣는다. 권장은 A이므로 이 절차는 선택되지 않으면 쓰이지 않는다.

1. **재수집 전 백업**: 주 체크아웃의 `Output/stock_data_weekly.db`를 파일 단위로 복사해 둔다(예: `cp Output/stock_data_weekly.db Output/stock_data_weekly.db.pre-pbg`). 백업 파일 경로와 `sqlite3 <백업> "SELECT COUNT(*) FROM stock_prices"` 출력을 §E.2에 적는다. 운영 DB를 건드리는 이 단계는 사용자 승인 뒤에만 한다(이 SPEC 작성 범위 밖).
2. **실패·철회 시 복원**: 수집이 중간에 실패하거나 결과를 되돌릴 때는 백업 파일로 `Output/stock_data_weekly.db`를 교체한다. 교체 후 행 수가 백업 시점과 같은지 확인한다.
3. **코드만 되돌릴 때**: `_REQUIRED_COLS`에서 새 열을 빼고 되돌리면, DB에 남은 추가 열은 필수 열 부분집합(`issubset`) 검사를 통과하므로 `DROP TABLE`이 다시 일어나지 않을 것으로 읽힌다(`weekly.py:78`, `:87-90`를 읽고 한 추론이며 실행으로 확인하지 않았다 — run 단계가 합성 DB로 확인한다).
4. **기존 테스트 영향**: 필수 열이 바뀌면 `SMA30`·새 열이 없는 픽스처 11개로 `_ensure_stock_prices_table`을 거치는 테스트가 테이블을 DROP하게 된다. 따라서 B에서는 픽스처 DDL 11개 파일 수정이 불가피하고, 이는 AC-PBG-015의 "기존 테스트 파일 수정 0"과 충돌한다 — 그래서 A를 권장한다.

## §E. 마일스톤 (M0 먼저, 이후 결정 가능성이 큰 순)

### M0. 변경 전 기준선 캡처 (실행 순서상 맨 첫 단계, HARD)

- 신규 커밋 하나로 `scripts/spec_checks/capture_price_badges_baseline.py`만 추가한다(t34 `capture_value_leaders_baseline.py`와 같은 정의 재사용). 애플리케이션 파일은 이 시점에 기준 커밋 `2e4e550`과 같아야 한다.
- 바로 이어서 캡처를 실행한다: `.venv/bin/python scripts/spec_checks/capture_price_badges_baseline.py --out .moai/state/verify/<session>/price-badges-baseline`. 별도 체크아웃은 만들지 않는다(스크립트 추가 커밋은 애플리케이션 코드를 건드리지 않으므로).
- 캡처 직전에 `git rev-parse HEAD`와 `git diff --quiet 2e4e550 -- backend/services/stage_service.py backend/schemas/stage.py my_chart/analysis/stage_classifier.py && echo UNMODIFIED`의 출력을 §E.2에 기록한다. `UNMODIFIED`가 없으면 캡처하지 않는다.
- 사용 픽스처: `tests/fixtures/frozen/aggregation-2026-08-11/`(`registry.xlsx`, `daily.db`, `weekly.db`). 이 `weekly.db`에는 `SMA30` 열이 없다(research.md §2) — "SMA30 열 없음" 경로가 곧 회귀 고정 대상이다. 요청 3건: `/api/stage/overview` 시장 `all`·`kospi`·`kosdaq`.

### M1. 응답 형태와 타입 계약 (데이터 모델·타입 인터페이스)

- 수정: `backend/schemas/stage.py` — `StageStock`에 선택(optional) 필드 묶음 추가: 판정 근거, 30주 성분, 과열 성분·단계. 응답 메타에 과열 임계값(`pbg_thresholds`) 추가. 모든 필드 기본값 있음.
- 수정: `frontend/src/types/stage.ts` — 같은 모양의 선택 필드. `frontend/src/types/stock.ts` `StockItem`에 차트 셀용 선택 필드.
- 테스트(신규): `backend/tests/test_price_badges_api.py`의 스키마 기본값·키 호환 단위.
- 이 단계에서 D1·D3·D4·D8이 응답 모양에 반영된다. 결정 변경 가능성이 가장 높은 단계라 맨 앞에 둔다.

### M2. 화면 (사용자 흐름)

- 수정: `frontend/src/components/StockExplorer/StockTable.tsx` — Stage 칸 옆 과열 배지, 행 상세(툴팁 우선), 결측 "—"+이유.
- 수정(조건부): `frontend/src/components/StockExplorer/stockTableColumns.ts` — 새 열을 두기로 하면 `COLLAPSE_ORDER`에만 추가.
- 수정: `frontend/src/components/ChartGrid/ChartGrid.tsx`(`stageMap` 확장 → 같은 응답 한 번), `frontend/src/components/ChartGrid/ChartCell.tsx`(머리글 배지).
- 수정: `frontend/src/styles/global.css` — 배지 색(기존 `rs-heat-badge` 주황·Stage 색과 구분되는 채널).
- 신규: `frontend/src/utils/priceBadges.ts` — 라벨·툴팁 문구 한 곳.
- 테스트(신규): `frontend/src/components/StockExplorer/__tests__/StockTablePriceBadges.test.tsx`, `frontend/src/components/ChartGrid/__tests__/ChartCellPriceBadge.test.tsx`.

### M3. 계산 엔진 (순수 계산 + 조회 층)

- 신규: `my_chart/analysis/price_badges.py` — 순수 계산(위치 3상태, 기울기 3상태, 이격, 단계 집계), 임계값 상수 한 곳, 조회 층(주봉 SMA30 기준일·4칸 전, 일봉 `FromSMA50`). 조회는 날짜 단위 일괄, `file:…?mode=ro` 불필요(기존 서비스와 같은 접속 방식).
- 테스트(신규): `tests/test_price_badges.py` — 손 계산 픽스처, 경계값, 결측 이유 코드.

### M4. 서비스 배선

- 수정: `backend/services/stage_service.py` — `_apply_tv_fields` 패턴으로 `_apply_price_badge_fields` 추가, 계산 예외는 흡수하고 로그. 기존 필드 계산 경로는 건드리지 않는다.
- 응답 형태는 M1에서 확정.

### M5. 회귀 고정 (기준선·골든)

- 캡처 스크립트와 기준선은 **M0에서 이미 만들어졌다**(변경 전 응답, t34 `capture_value_leaders_baseline.py` 패턴). 이 단계는 비교 테스트만 붙인다. 캡처 스크립트는 비교 테스트와 분리되어 pytest가 기준선을 다시 쓰지 않는다. 기준선을 변경 후 트리에서 만들면 자기 자신과 비교하게 되므로 금지다.
- 추가(범위 점검 허용 목록): `scripts/spec_checks/check_price_badges_live.py` — AC-PBG-005·016의 실데이터 읽기 전용 점검 스크립트(두 DB를 `file:…?mode=ro`로만 연다). M3 계산 엔진이 끝난 뒤 만든다.
- 비교 테스트는 `PBG_BASELINE_DIR` 미설정 시 이유와 함께 건너뛰고, DoD에서 명시 실행으로 건너뜀 0·통과 ≥1을 확인한다(AC-PBG-002).

### M6. 기계적 정리

- `CHANGELOG.md` `[Unreleased]` 항목(sync 단계 manager-docs 소관, 허용 목록에 포함).
- 날짜 관용구 가드 결과 확인, 필요 시 허용 목록 갱신은 **리더 승인 후**(t34 선례).

## §F. 위험과 되돌리기

| 위험 | 완화 | 되돌리기 |
|------|------|----------|
| 응답 크기 증가(`all_stocks` 약 2.5천 행 × 필드 묶음) | 필드를 숫자 중심으로 최소화, 문구는 프론트에서 생성 | M1~M4 커밋 되돌림 |
| 임계값 체감 불일치(과열이 너무 많거나 적다) | 임계값을 응답 메타로 노출해 프론트 수정 없이 백엔드 한 곳만 조정 | 상수 한 줄 |
| 차트 셀 머리글 폭 부족 | 배지는 짧은 문구(연장/과열)와 아이콘, 폭 부족 시 숨김이 아니라 줄임 | M2 되돌림 |
| 기존 테스트가 새 필드 때문에 깨짐 | 모든 새 필드 기본값, 픽스처 무수정 목표 | — |

되돌리기는 코드 커밋 되돌림만으로 끝난다(DB·스키마 변경이 없는 안을 권장하는 이유).

## §F2. 다른 카드와 겹칠 수 있는 파일

실제 겹침을 명령으로 확인했다(research.md §7).

| 대상 | 결과 |
|------|------|
| 큐의 다른 진행 카드 t14·t15(테마 순위표 3일등락률·대표종목) | **교집합 0.** `git show WT-theme-table-fix:.moai/specs/SPEC-THEME-TABLE-FIX-001/research.md`에서 읽은 t14·t15 대상 파일: `backend/services/naver_theme_v2/{parser,service,crawler}.py`, `backend/services/naver_theme/{analyzer,config,parser}.py`, `backend/routers/themes.py`, `frontend/src/api/themes.ts`, `frontend/src/components/ThemeAnalysis/{ThemeRankingTable,ThemeAnalysis}.tsx`. 이 SPEC의 허용 목록과 겹치는 파일이 없다. 공유 컴포넌트 `MetricCell`은 이 SPEC이 수정하지 않는다. `WT-theme-table-fix` 브랜치는 main보다 문서 1파일(`SPEC-THEME-TABLE-FIX-001/research.md`)만 앞서 있다(research.md §7) |
| 큐의 t21(DROPPED, 차트 셀 SMA 선 색) | 폐기됨. 같은 `ChartCell.tsx` 영역이므로 부활하면 겹친다. t33(`6c1640b`)이 이미 SMA 색을 `maColors.ts`로 분리해 main에 있음 |
| 이미 main에 병합된 t34·t35 | t34가 `stage_service.py`·`schemas/stage.py`·`StockTable.tsx`·`stage.ts`·`global.css`·`stockTableColumns.ts`를 수정했고 이 SPEC은 그 위에 쌓인다. t35는 `market_service.py`·`schemas/market.py`·`types/market.ts`로 겹치지 않음 |
| 공유 파일(변경 빈도 높음) | `stage_service.py`, `schemas/stage.py`, `StockTable.tsx`, `ChartCell.tsx`, `global.css` — 병렬 카드가 새로 생기면 가장 먼저 충돌할 지점 |

## §F3. main 대 worktree 주의

- 작업 트리는 `WT-price-badges`(기준 main `2e4e550`), 로컬 main과 HEAD가 같은 `2e4e550`임을 확인했다. t34·t35가 이미 들어 있다.
- 운영 DB(`Output/stock_data_{daily,weekly}.db`)는 **주 체크아웃**에만 있고 이 worktree에는 없다. run 단계 실데이터 확인(AC-PBG-016)은 절대 경로 읽기 전용 접속으로 한다. 워크트리의 pytest는 합성 픽스처만 쓴다(t12 hermetic 규약).
- `moai todo`의 `daily.db.db`(0바이트)는 카드 원문의 경로 오기이며 실제 일봉 DB는 `stock_data_daily.db`다(research.md §1).
- 서브에이전트 스폰 전에 SPEC 파일 4종(+progress.md)을 커밋해야 한다(격리 워크트리가 낡은 트리를 쓰는 사례, 메모리 기록).

## §G. 결정이 필요한 질문

> 아래 항목은 사용자 결정이 필요하다. 각 항목은 번호 선택지, 권장안(맨 앞), 근거 데이터를 담는다. 수치 출처와 명령은 research.md.

### D1. 기준 변경 여부 — 40주 분류를 유지할지 [NEEDS CLARIFICATION]

1. **40주 분류 유지 + 30주 성분 병기 (권장)**: `stage` 값 불변, 30주 위치·기울기를 추가 표시.
2. 분류 기준을 30주선·4주 기울기로 교체: 모든 Stage 값·분포·섹터 집계·Stage 2 후보가 바뀌고 `rs_rebalance`(SPEC-RS-REBALANCE-001) 임계값 재보정 결과와 충돌.
3. 둘 다 계산하고 사용자가 전환: 응답·화면 복잡도와 골든 비교 범위가 두 배.

근거: 비교 가능 2,515개 중 40주 Stage 4가 2,081개(82.7%). 30주선 위·기울기 상승 105개는 전부 Stage 2 안(30주 쪽에만 있는 종목 0). Stage 2 349개 중 30주 기울기 하락 147개·30주선 아래 18개·같음 4개. 즉 병기하면 "Stage 2인데 30주 기울기는 꺾인" 종목 147개를 구분해 보여 줄 수 있다. 교체하면 기존 SPEC들의 골든 값이 전부 바뀐다.

### D2. SMA30 기울기 — 저장 vs 요청 시 계산 [NEEDS CLARIFICATION]

1. **요청 시 계산 (권장)** — §D 표.
2. 주봉 DB에 `SMA30_Trend` 열 저장 — 운영 DB 전체 재수집 위험.

근거: §D, research.md §5·§6.

### D3. 과열 임계값 [NEEDS CLARIFICATION]

세 성분 (일봉 FromSMA50 / 주봉 SMA10 이격 / 3개월 등락률), 기준일 2026-12-01, 전체 2,537개 기준:

| 안 | 값 (%) | 하나 이상 | 둘 이상 | 셋 모두 | Stage 2 중 하나 이상(349) |
|----|--------|-----------|---------|---------|---------------------------|
| 1. **중간 (권장)** | 30 / 15 / 50 | 138 (5.4%) | 48 (1.9%) | 29 (1.1%) | 94 |
| 2. 엄격 | 40 / 20 / 70 | 80 (3.2%) | 33 (1.3%) | 10 (0.4%) | 57 |
| 3. 매우 엄격 | 50 / 25 / 100 | 46 (1.8%) | 14 (0.6%) | 6 (0.2%) | 39 |
| 4. 느슨 | 20 / 10 / 30 | 243 (9.6%) | 103 (4.1%) | 미측정 | 147 |

단일 성분 도달: FromSMA50 ≥20/30/40/50/60 = 92/42/23/10/6개, 이격 ≥10/15/20/25/30 = 218/128/77/43/28개, 3개월 ≥30/50/70/100 = 93/45/23/13개. Stage 2 전체 모집단의 80·90·95번째 백분위: 이격 17.2/25.1/37.1, FromSMA50 19.8/29.8/42.5, 3개월 36.0/56.0/89.9. 안랩(FromSMA50 +81.8, 이격 +64.6, 3개월 +211.0)은 모든 안에서 과열이다. 임계값은 선택에 따라 백엔드 상수 한 곳만 바뀐다.

권장 이유: 하나 이상이 전체의 약 5%, 둘 이상이 약 2%라 "고르는 배지"로 쓸 수 있고, 느슨한 안은 Stage 2의 42%가 해당되어 변별력이 낮다. 전체 모집단의 백분위(p99 포함)는 측정하지 않았다(미검증).

### D4. 표시 면 [NEEDS CLARIFICATION]

1. **종목 표 + 차트 셀 머리글 (권장)** — 카드가 "화면에 보여 준다"고만 썼고 두 곳이 같은 Stage 숫자를 쓴다. 차트 셀 경로는 `stageMap` 확장 한 곳.
2. 종목 표만: 파일 수가 줄어든다(ChartGrid·ChartCell·StockItem 변경 제외).
3. 종목 표 + 차트 셀 + 섹터 상세 패널: 범위가 커진다(`SectorDetailPanel.tsx:193` 등).

### D5. 기울기 창 [NEEDS CLARIFICATION]

1. **4주만 (권장, 카드대로)**.
2. 4주와 16주 둘 다(30주선의 16주 기울기도): 40주 분류와 같은 창으로 비교 가능하지만 표시 항목이 늘어난다.

### D6. ±1% 경계 [NEEDS CLARIFICATION]

1. **경계 포함: ≥+1% 상승, ≤-1% 하락 (권장)** — 보고서 정의와 같다.
2. 경계 제외: >+1%, <-1%.

### D7. FromSMA50 기준일 [NEEDS CLARIFICATION]

1. **주봉 기준일과 같은 날짜의 일봉 행 (권장)**: 기준일 2026-12-01의 일봉이 존재함을 확인(`max(Date) ≤ 기준일` = 2026-12-01). 같은 날 행이 없으면 결측.
2. 일봉 DB의 해당 종목 최신 행: 날짜가 어긋날 수 있고 결측이 줄어든다.

### D8. 단계 집계 [NEEDS CLARIFICATION]

1. **2단: 연장(정확히 1개 도달) · 과열(2개 이상) (권장)** — 연장 90개 · 과열 48개(하나 이상 합계 138개 = 90 + 48, 기준일 2026-12-01, 모집단 2,537). Stage 2 안에서는 연장 53개 · 과열 41개(하나 이상 94개). 90·53은 측정한 138·94에서 48·41을 뺀 값이다(차감, 직접 관측 아님).
2. 성분별 배지만(집계 없음).
3. 1단 "과열"(하나 이상 도달): 하나 이상 도달한 138개 전체가 과열로 표시된다(연장 90개와 과열 48개를 구분하지 않는다).

### 부수 질문 (사용자 결정이 아니라 오케스트레이터 확인)

- **P1. progress.md**: 지시문은 "나열된 파일 외 생성 금지"였으나 SPEC 규칙은 모든 SPEC에 `progress.md`(§E 골격)를 요구한다(시대 분류기가 `§E.2~§E.4`를 찾는다). 이 SPEC은 골격 5줄짜리 `progress.md`를 함께 만들었다. 원치 않으면 삭제해도 다른 파일에 영향 없다.
- **P2. Tier**: `tier: M`(3파일 + research.md). Tier M 정의는 3파일이므로 `research.md`는 정의 밖의 추가 산출물이다. 린트가 거부하면 `design.md`를 더해 Tier L로 올리면 된다(REQ·AC는 상한 16/25 안).
- **P3. phase**: `"v0.6.0 target"`은 t34와 같은 미출시 릴리스를 가정했다.

## §H. 교차 참조

- `spec.md`(요구사항), `acceptance.md`(검증), `research.md`(근거).
- `.moai/specs/SPEC-VALUE-LEADERS-001/`(패턴 원본), `.claude/rules/moai/development/spec-frontmatter-schema.md`.
