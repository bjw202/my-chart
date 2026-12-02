# SPEC-DATA-FRESHNESS-001 실행 계획

> 요구사항 원문은 `spec.md` §3, 검증은 `acceptance.md`, 조사 근거는 `research.md`. 이 계획은 plan 단계 산출물이며 코드를 바꾸지 않았다.
>
> **읽는 순서**: 사람이 검토할 부분은 §G(결정 대기 6건과 하위 결정 2건)다. 바뀔 가능성이 큰 결정부터 적었고, 기계적인 마일스톤(§E)과 파일 목록은 그 뒤에 둔다. §G가 정해지기 전에는 run 단계가 결정에 묶인 마일스톤을 시작할 수 없다(§E 결정 관문).

## §A 맥락

### A.1 목표

1. DB 업데이트가 성공으로 끝나면 승인된 범위의 화면이 새로고침 없이 새 기준일을 보인다(F02).
2. 업데이트 실패가 화면에 정확히 보인다(현재는 오류 문구가 브라우저까지 오지 않는다, `backend/schemas/db.py:8-15`).
3. 테마 탭은 수동 갱신을 유지하면서 데이터의 기준 시각·출처(캐시 여부)·오래됨을 보인다.
4. 1W 값은 정의와 구간이 드러나고, D1에 따라 종목 단위 정의가 하나로 모인다(F01=F08).
5. 주봉 DB의 잔존 행(F12)을 찾고 정리하는 절차를 제공한다. 실행은 사용자 결정이다.

### A.2 Tier 판단 — M

- 파일 수: 결정에 따라 약 15~35개(§E 파일 목록). 같은 저장소의 형제 SPEC(SPEC-PRICE-BADGES-001)이 약 17개 파일·6 마일스톤으로 Tier M이었다.
- 세 하위 문제(재조회·테마 표시·1W 정의)가 서로 독립적이고, 1W 부분은 결정에 묶여 있어 실제 변경량이 결정 전에는 확정되지 않는다. D1=C이면 변경량이 크게 준다.
- REQ 16개, AC 16개로 Tier M 상한(각 16) 안이다. 형제 관례대로 research.md를 함께 둔다.
- 설계 결정이 남아 있고 화면이 여럿이지만 새 하위 시스템을 만들지 않으므로 Tier L(design.md)은 과하다.

### A.3 PRESERVE (바꾸지 않는 것)

| 대상 | 이유 |
|------|------|
| `my_chart/db/weekly.py`, `my_chart/price.py` | 잔존 행은 적재 결함이 아니고 1W에 영향이 없다(research.md §2). D4b=(b) 채택 시 SPEC 개정 후에만 손댄다 |
| `my_chart/analysis/weekly_grid.py` | 격자 규칙 CG-1~3과 `GRID_VERSION`. 잔존 날짜는 이미 대표 날짜가 아니다 |
| `my_chart/analysis/market_breadth.py` | 시장 폭 상승·하락 수는 1W 표면이 아니다(research.md §3.2) |
| `backend/services/naver_theme_v2/*`, `backend/services/naver_theme/*` | 카드 t38 영역. 테마 수집 경로와 `collected_at` 생성 형식은 이 SPEC 범위 밖 |
| `ThemeAnalysis.tsx`의 캐시 키·`CACHE_VERSION='v2'`·수동 🔄 동작 | REQ-NT3-015/016. 표시 요소만 바꾼다 |
| `UpdateProgress`의 기존 필드 5개 | 추가만 한다(REQ-DFR-002) |
| 기존 테스트 파일 | 수정 0. **예외는 D3b가 정하는 파일뿐**: D1=A/B이면 (i)은 두 파일 — `tests/test_screen_service.py`의 SQL 문자열 단언 1건과 `backend/tests/test_minervini_template.py`의 픽스처 함수 `_create_full_meta_db` 1개(새 열 추가) — 이 바뀌고, (ii)는 한 파일 — `tests/test_consumer_dates.py`의 값 단언 1건, 픽스처 함수 두 개, 새 `chg_1m` 단언 1건 — 이 바뀐다(§G D3b 표, research.md §3.7). 이 예외는 D1·D3b 결정 때 사용자가 함께 승인하며, 승인된 파일 밖의 기존 테스트 수정은 여전히 0이다. 그 밖에 기대값을 바꿔야 하는 경우가 나오면 blocker로 보고하고 SPEC 개정 후 진행 |
| 운영 DB `Output/stock_data_{weekly,daily}.db` | run 단계 검증에서 쓰기 금지. 읽기는 `mode=ro`로만 |

## §B 알려진 위험

| 번호 | 위험 | 대응 |
|------|------|------|
| B1 | 재조회 폭주: 신호 하나에 탭 7개 안팎이 동시에 조회한다. 차트 그리드의 셀이 많으면 `fetchChartData`가 셀 수만큼 다시 불린다(`ChartCell.tsx:213`) | 하위 결정 D5-셀. AC-DFR-003이 화면·호출 지점별 중복 0을 고정 |
| B2 | 숨은 탭도 탑재되어 있어(`AppContent.tsx:65-93`) 화면에 없는 탭이 조회한다 | 숨은 탭의 재조회는 허용하되 화면당 1회로 제한. 비활성 하위 탭(`useQuery`의 `enabled=false`)은 조회하지 않고 다음 활성화 때 새 응답을 받는다 |
| B3 | 스크린 재실행이 사용자가 보던 결과 순서·선택을 바꾼다 | 마지막 적용 필터 재사용, 적용 전이면 재실행 안 함(REQ-DFR-004) |
| B4 | D1=A/B면 종목 단위 1W 값이 바뀌어 기존 값 단언과 부딪친다 | plan 단계에서 측정 완료: 키를 언급하는 값 단언 1건(research.md §3.7). 필드 전략 D3b로 어느 파일이 바뀌는지 정해진다. (ii)는 완료된 SPEC-SECTOR-GRID-001의 가드(AC-SGR-006-A)를 건드리므로 픽스처까지 바꿔야 가드의 의도가 남는다(§G D3b). 사용자가 D1과 함께 승인 |
| B5 | 지수 1W(시장 개요)는 A안이면 일봉 지수 행이 필요하다. 운영 일봉 DB에 `index_prices` 테이블이 아직 없다(관측, research.md §3.5) | A안 채택 시 테이블이 없거나 비면 결측으로 표시하고 0으로 채우지 않는다(REQ-DFR-011). 다음 DB 업데이트 뒤 채워지는지는 미검증 |
| B6 | 진행 스트림이 완료 직후 닫히면 마지막 프레임을 놓칠 수 있다 | 종결 상태를 스트림 프레임과 별도로 다시 확인하는 경로(상태 조회)를 run 단계가 설계. AC-DFR-002의 "상태 확인 불가" 분기가 이를 고정 |
| B7 | 프론트 테스트를 저장소 루트에서 돌리면 워크트리 테스트까지 모은다(프로젝트 교훈) | `npm --prefix frontend run test`만 쓴다 |
| B8 | pytest가 lifespan을 돌리면 실제 `~/.goose-harness`를 건드린다(프로젝트 교훈) | `HOME`·`AI_REPORT_GOOSE_HARNESS_DIR`을 임시 디렉터리로 격리한 한 번의 호출 |
| B9 | 카드 t38과 같은 파일을 만질 수 있다 | §F2 |
| B10 | 데이터 갱신 신호를 기존 `refreshTick`으로 내면 결정 D5 전에 자동 재조회가 생긴다(`DataLoadContext.tsx:33,357`, `SectorAnalysis.tsx:100-110`, `BumpChart.tsx:83-86`, `RRGChart.tsx:151-185`) | M1은 조회를 일으키지 않는 전용 신호만 만든다. 신호를 `refreshAll`/`refreshTick`에 잇는 일은 M2(D5 후). AC-DFR-001이 "M1 상태에서 추가 조회 0"을 단언 |

