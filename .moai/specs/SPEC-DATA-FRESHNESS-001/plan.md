# SPEC-DATA-FRESHNESS-001 실행 계획

> 요구사항 원문은 `spec.md` §3, 검증은 `acceptance.md`, 조사 근거는 `research.md`. 이 계획은 plan 단계 산출물이며 코드를 바꾸지 않았다.
>
> **읽는 순서**: 결정 6건(D1~D6)과 하위 결정(D3b·D4a·D4b·D5-셀)은 2026-12-02 사용자가 모두 확정했다. 결정 기록은 §G에 있고, 사람이 다시 볼 부분은 그 기록과 §F2(카드 t38 선병합)다. 기계적인 마일스톤(§E)과 파일 목록은 그 뒤에 둔다. run 단계는 §F2의 선행 조건(t38이 들어간 main 받기)을 지킨 뒤 M0부터 시작한다.

## §A 맥락

### A.1 목표

1. DB 업데이트가 성공으로 끝나면 테마 탭을 뺀 모든 화면이 새로고침 없이 새 기준일을 보인다(F02, D5=A).
2. 업데이트 실패가 화면에 정확히 보인다(현재는 오류 문구가 브라우저까지 오지 않는다, `backend/schemas/db.py:8-15`).
3. 테마 탭은 수동 갱신을 유지하면서 데이터의 기준 시각·출처(캐시 여부)·경과 시간을 보이고, DB보다 오래된 데이터에는 배지를 단다(D6).
4. 종목 단위 1W는 일봉 t−5 세션 정의(`trading_days_5`) 하나로 모이고(D1=A), 섹터 단위 1W는 규칙을 그대로 둔 채 다른 라벨로 구분된다(D2=label). 모든 1W 값은 정의와 구간이 드러난다(F01=F08).
5. 주봉 DB의 잔존 행(F12)을 찾고 정리하는 스크립트를 제공한다. 운영 DB 실행은 이 SPEC에 들지 않는다(D4a).

### A.2 Tier 판단 — M

- 파일 수: 확정 목록 52항목(파일 51개와 `frontend/src/types/*.ts` 묶음 1개, `CHANGELOG.md` 포함)과 새 테스트 8개(§E 예상 변경 파일). 같은 저장소의 형제 SPEC(SPEC-PRICE-BADGES-001)이 약 17개 파일·6 마일스톤으로 Tier M이었다. 이 SPEC은 파일 수가 그보다 많지만 대부분이 응답 필드 추가와 툴팁 표시라는 같은 모양의 변경이다.
- 세 하위 문제(재조회·테마 표시·1W 정의)가 서로 독립적이다. 결정 확정(2026-12-02)으로 변경량이 정해졌다.
- REQ 16개, AC 16개로 Tier M 상한(각 16) 안이다. 형제 관례대로 research.md를 함께 둔다.
- 화면이 여럿이지만 새 하위 시스템을 만들지 않으므로 Tier L(design.md)은 과하다.

### A.3 PRESERVE (바꾸지 않는 것)

| 대상 | 이유 |
|------|------|
| `my_chart/db/weekly.py`, `my_chart/price.py` | 잔존 행은 적재 결함이 아니고 1W에 영향이 없다(research.md §2). D4b=(a)로 확정되어 적재 코드는 바꾸지 않는다 |
| `my_chart/analysis/weekly_grid.py` | 격자 규칙 CG-1~3과 `GRID_VERSION`. 잔존 날짜는 이미 대표 날짜가 아니다 |
| `my_chart/analysis/sector_metrics.py` | D2=label로 확정. 섹터 1W 규칙 `anchor(t,7)`과 그 계산은 바꾸지 않는다. 섹터 1W 구간의 시작일은 이 파일이 이미 돌려주는 앵커 날짜(`_anchor_returns`의 `anchor_dates`, `sector_metrics.py:268-290`, `anchor_date=anchor_dates.get("1w")` `:524,529`)를 응답을 만드는 서비스·스키마 쪽에서 싣는다 |
| `my_chart/analysis/market_breadth.py` | 시장 폭 상승·하락 수는 1W 표면이 아니다(research.md §3.2) |
| `backend/services/naver_theme_v2/*`, `backend/services/naver_theme/*` | 카드 t38 영역. 테마 수집 경로와 `collected_at` 생성 형식은 이 SPEC 범위 밖 |
| `ThemeAnalysis.tsx`의 캐시 키·`CACHE_VERSION='v2'`·수동 🔄 동작 | REQ-NT3-015/016. 표시 요소만 바꾼다 |
| `UpdateProgress`의 기존 필드 5개 | 추가만 한다(REQ-DFR-002) |
| 기존 테스트 파일 | 수정 0. **예외는 D3b=(i)로 승인된 두 파일뿐**: `tests/test_screen_service.py`의 SQL 문자열 단언 1건(새 열 이름)과 `backend/tests/test_minervini_template.py`의 픽스처 함수 `_create_full_meta_db` 1개(새 열 추가)(§G D3b, research.md §3.7). 그 밖에 기대값을 바꿔야 하는 경우가 나오면 blocker로 보고하고 SPEC 개정 후 진행 |
| 운영 DB `Output/stock_data_{weekly,daily}.db` | run 단계 검증에서 쓰기 금지. 읽기는 `mode=ro`로만 |

## §B 알려진 위험

| 번호 | 위험 | 대응 |
|------|------|------|
| B1 | 재조회 폭주: 신호 하나에 탭 7개 안팎이 동시에 조회한다. 차트 그리드의 셀이 많으면 `fetchChartData`가 셀 수만큼 다시 불린다(`ChartCell.tsx:213`) | D5-셀=(a)로 보이는 셀만 다시 조회한다(REQ-016, 한 페이지 최대 9셀). AC-DFR-003이 화면·호출 지점별 중복 0을, AC-DFR-006이 셀 계수를 고정 |
| B2 | 숨은 탭도 탑재되어 있어(`AppContent.tsx:65-93`) 화면에 없는 탭이 조회한다 | 숨은 탭의 화면 단위 재조회는 허용하되 화면당 1회로 제한. 비활성 하위 탭(`useQuery`의 `enabled=false`)은 조회하지 않고 다음 활성화 때 새 응답을 받는다. 차트 셀은 보일 때까지 미룬다(REQ-016) |
| B3 | 스크린 재실행이 사용자가 보던 결과 순서·선택을 바꾼다 | 마지막 적용 필터 재사용, 적용 전이면 재실행 안 함(REQ-DFR-004) |
| B4 | D1=A로 종목 단위 1W 값이 바뀌어 기존 값 단언과 부딪친다 | plan 단계에서 측정 완료: 키를 언급하는 값 단언 1건(`tests/test_consumer_dates.py:534`, research.md §3.7). D3b=(i)는 기존 `stock_meta.chg_1w`를 그대로 두므로 이 단언은 바뀌지 않고, 바뀌는 것은 §A.3의 승인된 두 파일뿐이다 |
| B5 | 지수 1W(시장 개요)는 일봉 지수 행이 필요하다. 운영 일봉 DB에 `index_prices` 테이블이 아직 없다(관측, research.md §3.5) | 테이블이 없거나 그 지수의 행이 없으면 결측으로 표시하고 0으로 채우지 않는다(REQ-DFR-011). 다음 DB 업데이트 뒤 채워지는지는 미검증 |
| B6 | 진행 스트림이 완료 직후 닫히면 마지막 프레임을 놓칠 수 있다 | 종결 상태를 스트림 프레임과 별도로 다시 확인하는 경로(상태 조회)를 run 단계가 설계. AC-DFR-002의 "상태 확인 불가" 분기가 이를 고정 |
| B7 | 프론트 테스트를 저장소 루트에서 돌리면 워크트리 테스트까지 모은다(프로젝트 교훈) | `npm --prefix frontend run test`만 쓴다 |
| B8 | pytest가 lifespan을 돌리면 실제 `~/.goose-harness`를 건드린다(프로젝트 교훈) | `HOME`·`AI_REPORT_GOOSE_HARNESS_DIR`을 임시 디렉터리로 격리한 한 번의 호출 |
| B9 | 카드 t38과 같은 파일(`StockExplorer.tsx`·`StockTable.tsx`·`global.css`)을 고친다 | t38을 먼저 병합하고 이 카드가 그 main을 받은 뒤 run한다(§F2) |
| B10 | 데이터 갱신 신호를 기존 `refreshTick`으로 내면 M1 단계에서 의도하지 않은 자동 재조회가 생긴다(`DataLoadContext.tsx:33,357`, `SectorAnalysis.tsx:100-110`, `BumpChart.tsx:83-86`, `RRGChart.tsx:151-185`) | M1은 조회를 일으키지 않는 전용 신호만 만든다. 신호를 `refreshAll`/`refreshTick`에 잇는 일은 M2. AC-DFR-001이 "M1 상태에서 추가 조회 0"을 단언 |
| B11 | t38 병합으로 기준 커밋이 `96fedf0`에서 바뀌면 `96fedf0` 기준 diff(범위 점검·기준선·RED 선행 확인)가 t38 변경까지 이 SPEC의 변경으로 센다. run 도중 main을 다시 받을 때 기준을 새 병합 HEAD로 옮기면 이 카드의 앞선 변경이 기준 안으로 들어간다 | 기준을 둘로 나눈다. `BASE`(§F2 ①에서 main을 처음 받은 직후, 이 카드 변경 전의 HEAD)는 §E.2 첫 줄에 한 번 기록하고 기준선 캡처와 AC-016 값 비교에만 쓴다. "이 카드가 바꿨는가"는 모두 `main...HEAD`(마지막으로 받은 main과의 병합 지점부터)로 잰다 |

## §C 사전 점검 (run 단계 첫 명령)

§F2 선행 조건 ①(t38이 들어간 main을 처음 받기)을 마친 직후, 이 카드의 변경을 커밋하기 전에 한 번 돈다. 첫 명령의 출력이 `BASE`이며 다시 기록하지 않는다.

```bash
git -C /Users/byunjungwon/orca/workspaces/my_chart/t37 rev-parse HEAD
git -C /Users/byunjungwon/orca/workspaces/my_chart/t37 branch --show-current
git -C /Users/byunjungwon/orca/workspaces/my_chart/t37 log --oneline -1 --grep=SPEC-THEME-TAGS-001 HEAD
git -C /Users/byunjungwon/orca/workspaces/my_chart/t37 diff --stat main -- backend my_chart frontend/src scripts tests
git -C /Users/byunjungwon/orca/workspaces/my_chart/t37 diff --name-only main...HEAD -- backend my_chart frontend/src scripts tests
ls /Users/byunjungwon/orca/workspaces/my_chart/t37/tests/fixtures/frozen/
npm --prefix /Users/byunjungwon/orca/workspaces/my_chart/t37/frontend run typecheck 2>&1 | tail -5
```

세 번째 명령이 비어 있으면 t38이 아직 병합되지 않은 것이고, 네 번째나 다섯 번째 명령의 출력이 비어 있지 않으면 애플리케이션 파일이 main과 다르거나 이 카드의 변경이 이미 있는 것이므로, 어느 쪽이든 M0 전에 멈추고 보고한다. 다섯 번째 명령(`main...HEAD`)은 이후 범위 점검이 쓰는 기준과 같은 형태다.

## §D 1W 정의 비교 (D1 결정 근거)

운영 DB 실측. "현재 저장 `CHG_1W`" 행의 ≥10% 수치는 두 종류다. **저장 값**은 주봉 DB의 `CHG_1W` 열을 그대로 센 것이고, **재구성 값**은 같은 정의(`my_chart/price.py:154-156` `pct_change(1)`, 최신 행 ÷ 직전 행)를 일봉 종가에 적용해 다시 계산한 것이다. 11-30 주봉 행은 이미 12-01 행으로 대체되어 DB에 없으므로 월요일 칸은 재구성 값뿐이다(`evidence/n3_stored_chg1w.txt`). 확정된 정의(A)의 창은 **t−5 세션**(시장 거래일 달력에서 기준일보다 5세션 앞선 날의 일봉 종가 대비, 수익 구간 5개) 하나다(`spec.md` §1.4, REQ-DFR-011). 월·화 모두 같은 정의로 다시 쟀다(`evidence/f01_1w_window_t5.txt`). 이전 측정 파일(`evidence/f01_1w_definitions.txt`)은 월요일을 t−4로 잰 값(791)이 섞여 있어 정정 기록으로 남긴다.

| 정의 | 식 | 기준일 12-01(화) 창 | 12-01 ≥10% | 기준일 11-30(월) 창 | 11-30 ≥10% | 지연 |
|------|----|--------------------|-----------|---------------------|-----------|------|
| 현재 저장 `CHG_1W` (`weekly_bar`) | 최신 주봉 종가 / 직전 주봉 종가 − 1 | 11-27 → 12-01 (2거래일) | 저장 값 **230** (일봉 재구성 244) | 11-27 → 11-30 (1거래일) | 재구성 값만 있음: 139. 1D ≥10% 집합과 같으나, 재구성이 곧 1D 계산이므로 정의상 같다(관측된 저장 값 아님) | 없음 |
| **A. 일봉 t−5 세션 (`trading_days_5`, 확정)** | 일봉 종가(t) / 일봉 종가(t−5 세션) − 1 | 11-24 → 12-01 | 839 | 11-23 → 11-30 | 967, 1D 집합(139)과 다름 | 없음 |
| B. 완성 주봉 (`completed_week`, 채택 안 함) | 마지막 완성 주봉 / 그 전 완성 주봉 − 1 | 11-20 → 11-27 | 미측정 | 11-20 → 11-27 | 미측정 | 최대 1주 |
| 섹터 `anchor(t,7)` (`anchor_7d`, 섹터에 유지) | 종가(t) / 종가(t−7일 이하 최신 history 바) − 1 | 11-20 → 12-01 | 813 | 11-20 → 11-30 | 미측정 | 없음 |

계산 예(A, 시장 거래일 달력 = 일봉 DB 날짜 중 행 수가 최근 120개 날짜 중앙값 2542.5의 절반 이상인 날, 최근 120개 날짜에 희소 날짜 없음):

- 기준일 2026-11-30(월): 달력 `…11-20, 11-23, 11-24, 11-25, 11-26, 11-27, 11-30` → t−5 세션 = **11-23**. 종목 2537개, t−5 세션 행이 없는 종목 0.
- 기준일 2026-12-01(화): 달력 `…11-24, 11-25, 11-26, 11-27, 11-30, 12-01` → t−5 세션 = **11-24**. 종목 2537개, t−5 세션 행이 없는 종목 0.
- 저장 값 230과 재구성 값 244의 차이: 12-01 종목 2537개 중 476개에서 저장 `CHG_1W`가 일봉 2일 비율과 다르다(저장 값에서만 ≥10%인 종목 4, 재구성 값에서만 18). 주봉 종가 자체가 일봉 종가와 다른 종목이 있기 때문이다(research.md §3.4). 월요일=1D라는 결론은 이 차이와 무관하게 정의에서 나온다.

A는 기간 길이를 늘 같게 유지하고 월요일 문제를 정의 자체로 없앤다. 섹터 정의는 이미 부분 주를 피하지만 창 길이가 요일마다 6~9거래일로 변하므로, 종목 단위와 다른 라벨로 구분한다(D2=label).

## §E 마일스톤

순서는 되돌리기 어려운 결정(응답 필드 추가·사용자 흐름)부터, 기계적 작업(스크립트·문서)은 뒤로 둔다. §F2 선행 조건 다음, M0은 어떤 코드 변경보다 먼저다(HARD).

### 착수 조건

모든 결정이 확정되어(2026-12-02, §G) 결정 때문에 착수를 막는 마일스톤은 없다.

| 마일스톤 | 근거 결정(확정값) | 착수 조건 |
|----------|-------------------|-----------|
| 선행 | — | t38이 main에 병합된 뒤 이 브랜치가 main을 받는다(§F2) |
| M0 | — | 선행 조건 완료, `BASE` 기록 |
| M1 | — | M0 커밋 뒤 |
| M2 | D5=A, D5-셀=(a) | M1 뒤 |
| M3 | D6=문구 + 조건부 배지, 규칙 (i) | M1 뒤(REQ-008의 신호 구독은 M1 신호를 쓴다) |
| M4 | D1=A, D2=label, D3=drop, D3b=(i) | M0 뒤 |
| M5 | D4a=스크립트만, D4b=(a) | 언제든(독립) |
| M6 | — | 마지막 |