## §C 사전 점검 (run 단계 첫 명령)

```bash
git -C /Users/byunjungwon/orca/workspaces/my_chart/t37 rev-parse HEAD
git -C /Users/byunjungwon/orca/workspaces/my_chart/t37 branch --show-current
git -C /Users/byunjungwon/orca/workspaces/my_chart/t37 diff --stat 96fedf0 -- backend my_chart frontend/src scripts tests
ls /Users/byunjungwon/orca/workspaces/my_chart/t37/tests/fixtures/frozen/
npm --prefix /Users/byunjungwon/orca/workspaces/my_chart/t37/frontend run typecheck 2>&1 | tail -5
```

세 번째 명령의 출력이 비어 있지 않으면 기준 상태가 아니므로 M0 전에 멈추고 보고한다.

## §D 1W 정의 비교 (D1 판단 자료)

운영 DB 실측. "현재 저장 `CHG_1W`" 행의 ≥10% 수치는 두 종류다. **저장 값**은 주봉 DB의 `CHG_1W` 열을 그대로 센 것이고, **재구성 값**은 같은 정의(`my_chart/price.py:154-156` `pct_change(1)`, 최신 행 ÷ 직전 행)를 일봉 종가에 적용해 다시 계산한 것이다. 11-30 주봉 행은 이미 12-01 행으로 대체되어 DB에 없으므로 월요일 칸은 재구성 값뿐이다(`evidence/n3_stored_chg1w.txt`). A안의 창은 **t−5 세션**(시장 거래일 달력에서 기준일보다 5세션 앞선 날의 일봉 종가 대비, 수익 구간 5개) 하나로 고정했다(`spec.md` §1.4, REQ-DFR-011). 월·화 모두 같은 정의로 다시 쟀다(`evidence/f01_1w_window_t5.txt`). 이전 측정 파일(`evidence/f01_1w_definitions.txt`)은 월요일을 t−4로 잰 값(791)이 섞여 있어 정정 기록으로 남긴다.

| 정의 | 식 | 기준일 12-01(화) 창 | 12-01 ≥10% | 기준일 11-30(월) 창 | 11-30 ≥10% | 지연 |
|------|----|--------------------|-----------|---------------------|-----------|------|
| 현재 저장 `CHG_1W` (`weekly_bar`) | 최신 주봉 종가 / 직전 주봉 종가 − 1 | 11-27 → 12-01 (2거래일) | 저장 값 **230** (일봉 재구성 244) | 11-27 → 11-30 (1거래일) | 재구성 값만 있음: 139. 1D ≥10% 집합과 같으나, 재구성이 곧 1D 계산이므로 정의상 같다(관측된 저장 값 아님) | 없음 |
| A. 일봉 t−5 세션 (`trading_days_5`) | 일봉 종가(t) / 일봉 종가(t−5 세션) − 1 | 11-24 → 12-01 | 839 | 11-23 → 11-30 | 967, 1D 집합(139)과 다름 | 없음 |
| B. 완성 주봉 (`completed_week`) | 마지막 완성 주봉 / 그 전 완성 주봉 − 1 | 11-20 → 11-27 | 미측정 | 11-20 → 11-27 | 미측정 | 최대 1주 |
| 섹터 `anchor(t,7)` (`anchor_7d`) | 종가(t) / 종가(t−7일 이하 최신 history 바) − 1 | 11-20 → 12-01 | 813 | 11-20 → 11-30 | 미측정 | 없음 |

계산 예(A안, 시장 거래일 달력 = 일봉 DB 날짜 중 행 수가 최근 120개 날짜 중앙값 2542.5의 절반 이상인 날, 최근 120개 날짜에 희소 날짜 없음):

- 기준일 2026-11-30(월): 달력 `…11-20, 11-23, 11-24, 11-25, 11-26, 11-27, 11-30` → t−5 세션 = **11-23**. 종목 2537개, t−5 세션 행이 없는 종목 0.
- 기준일 2026-12-01(화): 달력 `…11-24, 11-25, 11-26, 11-27, 11-30, 12-01` → t−5 세션 = **11-24**. 종목 2537개, t−5 세션 행이 없는 종목 0.
- 저장 값 230과 재구성 값 244의 차이: 12-01 종목 2537개 중 476개에서 저장 `CHG_1W`가 일봉 2일 비율과 다르다(저장 값에서만 ≥10%인 종목 4, 재구성 값에서만 18). 주봉 종가 자체가 일봉 종가와 다른 종목이 있기 때문이다(research.md §3.4). 월요일=1D라는 결론은 이 차이와 무관하게 정의에서 나온다.

A가 기간 길이를 늘 같게 유지하고 월요일 문제를 정의 자체로 없앤다. B는 지연이 있고 실측이 없다. 섹터 정의는 이미 부분 주를 피하지만 창 길이가 요일마다 6~9거래일로 변한다.

## §E 마일스톤

순서는 되돌리기 어려운 결정(응답 필드 추가·사용자 흐름)부터, 기계적 작업(스크립트·문서)은 뒤로 둔다. M0만은 어떤 코드 변경보다 먼저다(HARD).

### 결정 관문

| 마일스톤 | 필요한 결정 | 결정 전 착수 |
|----------|-------------|--------------|
| M0 | 없음 | 가능 |
| M1 | 없음. 전용 신호만 만들고 어떤 조회에도 잇지 않는다 | 가능 |
| M2 | D5, D5-셀 | **불가** |
| M3 | REQ-006·007은 없음, REQ-008은 D6 | REQ-006·007만 가능 |
| M4 | REQ-009는 없음, REQ-010~013은 D1·D2·D3·D3b | REQ-009만 가능 |
| M5 | REQ-014·015 절차는 없음. 운영 DB 실행은 D4(이 SPEC의 run 단계에 포함되지 않음) | 가능 |
| M6 | 위 결정의 결과 | 마지막 |

### M0 — 기준선 캡처 (HARD, 첫 단계)

- 새 파일 `scripts/spec_checks/capture_data_freshness_baseline.py`를 먼저 단독 커밋하고, 애플리케이션 파일이 `96fedf0`과 같은 상태에서 실행한다.
- 픽스처: `tests/fixtures/frozen/aggregation-2026-08-11/`(registry·daily·weekly). 운영 경로 차단 단언은 `scripts/spec_checks/capture_value_leaders_baseline.py`와 같은 방식을 재사용한다.
- 캡처 대상: 1W 값을 내보내는 응답 전부(`/api/stage/overview` all/kospi/kosdaq, 스크린 결과, 시장 개요, 섹터 순위(미니 히트맵 공용), 트리맵 1w, 종목 버블 1w, 섹터 상세·섹터 버블 1w, Bump 이력). D1이 아직 열려 있어도 캡처는 같다.
- 기존 테스트 영향 목록은 plan 단계에서 이미 측정했다(`evidence/d1_test_impact.txt`, research.md §3.7). M0은 같은 스크립트를 다시 돌려 숫자가 같은지만 §E.2에 적는다.

### M1 — 업데이트 종결 상태와 전용 신호 (REQ-DFR-001, 002)

- 백엔드: 진행 상태 응답에 종결 상태(성공/실패)와 오류 문구 필드를 추가한다. 상태 저장소에는 이미 `done`·`error`가 있다(`backend/services/progress_store.py`).
- 프론트: 진행률 100% 추정 대신 종결 상태로 완료를 판정하고, 성공 시 **전용 데이터 갱신 신호**(예: 새 카운터 `dataVersion`)를 한 번 올린다. 이 신호는 어떤 `useQuery`·effect의 의존성에도 넣지 않고, `refreshTick`·`refreshAll`·캐시를 건드리지 않는다. 실패 시 백엔드 문구를, 종결 없이 스트림이 닫히면 "상태 확인 불가"를 표시한다.
- 업데이트 버튼이 완료 뒤 자기 기준일을 다시 읽는 기존 동작(`DbUpdateButton.tsx:16-22`)은 판정 기준만 종결 상태로 바꾸고 유지한다.

### M2 — 재조회 연결 (REQ-DFR-003, 004, 005, 016) — D5 필요

- D5=A/B: M1의 전용 신호를 §G D5 표의 범위에 잇는다. `useQuery` 패널은 신호 → `refreshAll()`(캐시 비움 + `refreshTick` 증가) 경로를 재사용하고, `refreshTick`을 이미 구독하는 화면(섹터 순위·RRG·Bump)은 그대로 둔다. 그 밖의 화면(시장 개요 Stage 2 수, 트리맵, 차트 그리드 단계, 상태 표시줄, 스크린, 종목 원장)은 신호에 직접 반응한다. 같은 화면이 두 경로로 두 번 조회하지 않게 한다(AC-DFR-003).
- D5-셀: 차트 셀을 하위 결정대로 잇는다.
- D5=A: 백엔드 분석 캐시(`backend/services/analysis_service.py`의 TTLCache)를 성공 종결 직전에 비운다.
- D5=C: 안내 띠와 "지금 갱신" 동작만 만든다. 자동 재조회 연결은 하지 않는다.

### M3 — 테마 기준 시각·출처와 오래됨 (REQ-DFR-006, 007, 008)

- REQ-007: 툴바의 기존 문구(`ThemeAnalysis.tsx:239-242`, 수집 시각 UTC ISO 원문)를 지역 시간 형식으로 바꾸고, 캐시에서 읽은 경우 저장 시각(`saved_at`)과 캐시 표시를 더한다. 캐시 읽기 경로(`ThemeAnalysis.tsx:96-103`)가 출처를 화면 상태로 넘겨야 한다.
- REQ-008(D6 후): DB 마지막 업데이트 시각(`/api/db/last-updated`의 `last_updated`)과 비교해 오래됨 표시. 비교는 문자열이 아니라 시점으로 한다(`last_updated`는 시간대 없는 서버 지역 시각, 테마 수집 시각은 UTC 오프셋 포함). 테마 탭은 숨은 채 탑재돼 있으므로 데이터 갱신 신호를 받으면 `fetchLastUpdated`를 한 번 다시 부르고 재판정한다(테마 조회 0, AC-DFR-003·009). 이 재조회는 메타데이터 읽기라 D5 재조회 범위 밖이고 D5=C에서도 신호 때 일어난다(안내 띠의 "지금 갱신"은 반복하지 않음, REQ-016). 비교하는 테마 시각은 `metadata.collected_at`이고 `saved_at`은 쓰지 않는다. `last_updated`(`2026-12-01T16:05:02.746149`)는 API 값을 바꾸지 않고(상태 표시줄이 원문을 보임, `StatusBar.tsx:28`) 테마 탭에서 정규화한다: 형식 `YYYY-MM-DDTHH:MM:SS[.f{1,6}]`를 확인하고 소수를 밀리초까지 자른 뒤 지역 시각으로 해석한다. 형식이 맞지 않거나 결과가 유효한 시점이 아니면 "읽을 수 없음"과 같이 처리한다(배지 없음, 기준 시각 문구만, 예외 없음). 수집 시각이 파싱되지 않을 때도 같다.
- REQ-006: 데이터 갱신 신호가 테마 조회·캐시에 아무 영향이 없음을 테스트로 고정.

### M4 — 1W 정의 (REQ-DFR-009~013)

- REQ-009(결정 무관): 1W를 내보내는 응답에 정의 식별자와 구간 날짜를 추가하고, `spec.md` §3.7의 모든 1W 표면에 툴팁으로 보인다. 응답 수준(루트) 필드로 두면 컨테이너(`StockExplorer`, `MarketOverview`, `BubbleChart`, `SectorAnalysis`, `FilterBar`)가 자식에게 넘겨야 한다(컨테이너 렌더 규칙의 대상).
- REQ-010·011(D1=A/B): 종목 단위 1W 계산을 백엔드 한 곳(예: 새 모듈 `my_chart/analysis/period_returns.py`)으로 모으고 승인 표면이 그것을 쓴다. 스크린 필터가 같은 값을 쓰도록 `stock_meta`에 새 열을 두거나(D3b=i) `stock_meta.chg_1w`의 출처를 바꾼다(D3b=ii). 화면 응답의 1W 필드는 두 경우 모두 이름을 유지하고 결정된 정의의 값을 싣는다. 기준일은 일봉 DB 시장 거래일 달력의 마지막 날짜다(`spec.md` §1.4).
- REQ-012(D2), REQ-013(D3).

### M5 — 잔존 행 스크립트 (REQ-DFR-014, 015)