### M0 — 기준선 캡처 (HARD, 첫 단계)

- 새 파일 `scripts/spec_checks/capture_data_freshness_baseline.py`를 먼저 단독 커밋하고, 애플리케이션 파일이 `BASE`와 같은 상태에서 실행한다.
- 픽스처: `tests/fixtures/frozen/aggregation-2026-08-11/`(registry·daily·weekly). 운영 경로 차단 단언은 `scripts/spec_checks/capture_value_leaders_baseline.py`와 같은 방식을 재사용한다.
- 캡처 대상: 1W 값을 내보내는 응답 전부(`/api/stage/overview` all/kospi/kosdaq, 스크린 결과, 시장 개요, 섹터 순위(미니 히트맵 공용), 트리맵 1w, 종목 버블 1w, 섹터 상세·섹터 버블 1w, Bump 이력).
- 기존 테스트 영향 목록은 plan 단계에서 이미 측정했다(`evidence/d1_test_impact.txt`, research.md §3.7). M0은 같은 스크립트를 다시 돌려 숫자가 같은지만 §E.2에 적는다.

### M1 — 업데이트 종결 상태와 전용 신호 (REQ-DFR-001, 002)

- 백엔드: 진행 상태 응답에 종결 상태(성공/실패)와 오류 문구 필드를 추가한다. 상태 저장소에는 이미 `done`·`error`가 있다(`backend/services/progress_store.py`).
- 프론트: 진행률 100% 추정 대신 종결 상태로 완료를 판정하고, 성공 시 **전용 데이터 갱신 신호**(예: 새 카운터 `dataVersion`)를 한 번 올린다. 이 신호는 M1 단계에서는 어떤 `useQuery`·effect의 의존성에도 넣지 않고, `refreshTick`·`refreshAll`·캐시를 건드리지 않는다. 실패 시 백엔드 문구를, 종결 없이 스트림이 닫히면 "상태 확인 불가"를 표시한다.
- 업데이트 버튼이 완료 뒤 자기 기준일을 다시 읽는 기존 동작(`DbUpdateButton.tsx:16-22`)은 판정 기준만 종결 상태로 바꾸고 유지한다.

### M2 — 재조회 연결 (REQ-DFR-003, 004, 005, 016) — D5=A, D5-셀=(a)

- M1의 전용 신호를 §G D5 표의 범위(테마 탭을 뺀 전부)에 잇는다. `useQuery` 패널은 신호 → `refreshAll()`(캐시 비움 + `refreshTick` 증가) 경로를 재사용하고, `refreshTick`을 이미 구독하는 화면(섹터 순위·RRG·Bump)은 그대로 둔다. 그 밖의 화면(시장 개요 Stage 2 수, 트리맵, 차트 그리드 단계, 상태 표시줄, 스크린, 종목 원장)은 신호에 직접 반응한다. 같은 화면이 두 경로로 두 번 조회하지 않게 한다(AC-DFR-003).
- 차트 셀(REQ-016): "신호 때문에 생긴 조회"만 다룬다. 신호 시점에 보이는 셀(차트 그리드 탭이 활성이고 현재 페이지에 속한 셀, `useChartGrid.ts:21`, `ChartGrid.tsx:339-340`, 셀 키 `key={stock.code}` `:366`)은 신호 때 한 번 다시 조회한다. 차트 그리드 탭이 숨어 셀이 탑재만 된 경우(`AppContent.tsx` 탭은 `display`만 바꿈)는 신호 때 조회하지 않고 탭이 다시 보일 때 한 번 조회하며, 같은 신호로 다시 조회하지 않는다. 다른 페이지의 셀은 탑재돼 있지 않으므로 신호가 조회하지 않는다. 셀이 탑재·재탑재될 때의 기존 조회(`ChartCell.tsx:213`, 의존성 `:281`, `api/chart.ts` 캐시 없음)는 그대로 두고 막지 않는다 — 탑재 간 캐시는 만들지 않는다. 그래서 신호 뒤 페이지를 다녀온 셀의 누계는 2다(AC-DFR-006).
- 백엔드 분석 캐시(`backend/services/analysis_service.py`의 TTLCache)를 성공 종결 직전에 비운다(REQ-005, 업데이트 흐름은 `backend/services/db_service.py`).

### M3 — 테마 기준 시각·출처, 경과 시간과 오래됨 (REQ-DFR-006, 007, 008)

- REQ-007: 툴바의 기존 문구(`ThemeAnalysis.tsx:239-242`, 수집 시각 UTC ISO 원문)를 지역 시간 형식으로 바꾸고, 캐시에서 읽은 경우 저장 시각(`saved_at`)과 캐시 표시를 더한다. 캐시 읽기 경로(`ThemeAnalysis.tsx:96-103`)가 출처를 화면 상태로 넘겨야 한다.
- REQ-008(D6 확정): 수집 시각부터의 경과 시간 문구("N분 전"·"N시간 전"·"N일 전")를 더하고, DB 마지막 업데이트 시각(`/api/db/last-updated`의 `last_updated`)이 수집 시각보다 늦으면 오래됨 배지를 단다(규칙 (i)). 비교는 문자열이 아니라 시점으로 한다(`last_updated`는 시간대 없는 서버 지역 시각, 테마 수집 시각은 UTC 오프셋 포함). 테마 탭은 숨은 채 탑재돼 있으므로 데이터 갱신 신호를 받으면 `fetchLastUpdated`를 한 번 다시 부르고 재판정한다(테마 조회 0, AC-DFR-003·009). 이 재조회는 화면 데이터가 아닌 메타데이터 읽기라 D5 재조회 범위 밖으로 센다(AC-DFR-003 `fetchLastUpdated` 행). 비교하는 테마 시각과 경과 시간의 출발점은 `metadata.collected_at`이고 `saved_at`은 쓰지 않는다. `last_updated`(`2026-12-01T16:05:02.746149`)는 API 값을 바꾸지 않고(상태 표시줄이 원문을 보임, `StatusBar.tsx:28`) 테마 탭에서 정규화한다: 형식 `YYYY-MM-DDTHH:MM:SS[.f{1,6}]`를 확인하고 소수를 밀리초까지 자른 뒤 지역 시각으로 해석한다. 형식이 맞지 않거나 결과가 유효한 시점이 아니면 읽기 실패와 같이 처리한다(배지 없음, 예외 없음). 수집 시각이 파싱되지 않으면 경과 시간 문구와 배지를 모두 내지 않는다.
- REQ-006: 데이터 갱신 신호가 테마 조회·캐시에 아무 영향이 없음을 테스트로 고정.

### M4 — 1W 정의 (REQ-DFR-009~013) — D1=A, D2=label, D3=drop, D3b=(i)

- REQ-009: 1W를 내보내는 응답에 정의 식별자와 구간 날짜를 추가하고, `spec.md` §3.7의 모든 1W 표면에 툴팁으로 보인다. 응답 수준(루트) 필드로 두면 컨테이너(`StockExplorer`, `MarketOverview`, `BubbleChart`, `SectorAnalysis`, `FilterBar`)가 자식에게 넘겨야 한다(컨테이너 렌더 규칙의 대상).
- REQ-010·011: 종목 단위 1W 계산을 백엔드 한 곳(새 모듈 `my_chart/analysis/period_returns.py`)으로 모으고 §G D1 표의 표면이 그것을 쓴다. 기준일은 일봉 DB 시장 거래일 달력의 마지막 날짜다(`spec.md` §1.4). `stock_meta`에 새 열(예: `chg_1w_t5`)을 두고(`backend/services/meta_service.py`) 스크린 필터가 새 열로 거른다(`backend/services/screen_service.py:100-102`). 기존 `stock_meta.chg_1w`는 주봉 정규 대표 바 값으로 남되 어떤 화면·필터도 읽지 않는다. 화면 응답의 1W 필드는 이름을 유지하고 새 정의의 값을 싣는다. 지수 1W는 일봉 지수 행이 없으면 결측이다(B5).
- REQ-012: 섹터 단위 1W는 `anchor(t,7)` 값을 그대로 두고 라벨(예: "섹터 1W(7일 기준)")과 구간 날짜만 더한다. 구간 시작일은 `sector_metrics.py`가 이미 돌려주는 앵커 날짜를 싣는다(§A.3).
- REQ-013: 이전 정의(`weekly_bar`) 값은 어느 화면에도 내보내지 않는다.