- 새 파일 `scripts/weekly_sparse_rows.py`, 하위 명령 `detect`(읽기 전용)·`cleanup`(기본 dry-run, `--apply`일 때만 쓰기, 쓰기 전 백업, 멱등).
- 판정 조건은 `spec.md` §1.4 그대로이며 `weekly_grid`의 대표 날짜·임계값을 재사용한다(같은 판단을 두 번 구현하지 않음). 조건 ①의 대표 날짜는 CG-1 후보 전체, 즉 격자 날짜(`WeeklyGrid.dates`)와 CG-3 배제 날짜(`WeeklyGrid.exclusions`)를 합친 집합이다. 격자 날짜만 쓰면 주 전체가 희소한 주의 유일 행이 잔존 행으로 잡혀 판정이 달라진다(`evidence/o1_sparse_only_week.txt`). 운영 DB는 CG-3 배제가 0개라 두 방식 모두 19행이다(research.md §2.3·§2.4).
- 테스트는 픽스처 사본에 잔존 행과 변별 대조군(②·④ 고립)을 주입해서만 돈다. 운영 DB 실행 절차는 §G D4에 적었고 실행은 사용자 몫이다.

### M6 — 마무리

- 실데이터 읽기 전용 확인 스크립트 `scripts/spec_checks/check_data_freshness_live.py`(운영 DB `mode=ro`, 쓰기 0).
- `CHANGELOG.md` `[Unreleased]` 항목.
- 범위 점검(acceptance.md §범위 점검).

### 예상 변경 파일

이 절의 파일 목록과 `acceptance.md` 범위 점검(표·정규식)은 같은 집합이다. 한쪽을 바꾸면 다른 쪽도 바꾼다.

결정과 무관하게 바뀌는 파일:

| 파일 | 마일스톤 | 내용 |
|------|----------|------|
| `scripts/spec_checks/capture_data_freshness_baseline.py` (새) | M0 | 기준선 캡처 |
| `backend/schemas/db.py` | M1 | 종결 상태·오류 문구 필드 추가 |
| `backend/routers/db.py` | M1 | 스트림이 종결 상태를 담음 |
| `frontend/src/types/chart.ts` | M1 | `UpdateProgress` 타입 확장 |
| `frontend/src/hooks/useDbUpdate.ts` | M1 | 종결 판정·전용 신호 발생 |
| `frontend/src/components/FilterBar/DbUpdateButton.tsx` | M1 | 오류·상태 확인 불가 표시 |
| `frontend/src/contexts/DataLoadContext.tsx` | M1 | 전용 신호(예: `dataVersion`) 보관·구독 수단. `refreshTick` 동작은 바꾸지 않음 |
| `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | M3 | 지역 시간 문구·저장 시각·캐시 표시(오래됨 판정과 데이터 갱신 신호 뒤 DB 업데이트 시각 재조회·재판정은 D6 후) |
| `frontend/src/api/themes.ts` | M3 | `collected_at` 타입 노출이 필요하면(이미 있으면 무변경) |
| `frontend/src/api/history.ts` | M4 | Bump 응답 타입(`SectorHistoryWeek`·`SectorHistoryResponse`, `history.ts:5-37`)에 정의·구간 필드 추가. `BumpChart.tsx:7-8`이 이 파일에서 함수와 타입을 가져온다(REQ-009, 결정 무관) |
| `frontend/src/styles/global.css` | M3·M4 | 문구·배지·툴팁 스타일 |
| 1W 표시 파일: `frontend/src/components/StockExplorer/StockTable.tsx`, `frontend/src/components/FilterBar/ReturnFilter.tsx`, `frontend/src/components/MarketOverview/TreemapHeatmap.tsx`, `frontend/src/components/MarketOverview/MarketPhaseCard.tsx`, `frontend/src/components/MarketOverview/MiniHeatmap.tsx`, `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx`, `frontend/src/components/SectorAnalysis/SectorDetailPanel.tsx`, `frontend/src/components/SectorAnalysis/StockBubbleChart.tsx`, `frontend/src/components/SectorAnalysis/SectorBubbleChart.tsx`, `frontend/src/components/SectorAnalysis/BumpChart.tsx` | M4 | 정의·구간 툴팁(REQ-009) |
| 1W 컨테이너 파일: `frontend/src/components/StockExplorer/StockExplorer.tsx`, `frontend/src/components/MarketOverview/MarketOverview.tsx`, `frontend/src/components/SectorAnalysis/BubbleChart.tsx`, `frontend/src/components/SectorAnalysis/SectorAnalysis.tsx`, `frontend/src/components/FilterBar/FilterBar.tsx`, `frontend/src/contexts/MarketContext.tsx` | M4 | 응답 수준 정의·구간 필드를 자식에게 넘김(필드를 항목 수준에 두면 무변경일 수 있음) |
| 1W 응답 파일: `backend/services/stage_service.py`, `backend/schemas/stage.py`, `backend/services/market_service.py`, `backend/schemas/market.py`, `backend/schemas/sector.py`, `backend/schemas/sector_advanced.py`, `my_chart/analysis/sector_advanced.py`, `backend/services/sector_ranking_service.py`, `backend/services/sector_advanced_service.py` | M4 | 정의 식별자·구간 날짜 추가 필드(REQ-009) |
| 관련 프론트 타입 `frontend/src/types/*.ts` (stage·market·bubble 등 해당 파일) | M4 | 새 필드 타입. `frontend/src/api/` 아래에서 응답 타입을 선언하는 파일은 `aiReport.ts`·`history.ts`·`stocks.ts`·`themes.ts`뿐이며, 그중 1W 응답 타입은 `history.ts`만이다(위 행) |
| `scripts/weekly_sparse_rows.py` (새) | M5 | detect·cleanup |
| `scripts/spec_checks/check_data_freshness_live.py` (새) | M6 | 실데이터 읽기 전용 확인 |
| `CHANGELOG.md` | M6 | 항목 |
| 새 테스트(아래) | 각 M | — |

결정에 따라 추가되는 파일:

| 조건 | 파일 |
|------|------|
| D5=A/B | `frontend/src/contexts/DataLoadContext.tsx`(신호 → `refreshAll` 연결), `frontend/src/contexts/MarketContext.tsx`, `frontend/src/components/MarketOverview/MarketOverview.tsx`, `frontend/src/components/MarketOverview/TreemapHeatmap.tsx`, `frontend/src/components/ChartGrid/ChartGrid.tsx`, `frontend/src/components/StatusBar/StatusBar.tsx`, `frontend/src/contexts/ScreenContext.tsx`, `frontend/src/hooks/useStockMaster.ts`, `frontend/src/components/SectorAnalysis/SectorAnalysis.tsx`(이미 연결돼 있으면 무변경), `frontend/src/components/StockExplorer/StockExplorer.tsx`(`useQuery` 경로면 무변경) |
| D5-셀 = 보이는 셀만 / 탑재된 셀 전부 | `frontend/src/components/ChartGrid/ChartCell.tsx` |
| D5=A | `backend/services/analysis_service.py`, `backend/services/db_service.py` |
| D5=C | `frontend/src/AppContent.tsx`(안내 띠 위치), 새 컴포넌트 `frontend/src/components/common/DataUpdatedNotice.tsx` |
| D6 확정 | 위 `ThemeAnalysis.tsx`에 포함(추가 파일 없음) |
| D1=A/B | 새 모듈 `my_chart/analysis/period_returns.py`, `backend/services/meta_service.py` |
| D1=A/B, D3b=(i) 새 열 | `backend/services/screen_service.py`(필터 열 변경), 기존 테스트 `tests/test_screen_service.py`(SQL 문자열 단언 1건)와 `backend/tests/test_minervini_template.py`(픽스처 함수 `_create_full_meta_db` `:72-196`에 새 열 추가. 없으면 `test_existing_chg_filters_unchanged` `:668-682`가 `OperationalError`로 실패, `evidence/n3_1_option_i_fixture.txt`, research.md §3.7) |
| D1=A/B, D3b=(ii) 기존 열 교체 | 기존 테스트 `tests/test_consumer_dates.py`(값 단언 `:534`, 일봉 픽스처 함수 `_build_daily_db_for_meta` `:104-122`, 주봉 픽스처 행 함수 `_row` `:80`, §G D3b) |
| D2=align | `my_chart/analysis/sector_metrics.py` |
| D3=keep | 1W 표시 파일 중 승인 표면(위 목록 안) |

새 테스트 파일:

| 파일 | 대상 AC |
|------|---------|
| `backend/tests/test_data_freshness_api.py` | AC-DFR-001, 002, 005, 010, 016 |
| `tests/test_period_returns.py` | AC-DFR-011, 012, 013 |
| `tests/test_weekly_sparse_rows.py` | AC-DFR-014, 015 |
| `frontend/src/__tests__/DataFreshnessApp.test.tsx` | AC-DFR-001~004, 006, 010(필터 바) (앱 루트 렌더) |
| `frontend/src/components/ThemeAnalysis/__tests__/ThemeFreshness.test.tsx` | AC-DFR-007~009 (앱 루트 렌더로 탭 진입) |
| `frontend/src/components/StockExplorer/__tests__/StockExplorer1WDefinition.test.tsx` | AC-DFR-010, 011, 013 (StockExplorer 렌더) |
| `frontend/src/components/SectorAnalysis/__tests__/Sector1WLabel.test.tsx` | AC-DFR-010, 012 (SectorAnalysis 렌더, Bubble·Bump 하위 탭 전환 포함) |
| `frontend/src/components/MarketOverview/__tests__/MarketOverview1W.test.tsx` | AC-DFR-010 (MarketOverview 렌더, Mini·Treemap 뷰) |

## §F 위험과 되돌리기

- 모든 변경은 추가 필드·새 파일·신호 연결이다. 되돌리기는 run 단계 커밋 단위 `git revert`.
- D1=A/B의 값 변경은 되돌리면 이전 정의로 돌아온다. 저장 데이터(`CHG_1W` 열)는 손대지 않으므로 데이터 복구가 필요 없다. `stock_meta`는 다음 DB 업데이트 때 다시 만들어진다(`rebuild_stock_meta`).
- 잔존 행 정리(D4)는 이 SPEC의 run 단계에서 운영 DB에 실행되지 않는다. 사용자가 실행한 경우 되돌리기는 스크립트가 만든 백업 파일로 DB를 교체하는 것이다(§G D4 절차). `git revert`는 코드만 되돌리고 지워진 행은 돌려놓지 않는다.

### §F2 다른 카드와의 겹침 — t38

- t38: "종목 → 테마 태그"(워크트리 `/Users/byunjungwon/orca/workspaces/my_chart/t38`, 브랜치 `WT-stock-theme-tags`, 기준 `96fedf0`). 저장·시점·표시가 아직 미정이고 SPEC 디렉터리가 없다(관측, research.md §6).
- 이 SPEC은 `backend/services/naver_theme_v2/*`를 건드리지 않는다.
- 겹칠 수 있는 파일(t38이 종목 표나 차트 셀에 태그를 띄우면 같은 파일을 고친다):

| 파일 | 이 SPEC에서의 변경 | 겹침 가능성 |
|------|---------------------|-------------|
| `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | 툴바 시각 문구·캐시 표시·오래됨 | 높음(테마 화면) |
| `frontend/src/components/StockExplorer/StockTable.tsx` | 1W 툴팁 | 중간 |
| `frontend/src/components/StockExplorer/StockExplorer.tsx` | 1W 응답 필드 전달(M4), D5 연결 | 중간 |
| `backend/services/stage_service.py` | 1W 정의 필드 | 중간(종목 표 응답) |
| `frontend/src/components/ChartGrid/ChartCell.tsx` | D5-셀 포함 시 | 중간(보고서상 S9가 만짐) |
| `frontend/src/styles/global.css` | 문구·툴팁 스타일 | 높음(추가만이면 충돌은 텍스트 병합 수준) |

- 대응: 먼저 병합되는 쪽을 받아 들이고, 각자 추가만 하는 규칙을 지킨다. 같은 줄을 고치는 충돌이 나면 lane이 해결하지 않고 리더에게 blocker로 보고한다.

### §F3 main과 worktree

- 작업 위치는 워크트리 `/Users/byunjungwon/orca/workspaces/my_chart/t37`, 브랜치 `WT-data-freshness`. 명령은 `git -C <경로>`로 실행한다.
- 워크트리에는 `.venv`가 없다. Python은 주 체크아웃 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python`을 쓴다.
- 운영 DB는 주 체크아웃 `Output/` 아래에 있다. 검증은 읽기 전용으로만 연다.

## §G 결정 대기 항목

각 항목은 선택지, 작업자 권장안, 권장 근거, 권장이 성립하는 조건을 적었다. 권장안은 관측 근거(research.md)에 기대며 사용자 선호를 관측한 것은 아니다.

### D1 — 종목 단위 1W 정의 [NEEDS CLARIFICATION]

- 질문: 종목 단위로 1W를 보여 주는 화면들을 어느 정의로 통일할까?
- 선택지:
  - **A. 일봉 t−5 세션**(`trading_days_5`): 시장 거래일 달력에서 기준일보다 5세션 앞선 날의 종가 대비. 기간 길이가 요일과 무관하게 5개 수익 구간으로 같고, 월요일에 1D와 같아지지 않는다(11-30 실측: 1D ≥10% 139 대 A안 967). 일봉 DB를 읽는다. 지수 1W는 일봉 지수 행(`index_prices`)이 필요한데 운영 일봉 DB에 아직 테이블이 없다(B5).
  - **B. 완성 주봉**(`completed_week`): 주봉 DB만 쓴다. 이번 주 움직임이 반영되지 않아 최대 1주 늦다. 운영 DB 실측 없음.
  - **C. 정의 유지 + 라벨**: 값은 지금 그대로 두고 REQ-009(정의·구간 표시)만 한다. 월요일=1D 문제는 남지만 툴팁의 구간 날짜로 드러난다.
- **작업자 권장: A**, 구간 날짜를 툴팁으로 표시. 성립 조건: 스윙 매매에서 "최근 1주"를 늘 같은 길이로 보고 싶을 때. 이번 주 누적 움직임을 따로 보고 싶다면 D3=keep과 함께 고른다.
- 기존 테스트 비용(A·B 공통, plan 단계 측정, research.md §3.7): 종목 단위 1W 키를 참조하는 테스트 파일은 Python 26개·TypeScript 22개다. 그중 **값을 단언하는 것은 1건**(`tests/test_consumer_dates.py:534`, `stock_meta.chg_1w`가 주봉 대표 바 값과 같다는 단언)이고, 나머지 단언 8건은 키 존재·속성 존재·SQL 문자열을 보는 구조 단언이다. 어느 파일이 바뀌는지는 D3b가 정하며, (ii)는 단언 1건 외에 픽스처 함수 두 개도 바뀐다(D3b 표). C는 비용 0.
- 적용 표면(A 또는 B일 때):

| 표면 | 현재 출처 | 포함 권장 |
|------|-----------|-----------|
| 종목 표 1W% | `stage_service.py:164,186,358,403` (주봉 `CHG_1W`) | 포함 |
| 스크린 필터 `chg_1w_min` | `screen_service.py:100-102` ← `stock_meta.chg_1w` ← `meta_service.py:215-222,338` | 포함(표시값과 같아야 함) |
| 트리맵 1W | `sector_advanced.py:537-548,795,840` | 포함 |
| 종목 버블 1W | `sector_advanced.py:664,733` | 포함 |
| 시장 개요 지수 카드 등락률 | `market_service.py:42-70` → `MarketPhaseCard.tsx:72-88`(라벨 없이 표시) | 포함(지수 행 없으면 결측) |
| 시장 폭 상승·하락 수 | `market_breadth.py:88,185-209` | **해당 없음(확정)**: 화면에 표시되지 않고 Breadth Score의 한 성분으로만 쓰인다(research.md §3.2). 바꾸지 않는다 |

### D2 — 섹터 단위 1W [NEEDS CLARIFICATION]

- 질문: 섹터 단위 1W(`anchor(t,7)`, `sector_metrics.py:73,262-290`)를 종목 단위 정의에 맞출까? 대상 표면은 시장 개요 미니 히트맵(기본 뷰), 섹터 순위 1W 열, 섹터 상세 1W 막대, 섹터 버블 색(기간 1W), Bump 툴팁의 순위 기준 초과수익률(기간 1W)이다.
- 선택지: **align**(같은 규칙) / **label**(그대로 두고 "섹터 1W(7일 앵커)" 같은 다른 라벨과 구간 날짜).
- **작업자 권장: label**(약한 권장). 근거: 섹터 집계는 골든 픽스처가 촘촘하게 고정돼 있어(SPEC-SECTOR-AGGREGATION-001) 정의 변경 비용이 크고, `anchor(t,7)`은 이미 부분 주를 피한다. 성립 조건: 섹터와 종목의 1W를 같은 숫자로 비교할 일이 드물 때. 자주 비교한다면 align이 맞다. align의 기존 테스트 비용은 측정하지 않았다(research.md §9).

### D3 — 이전 1W를 옵션으로 남길까, 필드는 어떻게 할까 [NEEDS CLARIFICATION]

- D3 질문: 바꾸기 전 1W(이번 주 누적)를 화면에 남길까?
  - 선택지: **keep**(별도 라벨로 남김) / **drop**.
  - **작업자 권장: drop**. 근거: 같은 이름의 값이 둘이면 이번 혼란을 다시 만든다. 성립 조건: D1=A 또는 B일 때만 의미가 있다(D1=C면 D3·D3b 모두 생략).
- D3b 질문: 스크린 필터가 읽는 `stock_meta`의 1W 열을 새 정의로 바꿀까, 새 열을 두고 기존 열은 그대로 둘까? 화면 응답의 1W 필드는 두 선택지 모두 이름을 유지하고 결정된 정의의 값을 싣는다(D3=drop이면 이전 값은 응답에 없다). REQ-010(스크린 필터와 표시값이 같은 값)은 두 선택지 모두에서 지킨다.

| 선택지 | 바뀌는 것 | 바뀌는 기존 테스트(plan 단계 측정·판독) |
|--------|-----------|------------------------------------------|
| **(i) 새 열** | `stock_meta`에 새 열(예: `chg_1w_t5`)을 두고 스크린 필터가 새 열로 거른다. 기존 `stock_meta.chg_1w`는 주봉 정규 대표 바 값으로 남되 어떤 화면·필터도 읽지 않는다 | 두 파일. ① `tests/test_screen_service.py:114`(`"chg_1w >= ?" in where`, SQL 문자열 단언) 1건이 새 열 이름으로 바뀐다. ② `backend/tests/test_minervini_template.py`의 픽스처 함수 `_create_full_meta_db`(`:72-196`)가 만드는 `stock_meta`에 새 열이 없어, 같은 파일의 `test_existing_chg_filters_unchanged`(`:668-682`, `chg_1w_min=1.0`)가 `OperationalError: no such column`으로 실패한다(필터 경로를 새 열로 흉내 낸 실행 관측, `evidence/n3_1_option_i_fixture.txt`. 비-Minervini 경로는 이 예외를 다시 던진다, `screen_service.py:194-200`). 이 픽스처에 새 열 하나를 더해야 한다(단언 변경 없음). 스크린 SELECT는 `chg_1w`를 고르지 않으므로(`screen_service.py:184-188`) 필터를 쓰지 않는 테스트는 영향이 없다. 테스트 중 `chg_1w_min`을 쓰는 파일은 위 둘과 스키마 검증뿐인 `backend/tests/test_screen_patterns_limit.py:49`(값 `None`)이다(`grep -rln chg_1w_min tests backend/tests`). `stock_meta`를 직접 만드는 `tests/test_screen_codes_filter.py:34`, `tests/test_api.py:73`은 `chg_1w_min`을 쓰지 않는다. SPEC-SECTOR-GRID-001 AC-SGR-006-A 가드는 그대로 유효하다 |
| **(ii) 기존 열 교체** | 기존 `stock_meta.chg_1w`의 출처를 일봉 t−5 세션 값으로 바꾼다. 열 이름·필터 SQL은 그대로 | `tests/test_consumer_dates.py` 한 파일의 세 곳. ① 값 단언 `:534`(`chg_1w == CHG_1W_ON_FULL`). ② 일봉 픽스처 함수 `_build_daily_db_for_meta`(`:104-122`): 지금은 종목마다 `DAILY_DATE` 한 행뿐이라(`:50`, `:118`) A안에서는 t−5 세션이 없어 `chg_1w`가 결측(None)이 된다(REQ-011). 기대값을 결측으로 바꾸면 부분 주 누출을 잡던 가드가 아무것도 잡지 못한다. 그래서 이 함수가 시장 거래일 달력 날짜 6개 이상을 서로 다른 종가로 만들어야 하고, 단언은 "`chg_1w`가 그 t−5 구간 값과 같고 `CHG_1W_ON_FULL`·`CHG_1W_ON_PARTIAL` 어느 쪽과도 다르다"로 바뀐다. ③ 이 테스트가 지키던 원래 의도(`meta_service`의 주봉 기준일이 순진한 `MAX(Date)`가 아니라 정규 대표 바라는 것, 파일 머리말 `:1-11`)는 `chg_1w`가 더는 주봉을 읽지 않으므로 다른 주봉 출처 열로 옮겨야 관측된다. 주봉 픽스처 행 함수 `_row`(`:80`)는 두 날짜의 `CHG_1M`이 같은 값(0.05)이라 판별이 안 되므로, 날짜별로 다른 `CHG_1M`을 넣고 `stock_meta.chg_1m`을 단언하는 변경이 필요하다. 대조(교훈 #9): `meta_service`를 주봉 `CHG_1W`로 되돌리면 ②의 단언이, 공유 헬퍼를 순진한 `MAX(Date)`로 되돌리면 ③의 단언이 RED가 되어야 한다 |

- 두 선택지의 실제 비용(3회차 감사 N3-1로 (i) 비용 정정):

| 항목 | (i) 새 열 | (ii) 기존 열 교체 |
|------|-----------|-------------------|
| 바뀌는 기존 테스트 파일 | 2개(`tests/test_screen_service.py`, `backend/tests/test_minervini_template.py`) | 1개(`tests/test_consumer_dates.py`) |
| 바뀌는 단언 | 1건(SQL 문자열의 열 이름) | 1건 재작성 + 새 단언 1건(`chg_1m`) |
| 바뀌는 픽스처 함수 | 1개(열 하나 추가) | 2개(일봉 날짜 6개 이상, 주봉 날짜별 `CHG_1M`) |
| 완료된 SPEC의 가드(AC-SGR-006-A) | 그대로 | 판별 대상을 `chg_1w`에서 `chg_1m`으로 옮겨 다시 써야 의도가 남음 |
| `stock_meta`의 1W 열 | 2개(화면이 읽지 않는 기존 열 + 필터가 읽는 새 열) | 1개 |

- **작업자 권장: (i) 유지** (2회차 감사 N-4로 (ii)에서 바꿨고, 3회차 정정 뒤 다시 판단). 한 줄 근거: 비용 차이는 줄었지만 (i)의 변경은 열 이름과 픽스처 열 하나라는 기계적 수정이고 완료된 SPEC의 가드를 건드리지 않는 반면, (ii)는 그 가드의 판별 대상 자체를 다시 써야 한다. 성립 조건: `stock_meta` 안에 정의가 다른 1W 열 두 개(화면에 쓰이지 않는 기존 열, 필터가 읽는 새 열)가 함께 있는 것을 받아들일 때. 필터와 화면이 같은 값을 쓰는지는 AC-DFR-011의 대조 ④(스크린 필터만 되돌리면 RED)로 확인한다. 열을 하나로 두고 싶다면 (ii)를 고르되 위 표의 ②③ 픽스처 변경을 함께 승인한다. (i)을 고르면 `backend/tests/test_minervini_template.py` 픽스처의 열 추가를 함께 승인한다. D3=keep이면 어느 쪽이든 이전 값용 응답 필드를 하나 더한다.
- 어느 쪽이든 바뀌는 기존 테스트 파일은 §E 결정 종속 표와 범위 점검에 미리 넣었고, 그 밖의 기존 테스트 수정은 0이다(§A.3).

### D4 — 잔존 행 정리 실행과 적재 코드 [NEEDS CLARIFICATION]

- D4a 질문: 정리 스크립트를 운영 DB에 실행할까?
  - 선택지: **실행**(dry-run 결과 검토 후) / **두기**(1W·격자에 영향 없음이 확인됨) / **나중에**.
  - **작업자 권장: 스크립트만 제공하고 실행은 사용자가 dry-run 결과를 본 뒤 결정**. 근거: 잔존 행은 화면 결함을 만들지 않았다(research.md §2.3). 19행은 그 종목의 마지막 실제 주봉이라 지우면 과거 이력 일부가 사라진다.
  - 실행 절차(사용자가 고를 때): ① 업데이트가 돌고 있지 않음을 확인(`/api/db/status`). ② `python scripts/weekly_sparse_rows.py detect --db <주봉 DB>`로 목록 확인. ③ `cleanup --db <주봉 DB>`(dry-run)로 지울 행 수 확인 — 현재 기대값 19행 19종목. ④ `cleanup --db <주봉 DB> --apply`: 스크립트가 같은 폴더에 시각이 붙은 백업을 먼저 쓰고 삭제. ⑤ 다시 `cleanup`(dry-run) → 0행. ⑥ 되돌리기: 백업 파일로 DB 파일 교체.
- D4b 질문: 적재 코드가 원장에서 빠진 종목의 행을 정리하도록 바꿀까?
  - 선택지: **(a) 바꾸지 않음** / **(b) 바꿈**.
  - **작업자 권장: (a)**. (b)를 고르면 `my_chart/db/weekly.py`와 `tests/test_weekly_supersede.py`(REQ-SGR-010 supersede 규칙)에 영향이 있고 이 SPEC을 개정해야 한다. 적재 영향: (b)는 업데이트할 때마다 원장에서 빠진 종목의 행을 지우게 되며, 지금 supersede(`_supersede_same_iso_week_rows`)가 이번 실행에서 쓴 종목의 같은 ISO 주 행만 지우는 범위를 넓히는 일이다. 되돌리기: `git revert`는 코드만 되돌린다. 이미 지워진 행은 돌아오지 않으므로 (b)를 적용하기 전 주봉 DB 백업이 필요하다.

### D5 — 업데이트 후 재조회 범위 [NEEDS CLARIFICATION]

- 선택지: **A. 테마 외 전부** / **B. 공용 캐시 화면만**(MarketContext와 `useQuery` 패널, 그리고 이미 연결된 섹터 순위·RRG·Bump) / **C. 안내 띠만**(자동 재조회 없음, "지금 갱신"을 누르면 A 범위). 어느 선택지든 테마 탭의 DB 업데이트 시각 재조회(D6 채택 시, REQ-008)는 재조회 범위 밖의 메타데이터 읽기로 신호 때 한 번 일어난다(C 포함).
- **작업자 권장: A**. 근거: 카드 원문이 "업데이트 완료 시 전 패널을 다시 조회"를 요구하고, 관측된 증상(Stage 2 수 282→348)이 B 범위 밖인 `MarketOverview`의 탑재 시 1회 조회에서 나온다(research.md §4.3). 성립 조건: 업데이트가 하루 한 번 안팎이라 재조회 폭주 비용이 작을 때.
- **하위 결정 D5-셀 — 차트 셀**: 차트 그리드 셀은 생성 시 한 번 차트 데이터를 읽는다(`ChartCell.tsx:213`). 셀은 종목 코드를 키로 쓰므로(`ChartGrid.tsx:366`) 스크린을 다시 돌려도 같은 종목의 셀은 다시 탑재되지 않을 가능성이 높다 — **추정**, 실행 확인 안 함.
  - 선택지: **(a) 보이는 셀만** 재조회 / **(b) 탑재된 셀 전부** 재조회 / **(c) 범위 밖**(셀은 다음 탑재 때까지 옛 차트).
  - **작업자 권장: (a)**. 근거: 셀 수가 많으면 (b)는 B1의 폭주를 만들고, (c)는 차트와 표의 기준일이 어긋난다. 성립 조건: 보이는 셀 판정 비용을 run 단계가 감당할 수 있을 때. 어려우면 (c)가 차선이다. D5=B·C에서는 (c)와 같다.
- A일 때 범위 표(B는 ✱ 표시만):

| 화면 | 현재 방식 | 조치 |
|------|-----------|------|
| 시장 개요 지수·폭·미니 히트맵 ✱ | `MarketContext` 1시간 TTL, `refresh()` 있음(`fetchMarketOverview`·`fetchSectorRanking`) | 신호에 `refresh()` |
| 시장 개요 Stage 2 수 | `MarketOverview.tsx:29-33` 탑재 시 1회 | 신호에 재조회 |
| 트리맵 | `TreemapHeatmap.tsx:169-182` 기간 변경 시만 | 신호에 재조회(트리맵 뷰가 탑재된 경우) |
| 섹터 순위 ✱ | `SectorAnalysis.tsx:100-110` 이미 `refreshTick`↔`refreshRanking` 연결 | M2에서 신호→`refreshAll`이면 무변경. 시장 개요의 `refresh()`와 겹쳐 두 번 조회하지 않게 한다 |
| 섹터 상세·버블·종목 탐색 ✱ | `useQuery`(QueryCache 1시간) | `refreshAll()` 경로 재사용. 비활성 하위 탭은 다음 활성화 때 조회 |
| RRG·Bump ✱ | 이미 `useRefreshTick` | 무변경 |
| 차트 그리드 단계 표시 | `ChartGrid.tsx:100-112` 1회 | 신호에 재조회 |
| 차트 셀 | `ChartCell.tsx:213` 생성 시 | 하위 결정 D5-셀 |
| 스크린 결과 | `ScreenContext.tsx` 적용 시만 | 마지막 적용 필터로 재실행(적용 전이면 안 함) |
| 종목 원장 캐시 | `useStockMaster.ts` 모듈 캐시(`StockSearchBox`가 소비) | 캐시 초기화(파일 주석이 이 지점을 예고) |
| 상태 표시줄 기준일 | `StatusBar.tsx:11-15` 탑재 시 1회 | 신호에 재조회 |
| DB 업데이트 버튼 기준일 | `DbUpdateButton.tsx:16-22` 이미 완료 시 재조회 | 종결 상태 기반으로만 바꿈(M1, 모든 선택지 공통) |
| 백엔드 종목 분석 캐시 | `analysis_service.py` TTLCache 300초 | 성공 종결 직전 비움(REQ-005) |
| 테마 탭 | localStorage 수동 | **범위 밖**(REQ-006) |

### D6 — 테마 오래됨 표시 [NEEDS CLARIFICATION]

- 질문: 오래됨을 어떤 모양으로 보이고, 언제 "오래됨"으로 볼까? (기준 시각·출처 문구 자체는 REQ-007로 결정 없이 진행한다. 수집 시각 문구는 이미 있고 형식만 바뀐다.)
- 선택지: **문구**("3시간 전" 같은 경과 시간 추가) / **색 배지**(신선·오래됨 두 색) / **문구 + 조건부 오래됨 배지**.
- 오래됨 판정 규칙 후보: (i) DB 마지막 업데이트(`last_updated`)가 테마 데이터 기준 시각보다 늦음 / (ii) 저장 후 N시간 경과 / (iii) 둘 다.
- **작업자 권장: 문구 + 조건부 배지, 규칙 (i)**. 근거: 시간 경과만으로는 DB와 어긋났는지 알 수 없고, 카드가 요구한 것은 "DB 업데이트 뒤 옛 데이터"의 식별이다. 성립 조건: `last_updated`를 테마 탭에서 읽을 수 있을 때(읽기 실패 시 배지 없이 문구만, REQ-008).
- 어느 선택지든 REQ-008이 함께 정하는 것: 비교는 시점으로 한다(`last_updated`는 시간대 없는 서버 지역 시각 `2026-12-01T16:05:02.746149`이고 테마 수집 시각은 `+00:00` 오프셋을 달고 있어 문자열 비교는 틀린다). 테마 탭은 숨은 채 탑재돼 있으므로 데이터 갱신 신호를 받으면 DB 업데이트 시각을 한 번 다시 읽고 재판정한다(테마 조회 없음). 이 재조회 1회가 AC-DFR-003의 `fetchLastUpdated` 기대값에 들어가며, D5 값과 무관하다(D5=C에서도 신호 때 1회, AC-DFR-003 "D5=C 계수"). 비교하는 테마 시각은 수집 시각 `metadata.collected_at`이다 — 캐시 저장 시각 `saved_at`은 업데이트 전에 수집된 데이터를 업데이트 뒤에 저장한 경우 신선하다고 잘못 판정한다. 소수 6자리 시간대 없는 `last_updated`는 테마 탭이 밀리초까지 잘라 지역 시각으로 읽고, 파싱 실패는 읽기 실패와 같이 다룬다(REQ-008, AC-DFR-009 (f)~(h)).

## §H 교차 참조

- `spec.md` §3 요구사항, §3.7 화면 요소 대응
- `acceptance.md` 인수 기준과 범위 점검
- `research.md` 조사 명령·출력·코드 위치
- `plan-audit.md` 1·2·3회차 감사(0.1.1·0.1.2·0.1.3 개정의 근거)
- SPEC-SECTOR-GRID-001(격자·REQ-SGR-010), SPEC-SECTOR-UX-001(적재 계층·TTL), SPEC-NAVER-THEME-003(REQ-NT3-015/016), SPEC-DAILY-INDEX-001(`index_prices`), SPEC-SECTOR-AGGREGATION-001(섹터 골든), SPEC-TEST-HERMETIC-001(밀폐 테스트)