### M5 — 잔존 행 스크립트 (REQ-DFR-014, 015)

- 새 파일 `scripts/weekly_sparse_rows.py`, 하위 명령 `detect`(읽기 전용)·`cleanup`(기본 dry-run, `--apply`일 때만 쓰기, 쓰기 전 백업, 멱등).
- 판정 조건은 `spec.md` §1.4 그대로이며 `weekly_grid`의 대표 날짜·임계값을 재사용한다(같은 판단을 두 번 구현하지 않음). 조건 ①의 대표 날짜는 CG-1 후보 전체, 즉 격자 날짜(`WeeklyGrid.dates`)와 CG-3 배제 날짜(`WeeklyGrid.exclusions`)를 합친 집합이다. 격자 날짜만 쓰면 주 전체가 희소한 주의 유일 행이 잔존 행으로 잡혀 판정이 달라진다(`evidence/o1_sparse_only_week.txt`). 운영 DB는 CG-3 배제가 0개라 두 방식 모두 19행이다(research.md §2.3·§2.4).
- 테스트는 픽스처 사본에 잔존 행과 변별 대조군(②·④ 고립)을 주입해서만 돈다. 운영 DB 실행은 이 SPEC에 들지 않는다(D4a). 사용자가 나중에 실행할 때의 절차는 §G D4에 남긴다.

### M6 — 마무리

- 실데이터 읽기 전용 확인 스크립트 `scripts/spec_checks/check_data_freshness_live.py`(운영 DB `mode=ro`, 쓰기 0).
- `CHANGELOG.md` `[Unreleased]` 항목.
- 범위 점검(acceptance.md §범위 점검).

### 예상 변경 파일

이 절의 확정 파일 표와 새 테스트 표는 `acceptance.md` 범위 점검(표·정규식)과 같은 집합이다. 한쪽을 바꾸면 다른 쪽도 바꾼다. "v0.1.3 대비" 칸: **유지** = v0.1.3의 결정 무관 표에 있던 파일, **확정 편입** = v0.1.3의 결정 종속 표에서 고른 값의 행으로 있던 파일, **추가** = v0.1.3에 없던 파일(이번 개정에서는 0개). 지운 파일은 표 아래 "v0.1.3에서 지운 행"에 따로 적었다.

확정 파일:

| 파일 | 마일스톤 | 내용 | v0.1.3 대비 |
|------|----------|------|-------------|
| `scripts/spec_checks/capture_data_freshness_baseline.py` (새) | M0 | 기준선 캡처 | 유지 |
| `backend/schemas/db.py` | M1 | 종결 상태·오류 문구 필드 추가 | 유지 |
| `backend/routers/db.py` | M1 | 스트림이 종결 상태를 담음 | 유지 |
| `frontend/src/types/chart.ts` | M1 | `UpdateProgress` 타입 확장 | 유지 |
| `frontend/src/hooks/useDbUpdate.ts` | M1 | 종결 판정·전용 신호 발생 | 유지 |
| `frontend/src/components/FilterBar/DbUpdateButton.tsx` | M1 | 오류·상태 확인 불가 표시 | 유지 |
| `frontend/src/contexts/DataLoadContext.tsx` | M1·M2 | 전용 신호(예: `dataVersion`) 보관(M1), 신호 → `refreshAll` 연결(M2) | 유지(D5=A 행을 이 행에 합침) |
| `frontend/src/contexts/MarketContext.tsx` | M2·M4 | 신호에 `refresh()`(M2), 응답 수준 1W 정의·구간 필드 전달(M4) | 유지(D5=A 행을 이 행에 합침) |
| `frontend/src/components/MarketOverview/MarketOverview.tsx` | M2·M4 | Stage 2 수 재조회(M2), 1W 필드 전달(M4) | 유지(D5=A 행을 이 행에 합침) |
| `frontend/src/components/MarketOverview/TreemapHeatmap.tsx` | M2·M4 | 트리맵 뷰 탑재 시 재조회(M2), 1W 툴팁(M4) | 유지(D5=A 행을 이 행에 합침) |
| `frontend/src/components/SectorAnalysis/SectorAnalysis.tsx` | M2·M4 | 재조회 경로 확인(이미 연결돼 있으면 무변경), 1W 필드 전달 | 유지(D5=A 행을 이 행에 합침) |
| `frontend/src/components/StockExplorer/StockExplorer.tsx` | M2·M4 | stage `useQuery`는 `refreshAll` 경로로 다시 조회(무변경이 목표), 1W 정의·구간 prop을 `StockTable`에 전달 | 유지(D5=A 행을 이 행에 합침) |
| `frontend/src/components/ChartGrid/ChartGrid.tsx` | M2 | 단계 표시 재조회, 보이는 셀 판정 전달 | 확정 편입(D5=A) |
| `frontend/src/components/ChartGrid/ChartCell.tsx` | M2 | 보이는 셀만 신호 때 재조회, 탭이 숨어 탑재만 된 셀은 다시 보일 때 1회, 탑재 조회는 그대로(REQ-016) | 확정 편입(D5-셀=(a)) |
| `frontend/src/components/StatusBar/StatusBar.tsx` | M2 | 기준일 재조회 | 확정 편입(D5=A) |
| `frontend/src/contexts/ScreenContext.tsx` | M2 | 마지막 적용 필터로 스크린 재실행 | 확정 편입(D5=A) |
| `frontend/src/hooks/useStockMaster.ts` | M2 | 모듈 캐시 초기화 후 재조회 | 확정 편입(D5=A) |
| `backend/services/analysis_service.py` | M2 | 분석 캐시 비움 수단 | 확정 편입(D5=A) |
| `backend/services/db_service.py` | M2 | 성공 종결 직전 분석 캐시 비움 호출 | 확정 편입(D5=A) |
| `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | M3 | 지역 시간 문구·저장 시각·캐시 표시, 경과 시간·오래됨 배지, 신호 뒤 DB 업데이트 시각 재조회·재판정 | 유지(D6 행 내용 포함) |
| `frontend/src/api/themes.ts` | M3 | `collected_at` 타입 노출이 필요하면(이미 `:51,63`에 있어 무변경이 기대값) | 유지 |
| `frontend/src/api/history.ts` | M4 | Bump 응답 타입(`SectorHistoryWeek`·`SectorHistoryResponse`, `history.ts:5-37`)에 정의·구간 필드 추가. `BumpChart.tsx:7-8`이 이 파일에서 함수와 타입을 가져온다 | 유지 |
| `frontend/src/styles/global.css` | M3·M4 | 문구·배지·툴팁 클래스를 파일 끝의 새 묶음으로 추가(§F2 위치 규칙) | 유지 |
| `frontend/src/components/StockExplorer/StockTable.tsx` | M4 | 1W% 열 머리(`:215`)와 1W 칸 툴팁, 정의·구간을 받는 선택 prop | 유지 |
| `frontend/src/components/FilterBar/ReturnFilter.tsx` | M4 | 1W 입력 정의 툴팁 | 유지 |
| `frontend/src/components/MarketOverview/MarketPhaseCard.tsx` | M4 | 지수 등락률 정의·구간 툴팁, 결측 표시("—"와 이유 툴팁 `지수 일봉 데이터 없음`, REQ-011) | 유지 |
| `frontend/src/components/MarketOverview/MiniHeatmap.tsx` | M4 | 섹터 1W 라벨·구간 툴팁 | 유지 |
| `frontend/src/components/SectorAnalysis/SectorRankingTable.tsx` | M4 | 섹터 1W 라벨·구간 툴팁 | 유지 |
| `frontend/src/components/SectorAnalysis/SectorDetailPanel.tsx` | M4 | 섹터 1W 라벨·구간 툴팁 | 유지 |
| `frontend/src/components/SectorAnalysis/StockBubbleChart.tsx` | M4 | 종목 1W 정의·구간 툴팁 | 유지 |
| `frontend/src/components/SectorAnalysis/SectorBubbleChart.tsx` | M4 | 섹터 1W 라벨·구간 툴팁 | 유지 |
| `frontend/src/components/SectorAnalysis/BumpChart.tsx` | M4 | 섹터 1W 라벨·구간 툴팁 | 유지 |
| `frontend/src/components/SectorAnalysis/BubbleChart.tsx` | M4 | 응답 수준 1W 필드를 자식 버블 차트에 전달 | 유지 |
| `frontend/src/components/FilterBar/FilterBar.tsx` | M4 | 1W 정의 식별자를 `ReturnFilter`에 전달 | 유지 |
| `frontend/src/types/*.ts` (stage·market·bubble 등 해당 파일) | M4 | 새 필드 타입. `frontend/src/api/` 아래에서 1W 응답 타입을 선언하는 파일은 `history.ts`뿐이다(위 행) | 유지 |
| `backend/services/stage_service.py` | M4 | 종목 표 1W를 새 정의로, 정의·구간 필드 추가 | 유지 |
| `backend/schemas/stage.py` | M4 | 정의·구간 필드 | 유지 |
| `backend/services/market_service.py` | M4 | 지수 1W를 일봉 t−5 세션으로(행 없으면 결측), 정의·구간 필드 | 유지 |
| `backend/schemas/market.py` | M4 | 정의·구간 필드 | 유지 |
| `backend/schemas/sector.py` | M4 | 섹터 1W 정의·구간 필드 | 유지 |
| `backend/schemas/sector_advanced.py` | M4 | 트리맵·버블·Bump 정의·구간 필드 | 유지 |
| `my_chart/analysis/sector_advanced.py` | M4 | 트리맵·종목 버블 1W를 새 정의로, 정의·구간 필드 | 유지 |
| `backend/services/sector_ranking_service.py` | M4 | 섹터 1W 정의·구간 필드(앵커 날짜는 `sector_metrics.py`가 이미 돌려줌) | 유지 |
| `backend/services/sector_advanced_service.py` | M4 | 정의·구간 필드 | 유지 |
| `my_chart/analysis/period_returns.py` (새) | M4 | 종목 단위 1W(`trading_days_5`) 한 곳 계산, 시장 거래일 달력 | 확정 편입(D1=A) |
| `backend/services/meta_service.py` | M4 | `stock_meta` 새 열(예: `chg_1w_t5`) 생성 | 확정 편입(D1=A, D3b=(i)) |
| `backend/services/screen_service.py` | M4 | 필터 `chg_1w_min`이 새 열을 읽음 | 확정 편입(D3b=(i)) |
| `tests/test_screen_service.py` (기존) | M4 | SQL 문자열 단언 1건(`:114`)의 열 이름 | 확정 편입(D3b=(i)) |
| `backend/tests/test_minervini_template.py` (기존) | M4 | 픽스처 함수 `_create_full_meta_db`(`:72-196`)에 새 열 추가. 없으면 `test_existing_chg_filters_unchanged`(`:668-682`)가 `OperationalError`로 실패(`evidence/n3_1_option_i_fixture.txt`) | 확정 편입(D3b=(i)) |
| `scripts/weekly_sparse_rows.py` (새) | M5 | detect·cleanup | 유지 |
| `scripts/spec_checks/check_data_freshness_live.py` (새) | M6 | 실데이터 읽기 전용 확인 | 유지 |
| `CHANGELOG.md` | M6 | 항목 | 유지 |

새 테스트 파일(모두 v0.1.3 대비 유지):

| 파일 | 대상 AC |
|------|---------|
| `backend/tests/test_data_freshness_api.py` | AC-DFR-001, 002, 005, 010, 012, 016 |
| `tests/test_period_returns.py` | AC-DFR-011, 012, 013 |
| `tests/test_weekly_sparse_rows.py` | AC-DFR-014, 015 |
| `frontend/src/__tests__/DataFreshnessApp.test.tsx` | AC-DFR-001~004, 006, 010(필터 바) (앱 루트 렌더) |
| `frontend/src/components/ThemeAnalysis/__tests__/ThemeFreshness.test.tsx` | AC-DFR-007~009 (앱 루트 렌더로 탭 진입) |
| `frontend/src/components/StockExplorer/__tests__/StockExplorer1WDefinition.test.tsx` | AC-DFR-010, 011, 013 (StockExplorer 렌더) |
| `frontend/src/components/SectorAnalysis/__tests__/Sector1WLabel.test.tsx` | AC-DFR-010, 012 (SectorAnalysis 렌더, Bubble·Bump 하위 탭 전환 포함) |
| `frontend/src/components/MarketOverview/__tests__/MarketOverview1W.test.tsx` | AC-DFR-010, 011(지수 결측), 012 (MarketOverview 렌더, Mini·Treemap 뷰) |

#### v0.1.3에서 지운 행 (고르지 않은 선택지)

이 표의 파일은 허용 목록에서도 뺐다. run 단계에서 바뀌면 범위 위반이다.

| 고르지 않은 선택지 | 지운 파일 |
|--------------------|-----------|
| D5=C(안내 띠만) | 앱 상단 띠 위치 `AppContent.tsx`, 새 컴포넌트 `DataUpdatedNotice.tsx`(둘 다 `frontend/src` 아래) |
| D5=B(공용 캐시 화면만) | 파일 없음. v0.1.3의 "D5=A/B" 행은 A의 파일로 위 확정 표에 들어갔다 |
| D5-셀 (b) 탑재된 셀 전부 / (c) 범위 밖 | 파일 없음(같은 `ChartCell.tsx`를 (a)로 확정) |
| D3b=(ii) 기존 열 교체 | 기존 테스트 `test_consumer_dates.py`(`tests` 아래) |
| D2=align | 섹터 계산 모듈 `sector_metrics.py`(`my_chart/analysis` 아래, §A.3 PRESERVE로 옮김) |
| D3=keep | 파일 없음(이전 값 표시용 추가 필드·열이 생기지 않음) |
| D1=B·C | 파일 없음(B는 같은 파일을 다른 정의로 바꾸는 가지, C는 `period_returns.py`·`meta_service.py`·`screen_service.py`를 만들지 않는 가지) |
| D6 미채택 | 파일 없음(v0.1.3의 "D6 확정" 행은 추가 파일이 없던 행) |
| D4b=(b) 적재 코드 변경 | 파일 없음(허용된 적 없음. `my_chart/db/weekly.py`는 §A.3 PRESERVE) |

## §F 위험과 되돌리기

- 모든 변경은 추가 필드·새 파일·신호 연결이다. 되돌리기는 run 단계 커밋 단위 `git revert`.
- D1=A의 값 변경은 되돌리면 이전 정의로 돌아온다. 저장 데이터(`CHG_1W` 열)는 손대지 않으므로 데이터 복구가 필요 없다. `stock_meta`는 다음 DB 업데이트 때 다시 만들어진다(`rebuild_stock_meta`). 새 열(D3b=(i))은 되돌린 코드가 읽지 않으므로 남아 있어도 해가 없다.
- 잔존 행 정리는 이 SPEC의 run 단계에서 운영 DB에 실행되지 않는다(D4a). 사용자가 나중에 실행한 경우 되돌리기는 스크립트가 만든 백업 파일로 DB를 교체하는 것이다(§G D4 절차). `git revert`는 코드만 되돌리고 지워진 행은 돌려놓지 않는다.

### §F2 다른 카드와의 겹침 — t38

- t38: "종목 → 테마 태그"(SPEC-THEME-TAGS-001, 워크트리 `/Users/byunjungwon/orca/workspaces/my_chart/t38`, 브랜치 `WT-stock-theme-tags`, 기준 `96fedf0`). t38은 사용자 결정 Q1~Q6을 반영한 v0.2.0(`9240b52`)이 plan 감사를 통과했다. 이 SPEC은 t38의 plan(§3 허용 파일 22행, §6 겹침 범위)을 읽기만 했다.
- **병합 순서(결정됨)**: t38이 먼저 run·sync를 마치고 main에 병합된다. 이 카드는 그 main을 받은 뒤 run한다.
- **run 단계 선행 조건(HARD, M0 전)**: ① t38이 병합된 main을 이 브랜치에 병합한다(`git -C <워크트리> merge main`, 이 카드의 변경은 아직 없음). ② 병합 직후의 HEAD를 `BASE`로 §E.2 첫 줄에 기록하고 §C 사전 점검을 돈다. ③ 기준선(M0)은 `BASE` 위에서 한 번 캡처한다. ④ 기존 `StockExplorer`·`StockTable` 컨테이너 테스트를 t38의 `frontend/src/components/StockExplorer/__tests__/StockExplorerThemeTags.test.tsx`까지 포함해 다시 돌리고(`npm --prefix frontend run test -- StockExplorer StockTable`) 출력 원문을 §E.2에 적는다.
- **run 도중 main을 다시 받을 때**: `BASE`와 기준선은 그대로 둔다(다시 기록·캡처하지 않는다). 이 카드의 변경 판정(범위 점검, RED 선행·무변경 확인, 승인된 테스트 diff)은 언제나 `main...HEAD`로 잰다. `main`은 이 브랜치가 마지막으로 받은 main이고, 세 점 diff는 그 병합 지점부터의 이 카드 변경만 보이므로 다시 받은 main의 변경이 섞이지 않는다. 다시 받은 main이 기준선의 기존 키를 바꾸면 AC-DFR-016 기준선 절의 보고 규칙을 따른다. ④는 다시 돈다.
- **줄 번호 기준**: 아래 표의 t38 줄 번호는 t38 plan이 잰 `305fa9d` 기준이다. `305fa9d`는 `96fedf0` 위의 문서 커밋이라 애플리케이션 파일 내용은 `96fedf0`과 같다(`git diff --quiet 96fedf0 305fa9d -- frontend/src backend my_chart` → 같음, plan 단계 관측). t38 병합 뒤에는 t38이 더한 줄만큼 이 SPEC의 실제 위치가 밀리므로 run 단계는 줄 번호가 아니라 표의 위치 설명으로 자리를 찾는다.
- 이 SPEC은 `backend/services/naver_theme_v2/*`를 건드리지 않는다. t38은 `my_chart/analysis/sector_advanced.py`를 이 카드 소유로 보고 건드리지 않는다(t38 plan §3.3).

| 파일 | 이 SPEC이 고치는 부분 | t38이 고치는 부분(t38 plan §6, `305fa9d` 기준 줄) | 덩어리 인접 여부 |
|------|----------------------|----------------------------------------------------|------------------|
| `frontend/src/components/StockExplorer/StockExplorer.tsx` | M2: stage `useQuery` 묶음(`:39-45`)은 `refreshAll` 경로로 다시 조회되므로 무변경이 목표이고, 바뀌더라도 그 묶음 안이다. M4: `<StockTable` props(`:279-287`)에 1W 정의·구간 prop 추가 | 더하는 5줄과 `@MX:NOTE` 1줄: `useThemeTags`·`ThemeTagsCollectBar` import(`:15` `usePublishVisibleCount` import 바로 뒤), 훅 호출(`:53` `selectedStocks` `useState` 바로 뒤), `<ThemeTagsCollectBar>`(도구 막대 밖, `:242`와 `:244` 사이), `themeTags` prop(`:287` 바로 뒤) | **인접(충돌 가능성 높음)**: M4의 새 prop과 t38의 `themeTags`가 모두 `<StockTable` props 끝(`:287` 뒤)에 붙는다. stage 묶음(`:39-45`)은 t38 훅 자리(`:53` 뒤)와 8줄 떨어져 인접하지 않는다. 수집 막대 자리(`:242-244`)는 이 SPEC이 고치지 않는다 |
| `frontend/src/components/StockExplorer/StockTable.tsx` | M4: 1W% 열 머리(`:215`)와 1W 칸 툴팁, 정의·구간을 받는 선택 prop(prop 인터페이스와 구조 분해에 한 줄씩) | import 2줄(`:26` 뒤), 선택 prop `themeTags`(`:42` `pbgThresholds` 뒤), 구조 분해(`:128` 뒤), 이름 칸(`:277-280`) 안 `ThemeTags` | **인접**: prop 인터페이스(`:42` 근처)와 구조 분해(`:128` 근처)에 둘 다 줄을 더한다. 열 머리(`:189-241`)와 1W 칸은 t38이 건드리지 않는 범위라 인접하지 않는다 |
| `frontend/src/styles/global.css` | M3·M4: 테마 시각 문구·오래됨 배지·1W 툴팁 클래스 추가(기존 규칙 무변경) | 태그·수집 막대 클래스를 `.stock-name`·`.stock-code`(`:2297-2298`) 근처에 추가(기존 규칙 무변경) | **위치 규칙으로 비인접**: 이 SPEC은 새 클래스를 `:2297` 근처가 아니라 파일 끝(현재 2924줄)의 새 묶음에 둔다 |
| `frontend/src/api/themes.ts` | M3: `collected_at` 타입이 이미 있어(`:51,63`) 무변경이 기대값 | 태그·수집 상태 타입, 읽기·시작·상태 조회 함수 추가(t38 §3.1 행 11) | 이 SPEC이 무변경이면 겹침 없음. 바꿔야 하면 메타데이터 타입 자리로 한정하고 §E.2에 적는다 |
| `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx` | M3 | t38은 건드리지 않음(t38 §3.3, 결정 Q2) | 겹침 없음 |
| `frontend/src/components/ChartGrid/ChartCell.tsx`, `frontend/src/components/ChartGrid/ChartGrid.tsx` | M2 | t38은 건드리지 않음(t38 §3.3, 결정 Q3) | 겹침 없음 |
| `backend/services/stage_service.py`, `backend/schemas/stage.py`, `frontend/src/types/stage.ts` | M4 | t38은 건드리지 않음(t38 §3.3, 결정 Q5) | 겹침 없음 |
| `backend/services/db_service.py` | M2 | t38은 건드리지 않음(t38 §3.3, 결정 Q2) | 겹침 없음 |
| `frontend/src/components/StockExplorer/stockTableColumns.ts` | 고치지 않음(허용 목록 밖) | t38은 건드리지 않음(t38 §6.2, 결정 Q4) | 겹침 없음 |
| `CHANGELOG.md` | M6: `[Unreleased]`에 이 SPEC 항목 추가 | `[Unreleased]`에 SPEC-THEME-TAGS-001 항목 추가(t38 §3.1 행 21) | **인접**: 같은 절에 두 카드가 항목을 붙인다. 양쪽 항목을 모두 남긴다 |

- 대응: t38이 먼저 병합되므로 텍스트 충돌은 이 카드가 main을 받을 때 이 카드 쪽에서 생긴다. 인접 덩어리(`StockExplorer.tsx`의 `<StockTable` props 끝, `StockTable.tsx`의 prop 인터페이스·구조 분해, `CHANGELOG.md`의 `[Unreleased]`)는 양쪽 줄을 모두 남기는 것이 정답이다(모두 추가만 하는 변경). 그 밖의 충돌, 또는 t38 줄을 지우거나 고쳐야 하는 충돌이 나면 lane이 해결하지 않고 리더에게 blocker로 보고한다.

### §F3 main과 worktree

- 작업 위치는 워크트리 `/Users/byunjungwon/orca/workspaces/my_chart/t37`, 브랜치 `WT-data-freshness`. 명령은 `git -C <경로>`로 실행한다.
- 워크트리에는 `.venv`가 없다. Python은 주 체크아웃 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python`을 쓴다.
- 운영 DB는 주 체크아웃 `Output/` 아래에 있다. 검증은 읽기 전용으로만 연다.

## §G 결정 기록

결정 6건과 하위 결정은 2026-12-02 사용자가 확정했고, 모두 작업자 권장안과 같다. 각 항목에 고른 것, 그 결과 바뀌는 것, 버린 것을 적었다. 결정의 근거가 된 관측은 research.md와 §D에 있다.

### D1 — 종목 단위 1W 정의 — 결정됨 (2026-12-02, 사용자 결정)

- **고른 것: A. 일봉 t−5 세션**(`trading_days_5`). 시장 거래일 달력에서 기준일보다 5세션 앞선 날의 일봉 종가 대비. 구간 날짜는 툴팁으로 보인다. 지수 1W는 그 지수의 일봉 행(`index_prices`)이 없으면 결측이다. 운영 일봉 DB에는 아직 이 테이블이 없다(B5).
- **바뀌는 것**: REQ-010·011이 조건 없이 적용된다. 아래 표면의 1W 값이 새 정의로 바뀌고(11-30 실측: 1D ≥10% 139 대 A 967), 스크린 필터가 같은 값을 쓴다(D3b). 새 모듈 `my_chart/analysis/period_returns.py`, `backend/services/meta_service.py`가 확정 파일이 된다.
- **버린 것**: B 완성 주봉(최대 1주 지연, 실측 없음), C 정의 유지 + 라벨(월요일=1D 문제가 남음).
- 기존 테스트 비용(plan 단계 측정, research.md §3.7): 종목 단위 1W 키를 참조하는 테스트 파일은 Python 26개·TypeScript 22개이고, 값을 단언하는 것은 1건(`tests/test_consumer_dates.py:534`)이다. D3b=(i)로 그 단언은 바뀌지 않는다.
- 적용 표면:

| 표면 | 현재 출처 | 적용 |
|------|-----------|------|
| 종목 표 1W% | `stage_service.py:164,186,358,403` (주봉 `CHG_1W`) | 적용 |
| 스크린 필터 `chg_1w_min` | `screen_service.py:100-102` ← `stock_meta.chg_1w` ← `meta_service.py:215-222,338` | 적용(새 열, D3b=(i)) |
| 트리맵 1W | `sector_advanced.py:537-548,795,840` | 적용 |
| 종목 버블 1W | `sector_advanced.py:664,733` | 적용 |
| 시장 개요 지수 카드 등락률 | `market_service.py:42-70` → `MarketPhaseCard.tsx:72-88`(라벨 없이 표시) | 적용(지수 일봉 행 없으면 결측) |
| 시장 폭 상승·하락 수 | `market_breadth.py:88,185-209` | **해당 없음**: 화면에 표시되지 않고 Breadth Score의 한 성분으로만 쓰인다(research.md §3.2). 바꾸지 않는다 |

### D2 — 섹터 단위 1W — 결정됨 (2026-12-02, 사용자 결정)

- **고른 것: label**. 섹터 단위 1W(`anchor(t,7)`, `sector_metrics.py:73,262-290`)는 규칙과 값을 그대로 두고, 종목 단위와 다른 라벨(예: "섹터 1W(7일 기준)")과 구간 날짜를 단다. 대상 표면은 시장 개요 미니 히트맵(기본 뷰), 섹터 순위 1W 열, 섹터 상세 1W 막대, 섹터 버블 색(기간 1W), Bump 툴팁의 순위 기준 초과수익률(기간 1W)이다.
- **바뀌는 것**: REQ-012가 label 쪽 문장만 남는다. `my_chart/analysis/sector_metrics.py`는 바꾸지 않는다(§A.3). 구간 시작일은 이 파일이 이미 돌려주는 앵커 날짜를 서비스·스키마가 싣는다. 섹터 1W 값은 M0 기준선과 바이트 단위로 같아야 한다(AC-DFR-012·016).
- **버린 것**: align(섹터 1W를 종목 정의로 맞춤). 섹터 골든 픽스처(SPEC-SECTOR-AGGREGATION-001) 재고정 비용이 있고 기존 테스트 비용은 측정하지 않았다.

### D3 — 이전 1W와 필드 전략 — 결정됨 (2026-12-02, 사용자 결정)

- **D3 고른 것: drop**. 바꾸기 전 1W(이번 주 누적, `weekly_bar`)는 어느 화면에도 보이지 않는다.
- **D3 바뀌는 것**: REQ-013이 drop 문장만 남는다. 이전 값용 응답 필드·별도 열·툴팁 항목을 만들지 않는다.
- **D3 버린 것**: keep(별도 라벨로 남김). 같은 이름의 값이 둘이면 이번 혼란을 다시 만든다.
- **D3b 고른 것: (i) 새 열**. `stock_meta`에 새 열(예: `chg_1w_t5`)을 두고 스크린 필터가 새 열로 거른다. 기존 `stock_meta.chg_1w`는 주봉 정규 대표 바 값으로 남되 어떤 화면·필터도 읽지 않는다. 화면 응답의 1W 필드는 이름을 유지하고 새 정의의 값을 싣는다.
- **D3b 바뀌는 것(승인된 기존 테스트 변경 두 건)**: ① `tests/test_screen_service.py:114`(`"chg_1w >= ?" in where`, SQL 문자열 단언) 1건이 새 열 이름으로 바뀐다. ② `backend/tests/test_minervini_template.py`의 픽스처 함수 `_create_full_meta_db`(`:72-196`)가 만드는 `stock_meta`에 새 열 하나를 더한다(단언 변경 없음). 이 열이 없으면 같은 파일의 `test_existing_chg_filters_unchanged`(`:668-682`, `chg_1w_min=1.0`)가 `OperationalError: no such column`으로 실패한다(필터 경로를 새 열로 흉내 낸 실행 관측, `evidence/n3_1_option_i_fixture.txt`. 비-Minervini 경로는 이 예외를 다시 던진다, `screen_service.py:194-200`). 스크린 SELECT는 `chg_1w`를 고르지 않으므로(`screen_service.py:184-188`) 필터를 쓰지 않는 테스트는 영향이 없다. 테스트 중 `chg_1w_min`을 쓰는 파일은 위 둘과 스키마 검증뿐인 `backend/tests/test_screen_patterns_limit.py:49`(값 `None`)이다(`grep -rln chg_1w_min tests backend/tests`). `stock_meta`를 직접 만드는 `tests/test_screen_codes_filter.py:34`, `tests/test_api.py:73`은 `chg_1w_min`을 쓰지 않는다. SPEC-SECTOR-GRID-001 AC-SGR-006-A 가드는 그대로 유효하다.
- **D3b 버린 것**: (ii) 기존 열 교체. `tests/test_consumer_dates.py`의 값 단언 재작성, 픽스처 함수 두 개 변경, 완료된 SPEC의 가드 판별 대상을 `chg_1w`에서 `chg_1m`으로 옮기는 재작성이 필요했다. 대가로 얻는 것은 `stock_meta` 안의 1W 열이 하나로 줄어드는 것뿐이었다. 필터와 화면이 같은 값을 쓰는지는 AC-DFR-011의 대조 ④(스크린 필터만 되돌리면 RED)로 확인한다.

### D4 — 잔존 행 정리 실행과 적재 코드 — 결정됨 (2026-12-02, 사용자 결정)

- **D4a 고른 것: 스크립트만 제공**. `scripts/weekly_sparse_rows.py`(`detect`, `cleanup` dry-run, 백업 뒤 삭제하는 `--apply`)를 만들고, 운영 DB 실행은 이 SPEC에 들지 않는다.
- **D4a 바뀌는 것**: REQ-015의 운영 DB 실행 금지가 run 단계 검증만이 아니라 이 SPEC 전체에 걸친다. run 단계 검증은 합성 DB에서만 돈다(AC-DFR-014·015).
- **D4a 버린 것**: 이 SPEC 안에서 실행. 잔존 행은 화면 결함을 만들지 않았고(research.md §2.3), 19행은 그 종목의 마지막 실제 주봉이라 지우면 과거 이력 일부가 사라진다.
- 사용자가 나중에 실행할 때의 절차(이 SPEC 밖, 참고): ① 업데이트가 돌고 있지 않음을 확인(`/api/db/status`). ② `python scripts/weekly_sparse_rows.py detect --db <주봉 DB>`로 목록 확인. ③ `cleanup --db <주봉 DB>`(dry-run)로 지울 행 수 확인 — 현재 기대값 19행 19종목. ④ `cleanup --db <주봉 DB> --apply`: 스크립트가 같은 폴더에 시각이 붙은 백업을 먼저 쓰고 삭제. ⑤ 다시 `cleanup`(dry-run) → 0행. ⑥ 되돌리기: 백업 파일로 DB 파일 교체.
- **D4b 고른 것: (a) 적재 코드를 바꾸지 않음**. `my_chart/db/weekly.py`는 PRESERVE다(§A.3).
- **D4b 버린 것**: (b) 적재 코드가 원장에서 빠진 종목의 행을 지우게 하는 변경. `tests/test_weekly_supersede.py`(REQ-SGR-010 supersede 규칙)에 영향이 있고, 지금 supersede(`_supersede_same_iso_week_rows`)의 범위를 넓히며, 지운 행은 `git revert`로 돌아오지 않는다.

### D5 — 업데이트 후 재조회 범위 — 결정됨 (2026-12-02, 사용자 결정)

- **고른 것: A. 테마 탭을 뺀 전부**. 하위 결정 **D5-셀: (a) 보이는 셀만**.
- **바뀌는 것**: REQ-003·004·005가 조건 없이 적용되고, REQ-016은 차트 셀 규칙(보이는 셀만 신호 때 1회, 탭이 숨어 탑재만 된 셀은 다시 보일 때 1회, 다른 페이지 셀은 신호로 조회하지 않음, 셀마다 신호 때문에 생긴 조회는 최대 1회, 기존 탑재 조회는 세지 않음)이 된다. 안내 띠와 "지금 갱신" 동작은 만들지 않는다. 테마 탭의 DB 업데이트 시각 재조회(REQ-008)는 화면 데이터가 아닌 메타데이터 읽기라 이 범위 밖으로 세고, 신호 때 한 번 일어난다.
- **버린 것**: B 공용 캐시 화면만(관측된 증상인 Stage 2 수 282→348이 B 범위 밖인 `MarketOverview`의 탑재 시 1회 조회에서 나온다, research.md §4.3), C 안내 띠만(자동 재조회 없음). D5-셀 (b) 탑재된 셀 전부(셀 수만큼 폭주, B1), (c) 범위 밖(차트와 표의 기준일이 어긋남).
- 차트 셀 참고: 셀은 생성 시 한 번 차트 데이터를 읽고(`ChartCell.tsx:213`), 그리드는 현재 페이지 셀만 그리며 종목 코드를 키로 쓴다(`ChartGrid.tsx:339-340,366`). 그리드 크기는 4 또는 9다(`useChartGrid.ts:7`). 스크린을 다시 돌려도 같은 종목의 셀은 다시 탑재되지 않을 가능성이 높다 — **추정**, 실행 확인 안 함. 그래서 셀 재조회를 신호에 명시적으로 잇는다.
- 재조회 범위 표:

| 화면 | 현재 방식 | 조치 |
|------|-----------|------|
| 시장 개요 지수·폭·미니 히트맵 | `MarketContext` 1시간 TTL, `refresh()` 있음(`fetchMarketOverview`·`fetchSectorRanking`) | 신호에 `refresh()` |
| 시장 개요 Stage 2 수 | `MarketOverview.tsx:29-33` 탑재 시 1회 | 신호에 재조회 |
| 트리맵 | `TreemapHeatmap.tsx:169-182` 기간 변경 시만 | 신호에 재조회(트리맵 뷰가 탑재된 경우) |
| 섹터 순위 | `SectorAnalysis.tsx:100-110` 이미 `refreshTick`↔`refreshRanking` 연결 | 신호→`refreshAll`이면 무변경. 시장 개요의 `refresh()`와 겹쳐 두 번 조회하지 않게 한다 |
| 섹터 상세·버블·종목 탐색 | `useQuery`(QueryCache 1시간) | `refreshAll()` 경로 재사용. 비활성 하위 탭은 다음 활성화 때 조회 |
| RRG·Bump | 이미 `useRefreshTick` | 무변경 |
| 차트 그리드 단계 표시 | `ChartGrid.tsx:100-112` 1회 | 신호에 재조회 |
| 차트 셀 | `ChartCell.tsx:213` 생성 시 | 보이는 셀만 신호 때 1회, 탭이 숨어 탑재만 된 셀은 다시 보일 때 1회, 탑재 조회는 그대로(REQ-016) |
| 스크린 결과 | `ScreenContext.tsx` 적용 시만 | 마지막 적용 필터로 재실행(적용 전이면 안 함) |
| 종목 원장 캐시 | `useStockMaster.ts` 모듈 캐시(`StockSearchBox`가 소비) | 캐시 초기화(파일 주석이 이 지점을 예고) |
| 상태 표시줄 기준일 | `StatusBar.tsx:11-15` 탑재 시 1회 | 신호에 재조회 |
| DB 업데이트 버튼 기준일 | `DbUpdateButton.tsx:16-22` 이미 완료 시 재조회 | 종결 상태 기반으로만 바꿈(M1) |
| 백엔드 종목 분석 캐시 | `analysis_service.py` TTLCache 300초 | 성공 종결 직전 비움(REQ-005) |
| 테마 탭 | localStorage 수동 | **범위 밖**(REQ-006). DB 업데이트 시각만 다시 읽음(REQ-008, 메타데이터 읽기) |

### D6 — 테마 오래됨 표시 — 결정됨 (2026-12-02, 사용자 결정)

- **고른 것: 문구 + 조건부 오래됨 배지, 판정 규칙 (i)**. 문구는 수집 시각부터의 경과 시간("N분 전"·"N시간 전"·"N일 전")이다. 배지는 DB 마지막 업데이트(`last_updated`)가 테마 수집 시각(`metadata.collected_at`)보다 늦을 때만 보인다. 비교는 시점으로 하고, 어느 한쪽이라도 파싱되지 않으면 읽기 실패와 같이 다룬다(배지 없음).
- **바뀌는 것**: REQ-008이 조건 없이 적용되고 경과 시간 문구가 더해진다. AC-DFR-009에 경과 시간 사례가 더해지고, AC-DFR-003의 `fetchLastUpdated` 기대값은 3으로 하나다(`StatusBar` 1 + `DbUpdateButton` 1 + `ThemeAnalysis` 1).
- **버린 것**: 색 배지만(신선·오래됨 두 색), 문구만. 판정 규칙 (ii) 저장 후 N시간 경과, (iii) 둘 다 — 시간 경과만으로는 DB와 어긋났는지 알 수 없다.
- REQ-008이 함께 정하는 것(iter-3 결정 유지): 비교하는 테마 시각은 `metadata.collected_at`이다 — 캐시 저장 시각 `saved_at`은 업데이트 전에 수집된 데이터를 업데이트 뒤에 저장한 경우 신선하다고 잘못 판정한다. 소수 6자리 시간대 없는 `last_updated`(`2026-12-01T16:05:02.746149`)는 테마 탭이 밀리초까지 잘라 지역 시각으로 읽는다. 테마 탭은 숨은 채 탑재돼 있으므로 데이터 갱신 신호를 받으면 DB 업데이트 시각을 한 번 다시 읽고 재판정한다(테마 조회 없음, AC-DFR-009 (e)~(i)).

## §H 교차 참조

- `spec.md` §2 결정 요약, §3 요구사항, §3.7 화면 요소 대응
- `acceptance.md` 인수 기준과 범위 점검
- `research.md` 조사 명령·출력·코드 위치
- `plan-audit.md` 1·2·3회차 감사(0.1.1·0.1.2·0.1.3 개정의 근거)
- t38 `SPEC-THEME-TAGS-001` plan §3·§6(병합 순서와 겹침 범위, 읽기만 함)
- SPEC-SECTOR-GRID-001(격자·REQ-SGR-010), SPEC-SECTOR-UX-001(적재 계층·TTL), SPEC-NAVER-THEME-003(REQ-NT3-015/016), SPEC-DAILY-INDEX-001(`index_prices`), SPEC-SECTOR-AGGREGATION-001(섹터 골든), SPEC-TEST-HERMETIC-001(밀폐 테스트)
