# SPEC-SECTOR-EXPLORE-001 research.md — 사전 확인 증거 (읽기 전용, 2026-12-03, 카드 t40)

모든 확인은 읽기 전용이다. 운영 DB는 `mode=ro`로만 열었고, 개발 서버·uvicorn·vite는 띄우지 않았다. 기준 커밋: main `eb55199` (워크트리 `t40`, 브랜치 `WT-sector-explore`).

> v0.2.1(2026-12-03): plan-audit iter-3 D14 — 형제 plan 줄 번호 인용(R6·R9-8)을 지웠다. 형제 plan의 개정 뒤 상태(t41·t42의 STRIP_KEYS 예외 행 확정, t41의 병합 순서 "순서 무관", `ChartGrid.tsx`·`AppContent.tsx`를 고치는 형제 카드 없음)는 plan-audit iter-3이 확인한 값이며 이 SPEC 작성자가 개정 뒤에 다시 읽은 것은 아니다. run M0가 재확인한다.
>
> v0.2.0(2026-12-03): 리더가 결정 Q1~Q9를 모두 A안으로 확정해 아래의 "결정 후보" 표기를 "확정"으로 바꾸고 R6을 갱신했다. 조사로 확인한 사실은 바뀌지 않았다.

## R1. 차트 그리드가 종목을 나누고 Next로 넘기는 방식

| # | 사실 | 증거(파일:줄) |
|---|---|---|
| R1-1 | 백엔드 스크린은 `sector_major, sector_minor, market_cap DESC` 순으로 뽑고 `"대 > 중"` 버킷으로 묶어 `sorted()`(코드포인트 순)로 내보낸다. 응답은 이미 섹터 그룹 배열이다. | `backend/services/screen_service.py:193`, `:247`, `:252` |
| R1-2 | `AppContent`가 그룹 배열을 `flatMap`으로 평탄화해 `ChartGrid`에 넘긴다. **이 지점에서 섹터 경계 정보가 사라진다.** | `frontend/src/AppContent.tsx:50-52` |
| R1-3 | 페이지는 평탄 배열을 `gridSize`(4 또는 9)씩 자른 것이다. 섹터와 무관하다. | `frontend/src/hooks/useChartGrid.ts:17`, `:21` |
| R1-4 | 그리드의 Next는 `ChartPagination`의 페이지 이동뿐이고, 좌우 화살표 키가 `currentPage ± 1`이다. 섹터로 건너뛰는 수단이 없다. | `frontend/src/components/ChartGrid/ChartGrid.tsx:178-193` |
| R1-5 | 페이지 번호는 `NavigationContext`가 가진 전역 `currentPage`다(`setCurrentPage`). | `frontend/src/contexts/NavigationContext.tsx:16-27` |
| R1-6 | 셀 머리글은 종목마다 `"대 > 중"`을 글자로 적을 뿐, 이웃 셀과 섹터가 바뀌는 지점을 표시하지 않는다. | `frontend/src/components/ChartGrid/ChartCell.tsx:370-374` |
| R1-7 | StockList(우측 목록)는 이미 섹터 머리글로 묶는다. 키 규칙은 백엔드 버킷과 byte-exact 일치(`sectorKeyOf`). 그리드는 이 규칙을 재사용할 수 있다. | `frontend/src/components/StockList/sectorKey.ts:1-12`, `StockList.tsx:54-62` |
| R1-8 | 검색 주입 종목은 목록에 없을 때만 `displayedStocks` 맨 앞에 끼워진다(`alreadyPresent`면 목록 그대로). 끼워지는 항목은 `masterToStockItem`이 만들며 `sector_major`·`sector_minor`가 null이다. (v0.1.1에서 줄 번호를 현재 HEAD 기준으로 정정) | `ChartGrid.tsx:141-146`(useMemo), `:48-67`(`:54` `sector_major: null`) |

### 규모 실측 (운영 DB 읽기 전용, `stock_data_daily.db`, `stock_meta`)

명령: 아래 python (sqlite3 `?mode=ro`). 출력 전문:

```
stock_meta total (2537,)
distinct major (29,)
buckets(major>minor) 161
기계 > 로봇 22 cum_end 460 pages_at4 115 pages_at9 51
반도체 > 메모리반도체 2 cum_end 673 pages_at4 168 pages_at9 74
반도체 > 반도체_장비 58 cum_end 772 pages_at4 193 pages_at9 85
조선 > 조선기자재 17 cum_end 1864 pages_at4 466 pages_at9 207
total 2537 pages2x2 635
bucket size min/median/max 1 11 123 <=4: 12
```

해석(관측과 추정을 구분한다):
- 관측: 필터 없이 전체 종목(2,537)을 2×2로 보면 635쪽이다. 섹터(대)는 29개, 버킷(대>중)은 161개다. 버킷 크기 중앙값은 11종목(2×2 기준 약 3쪽), 4종목 이하 버킷이 12개다. 한 버킷이 한 쪽에 안 맞고, 한 쪽 안에 두 버킷 이상이 섞이는 일이 흔하다.
- 관측: "반도체 > 반도체_장비"의 누적 끝 위치는 772번째 종목이다(전체 기준 2×2에서 193쪽).
- 추정(미재현): 장부 F03의 "반도체 장비까지 Next 27번"은 필터가 걸린 부분 결과에서 나온 숫자로 보인다(전체라면 193번). 재현하지 못했다 — 보고서도 F03을 "미재현"으로 분류했다(`swing-scan-feedback-2026-12-01.md` 109행).
- 결론: 필터 없이 전체를 훑는 경우 "Next 연타"는 현실적이지 않다. 바로가기는 "쪽 번호"가 아니라 "섹터 이름"으로 이동해야 한다.

## R2. 섹터 필터 — API `sectors`와 화면의 현재 상태

| # | 사실 | 증거 |
|---|---|---|
| R2-1 | `POST /api/screen`의 `sectors`는 `sector_major IN (...)`이다. **대분류(29개)만 받는다. 중분류(161개) 필터는 없다.** | `backend/schemas/screen.py` `sectors: list[str]`(산업명(대)), `screen_service.py:124-127` |
| R2-2 | 프론트 `ScreenRequest.sectors: string[]`는 타입과 기본값(`[]`)만 있고, **`FilterBar` 안에 섹터를 고르는 UI가 없다.** `sectors`를 채우는 코드는 프리셋 동등성 비교(`presets/utils.ts:128`)뿐이다. | `frontend/src/types/filter.ts:36`, `:88`; `grep -rn sectors frontend/src/components/FilterBar` → 0건 |
| R2-3 | 섹터 선택의 전역 슬롯이 이미 있다: `SelectionContext.selectedSector` + `sectorScopeFollow`. 섹터 분석 탭에서 쓴다. 차트 그리드는 소비하지 않는다. | `frontend/src/contexts/SelectionContext.tsx:7-20` |
| R2-4 | 필터를 다시 적용하는 경로는 `ScreenContext.applyFilters(filters)`(새 POST 1회). 데이터 갱신 신호 때는 마지막 적용 필터로 재실행한다. | `frontend/src/contexts/ScreenContext.tsx:41-55`, `:75-85` |
| R2-5 | `/api/sectors`는 `{sector_name, count}` 목록을 준다(필터 후보 목록용으로 쓸 수 있음). 프론트 `fetchSectors()`가 있다. | `backend/routers/sectors.py:33-40`, `frontend/src/api/sectors.ts:5-8` |

## R3. S1(t34)에서 끝난 섹터 지표 — 어느 응답 필드로 이미 오는가

`GET /api/sectors/ranking` 응답의 `SectorRankItem`이 이미 갖고 있다. 프론트는 `MarketContext.sectorRanking`으로 이미 받아 `ContextBar`가 쓴다. 그리드는 이 컨텍스트를 쓰지 않는다.

| 필드 | 뜻 | 증거 |
|---|---|---|
| `name`(대분류명), `rank`, `rank_change` | 섹터 순위·변동 | `backend/schemas/sector.py:33-48`, `frontend/src/types/market.ts:124-138` |
| `rs_avg`, `rs_med`, `rs_top_pct`, `nh_pct`, `stage2_pct` | 섹터 RS·신고가·Stage2 비율 | 같은 곳 |
| `tv_leader_name`, `tv_top1_share`, `tv_concentrated`, `tv_single_member` | 거래대금 대장·쏠림 | `sector.py:50-54`, `market.ts:139-145` |
| `tv_breadth_5d`, `tv_multiple_5d_60d`, `group_action` | 동반 상승 비율·거래대금 배수·그룹 액션 | `sector.py:55-58`, `market.ts:146-148` |
| `tv_share_change_1w` | 거래대금 비중 주간 변화(I10) | `market.ts:149` |

- 값 모양: `{value, reason}`(결측 3상태). 결측은 "—" + 이유 툴팁.
- **키가 대분류(29개)다.** 버킷(대>중, 161개) 단위 지표는 없다. 섹터 머리글에 쓸 수 있는 건 대분류 단위뿐이다. → 확정 Q4=A(대분류 단위).
- 화면 쪽 `MarketContext`는 `AnalysisParamsContext`의 market·period를 따른다(`MarketContext.tsx:28-34`). 그리드의 스크린 시장 필터(`ScreenRequest.markets`)와 같은 값이 아닐 수 있다 → 머리글 지표의 시장 기준이 그리드 목록과 어긋날 수 있다(위험, plan.md 위험 표에 기재).
- 그룹 거래대금 지표 정의의 SSOT는 SPEC-VALUE-LEADERS-001 spec.md REQ-VLD-005~010이다. 이 SPEC은 새로 정의하지 않고 표시만 한다.

## R4. 비교 보기에 쓸 종목 단위 값 — 이미 있는 것과 없는 것

`GET /api/stage/overview`의 `all_stocks[]`(`StageStock`, `backend/schemas/stage.py:91-128`)를 `ChartGrid`가 이미 1회 받는다(`ChartGrid.tsx:104-121` effect, `stageMap` `:83`·`badgeMap` `:85`; v0.1.1에서 줄 번호 정정).

| 비교 열(카드 원문) | 이미 있는 값 | 판단 |
|---|---|---|
| RS 변화 | `rs_1m`(주간 RS 1M), `rs_12m` → 차 = 단기 RS − 장기 RS (`stage.py:101-103`) | **파생 가능, 새 필드 불필요.** "변화"의 정의는 확정 Q7=A로 `rs_1m − rs_12m`이다. 이전 주 대비 RS 변화는 응답에 없다. |
| 조정기 낙폭 | `near_52w_high`(불리언)뿐. 수치 낙폭 없음. 백엔드는 주봉 `MAX52`·`Close`를 읽어 불리언만 만든다(`stage_service.py:170-194`). | **새 필드 필요**(예: 52주 고점 대비 낙폭 %). 또는 "조정기"를 다른 기준(최근 N주 고점)으로 정의. 확정 Q6=A: 52주 최고 종가 대비 `dd_52w_pct`. |
| 1주·3개월 수익률 | `chg_1w`, `chg_3m` (`stage.py:110-111`) | 있음 |
| Stage, 거래대금 비중 | `stage`, `tv_share_in_group`, `is_tv_leader`, `avg_tv_5d` | 있음 |

- 종목 탐색 탭(`StockExplorer`)의 `StockTable`이 이미 같은 값으로 표를 그리고 `selectedSector` 필터를 지원한다(`stockFilter.ts:16-32`, `StockExplorer.tsx:53-54`). 낙폭 열은 없다. 겹침이므로 "새 화면" 대안(Q3)은 채택하지 않았다(확정 Q3=A, 그리드 모드).

## R5. 보고서 근거 — F03·F17 관찰과 필요한 바로가기 수준

원문(`~/.aside/u/0/skills/user/swing-scan/feedback/ledger.md`):
- F03(영향 상, 제안): "그리드와 목록을 오가며 종목의 섹터가 헷갈림. 그리드에서 특정 섹터로 가는 방법이 없음(반도체 장비까지 Next 27번)" → 제안: "섹터 경계 구분 표시, 섹터 바로가기·섹터 필터(API `sectors`는 이미 지원)".
- F17(영향 중, 제안): "섹터 한 그룹을 나란히 비교하는 화면이 없음. 2단계 시험에서 로봇·조선 비교를 위해 8페이지를 캡처해 직접 이어 붙임" → 제안: "섹터 단위 그리드 보기(F03과 연계), 조정기 낙폭·RS 변화 같은 그룹 비교 열".
- 보고서 판정: F03·F17 둘 다 "미재현"(`swing-scan-feedback-2026-12-01.md:109`), 중복 쌍 F03 ≈ F17(`:40`), S6 우선 "중", S1 섹터 지표를 머리글에 쓴다(`:133`).

가늠한 바로가기 수준(R1 실측 근거):
- 로봇(22종목)·조선(`조선기자재` 17 + `선박엔진` 8 + `조선` 6)은 한 섹터가 2×2 기준 약 4~12쪽에 걸친다. 8장 캡처는 "한 섹터를 보려고 8쪽을 넘긴" 수치와 일치한다(관측과 일치하나 재현은 아님).
- 따라서 필요한 수준은 (a) 섹터 이름으로 점프, (b) 점프한 뒤에도 "지금 어느 섹터인지" 계속 보이는 표시, (c) 한 섹터만 모아 한 화면에 많이(3×3 또는 그 이상) 보는 경로다. 쪽 번호 단위 개선(Next 10칸 건너뛰기 등)은 실측상 효과가 작다.

## R6. 파일 겹침 확인 (같은 웨이브의 다른 plan과의 충돌 후보)

- 웨이브 구성(리더 전달값, 2026-12-03 — 이 조사가 직접 검증하지 않았다): **웨이브 A = t39·t40·t41이 각자 worktree에서 동시에 진행하고, t42는 A가 main에 병합된 뒤 시작한다.**
- 이 SPEC의 설계는 `ChartCell.tsx`를 건드리지 않는다(경계는 셀 안이 아니라 그리드 층의 띠로 그린다). `ChartGrid.tsx`와 `AppContent.tsx`는 건드린다.
- **정정 이력**: v0.1.0은 "t39와 `ChartGrid.tsx`에서 겹친다"고 적었으나 형제 plan을 읽지 않은 추정이었고 v0.1.1에서 철회했다. v0.2.0에서 리더가 같은 결론을 확인했다: t39는 stage 파일과 `ChartGrid.tsx`를 건드리지 않으며, 형제 plan들이 서로 반대로 가정한 부분은 틀렸다. 세 plan을 직접 읽은 결과(R9-8)와 일치한다 — `ChartGrid.tsx`를 고치는 형제 카드는 없고(t39 plan이 `ChartGrid.tsx` 무수정을 명시), 실제 겹침은 `stage.py`·`stage_service.py`·`types/stage.ts`(웨이브 A에서 t41, 이후 t42)와 `global.css`(t39)·`CHANGELOG.md`다.
- 이 카드가 건드리지 않는 형제 카드의 파일: `ChartCell.tsx`(t39), `SectorAnalysis/SectorRankingTable.tsx`(t42가 섹터 RS 1개월 방향 열을 더함 — 경로는 2026-12-03 `ls`로 확인), `StockExplorer/**`(t41·t42).
- 공유 파일은 덧붙이기 전용으로 설계한다(기존 줄 무수정, 끝에 새 줄). 병합 충돌은 리더가 푼다. 정확한 파일표는 plan.md §E·§F.

## R7. 확인하지 못한 것

- 라이브 화면에서 경계 띠의 실제 모양·여백 확인(개발 서버를 띄우지 않았다).
- F03 "27번"의 재현(어떤 필터에서 나온 값인지 모른다).
- `MarketContext`의 market·period와 그리드 스크린 시장 필터가 실제로 어긋나는 빈도.
- 중분류(161) 단위 섹터 지표 존재 여부 — 응답에는 없음을 코드로만 확인했다.
- (v0.1.1) 계획 시점에 읽어서 확정한 사실은 위 목록과 별개로 §R9에 따로 적었다.

## R8. 기존 테스트 영향 조사 (plan 단계 추가, 읽기 전용, 2026-12-03)

웨이브 4 교훈(t37이 기존 테스트를 놓침)에 따라 새 필드·prop·접근 경로가 닿는 기존 테스트를 전수 조사했다. 모두 `grep`과 파일 읽기이며 테스트는 실행하지 않았다.

### R8-1 추가 사실 (코드 근거)

| # | 사실 | 증거 |
|---|---|---|
| R8-1a | `useMarket()`은 공급자 밖에서 던진다. 비던짐 접근의 선례는 `useDataVersion()`(`DataLoadContext.tsx:189-191`) | `frontend/src/contexts/MarketContext.tsx:110-113` |
| R8-1b | `ScreenContext`는 `filters`(상태)·`results`·`applyFilters`·`updateFilters`를 노출한다. 마지막 적용값은 `lastAppliedRef`에 따로 있다 | `frontend/src/contexts/ScreenContext.tsx:8-9,25,35-36,79` |
| R8-1c | `useChartGrid`는 목록이 바뀔 때 쪽을 되돌리는 effect가 없다. `goToPage`는 `totalPages`로 자르고, 격자 크기 토글은 0쪽으로 돌아간다 | `frontend/src/hooks/useChartGrid.ts:15-33` |
| R8-1d | 주간 DB 컬럼에 `MAX10`·`MAX52`가 있다 | `my_chart/db/weekly.py:41,105` |
| R8-1e | `_load_extended_weekly_fields`(`stage_service.py:153-196`)의 호출자는 `stage_service.py:284` 한 곳이고 테스트가 직접 부르지 않는다 | `grep -rn "_load_extended_weekly_fields" tests backend my_chart scripts --include='*.py'` |
| R8-1f | `StageStock`은 `stage_service.py`의 두 곳에서 만들어진다(후보 `:359-379`, 전체 `:404-424`) | 같은 파일 |
| R8-1g | 기준선 비교 테스트는 환경 변수가 없으면 건너뛴다: `PBG_BASELINE_DIR`(`test_price_badges_api.py:134-141`), `VLD_BASELINE_DIR`(`test_value_leaders_api.py:150-157`), `DFR_BASELINE_DIR`(`test_data_freshness_api.py:210-212`). 앞 둘은 자기 키 집합(`PBG_STRIP_KEYS` `:46`, `TV_STRIP_KEYS` `:56`)을 응답에서 지운 뒤 기준선과 `==` 비교하므로 `all_stocks`에 새 키가 생기면 환경 변수를 켠 실행에서 "기존 필드가 바뀌었다"로 실패한다. DFR 비교는 기준선 키를 기준으로 순회한다(`:234`) | 위 파일·줄 |
| R8-1h | `M7.static-scan.test.ts`는 `AppContent.tsx` 소스 글자를 읽어 세 가지를 단언한다: `display: activeTab === '…' ? 'flex' : 'none'` 5개 이상, `activeTab === '…' && <` 없음, `useState.*selectedSector`·`useState.*period` 없음 | `frontend/src/components/SectorAnalysis/__tests__/M7.static-scan.test.ts:162-190` |
| R8-1i | `AppContent.test.tsx`의 `renderApp`은 `AnalysisParamsProvider > DataLoadProvider > MarketProvider > TabProvider > SelectionProvider > ScreenProvider > NavigationProvider > WatchlistProvider`를 둔다. 이 테스트는 `ChartGrid` 등을 목으로 바꾼다 | `frontend/src/components/__tests__/AppContent.test.tsx:75-90` |
| R8-1j | `tests/test_golden_baseline.py`의 stage 골든 검사는 최상위 `distribution`·`by_sector`와 그 키, 금지 문자열만 본다. `all_stocks` 키 집합은 고정하지 않는다 | `tests/test_golden_baseline.py:170-215` |

### R8-2 `ChartGrid`를 import하는 프론트 테스트

`grep -rln "ChartGrid'" frontend/src --include='*.test.tsx' --include='*.test.ts'` → 5개: `AppContent.test.tsx`(목), `ChartCellPriceBadge.test.tsx`, `ChartGrid.integration.test.tsx`, `ChartGrid.perf.test.tsx`, `ChartGrid.test.tsx`. 추가로 `AppContent`를 실제로 렌더하는 `DataFreshnessApp.test.tsx`·`ThemeFreshness.test.tsx`. `ChartGrid.test.tsx`는 도구줄을 role로 조회하지 않는다(주석 한 줄만 `toolbar`를 언급).

### R8-3 `all_stocks`·`near_52w_high`·`StageStock`을 다루는 테스트

백엔드: `backend/tests/{test_data_freshness_api,test_price_badges_api,test_stage_service,test_value_leaders_api}.py`, `tests/{test_index_prices,test_m6_gap_closure,test_period_returns,test_response_contract,test_rsr_m4_rs1m_responses,test_sag_m6_router_wiring,test_screen_codes_filter,test_screen_service,test_universe}.py`, `tests/fixtures/golden/pre-sector-ux/capture_baseline.py`. 프론트(`all_stocks`): 15개(`DataFreshnessApp`, `api/__tests__/stage.test.ts`, ChartGrid 4개, `StatusBar.visibleCount`, `StockExplorer` 계열 6개, `ThemeFreshness`, `types/__tests__/stage.test.ts`). 프론트의 새 필드는 optional이라 타입상 안전하다.

### R8-4 결론 (판단 — 실행으로 확인하지 않음)

- 수정이 확정된 기존 테스트는 `test_price_badges_api.py`·`test_value_leaders_api.py` 두 개(한 줄씩).
- `ChartGrid`가 `useMarket()`·`useScreen()`을 호출하면 `ChartGrid` 직접 렌더 테스트 4개가 깨지므로 접근 경로를 `AppContent`로 올렸다(plan.md §A.3).
- 확인하지 못한 것: 위 테스트들의 새 DOM(띠 글자)에 대한 실제 통과 여부 — run 단계 첫 작업(plan.md §E M0 기준선)과 AC-SEX-015가 판정한다. `test_data_freshness_api.py`의 기준선 비교 본문 전체, `capture_*` 스크립트의 응답 비교 방식.

## R9. 계획 시점에 읽어 확정한 사실 (v0.1.1, 2026-12-03, 읽기 전용 — plan-audit iter-1 D2·D7·D8·D9·D10 대응)

모두 `grep`·파일 읽기이며 테스트는 실행하지 않았다. 기준 커밋 `eb55199`.

| # | 사실 | 증거 |
|---|---|---|
| R9-1 | 컨텍스트 `filters`는 마지막 적용값이다. `applyFilters`가 `lastAppliedRef.current = newFilters`와 `setFilters(newFilters)`를 함께 하고, `updateFilters`는 정의만 있고 시험 파일을 뺀 프로덕션 호출처가 0이다. `clearResults`는 `filters`를 기본값으로, `lastAppliedRef`를 null로 되돌린다 | `frontend/src/contexts/ScreenContext.tsx:14,39-41,55-56,61-62`; `grep -rn "updateFilters" frontend/src --include='*.ts' --include='*.tsx' \| grep -v __tests__` → `ScreenContext.tsx`뿐 |
| R9-2 | 화면 시장 필터: `markets: MarketName[]`(`'KOSPI'\|'KOSDAQ'`), 기본 `[]`, 백엔드는 `if req.markets:`일 때만 `market IN (...)`을 건다 → 빈 배열이 전체. 분석 시장은 `'all'\|'kospi'\|'kosdaq'`이고 기본 `'all'` | `frontend/src/types/filter.ts:17,35,87`; `backend/services/screen_service.py:119-122`; `frontend/src/contexts/AnalysisParamsContext.tsx:10,37` |
| R9-3 | 주입 종목: `alreadyPresent`면 `enrichedFilterResults` 그대로, 아니면 `[masterToStockItem(injectedStock), ...enrichedFilterResults]`. `masterToStockItem`은 `sector_major: null`·`sector_minor: null`. 주입 효과는 prepend면 0쪽으로, 있는 종목이면 `floor(idx / gridSize)` 쪽으로 이동 | `frontend/src/components/ChartGrid/ChartGrid.tsx:48-67`(`:54`), `:141-146`(`:143`), `:197-221` |
| R9-4 | `MAX52` = 주봉 종가의 52봉 이동 최댓값(현재 봉 포함, 52봉 미만이면 NaN). `MAX10`도 같은 방식 | `my_chart/price.py:148-149`(`rolling(window=10/52).max()`), `my_chart/db/weekly.py:41,61`(열 이름 목록 — 두 목록이 같은 순서로 보이나 짝짓기 코드는 읽지 않음), `my_chart/analysis/sector_metrics.py:301`(주석 "`MAX52`(Close 기반)") |
| R9-5 | 격자 크기 기본값은 4. `useChartGrid`는 `goToPage`를 `totalPages`로 자르고(`:25`), 크기 토글만 0쪽으로 되돌리며(`:33`), 목록 변경 시 쪽을 되돌리는 effect가 없다 | `frontend/src/contexts/NavigationContext.tsx:20`; `frontend/src/hooks/useChartGrid.ts` 전체(44줄) |
| R9-6 | 섹터 순위 응답은 도착 전에 `null`(`sectorRanking: SectorRankingResponse \| null`, `useState(null)`), `loading` 플래그도 노출한다. `SectorRankItem`의 `rs_med?`·`nh_pct`·`stage2_pct`·`rank`는 평범한 숫자이고 `{value, reason}`는 `tv_*` 계열뿐이다 | `frontend/src/contexts/MarketContext.tsx:13-14,34-35,104`; `frontend/src/types/market.ts:124-149` |
| R9-7 | `all_stocks[]`의 TS 원소 타입은 `Stage2Candidate`(`near_52w_high?`가 `:47`) — 새 필드 `dd_52w_pct?`는 여기에 붙는다 | `frontend/src/types/stage.ts:24,47,104-108` |
| R9-8 | 형제 plan 3개(2026-12-03, 각 worktree의 미커밋 작업 사본): **t39** `SPEC-RS-READABILITY-001/plan.md` — 수정 `chart.py`·`rs_summary.py`(신규)·`chart_service.py`·`types/chart.ts`·`rsLineStyle.ts`(신규)·`ChartCell.tsx`(3곳)·`global.css`(`.chart-cell-rs` 근처)·`CHANGELOG.md`, **`ChartGrid.tsx` 무수정**. **t41** `SPEC-NEW-LISTING-GAP-001/plan.md` — 수정 `stage.py`·`stage_service.py`(`_load_extended_weekly_fields`와 두 `StageStock` 생성부)·`types/stage.ts`·`StockTable.tsx`·`test_stage_service.py`·`CHANGELOG.md`, `ChartGrid/*`는 건드리지 않는 파일. **t42** `SPEC-WEAK-BASE-LISTS-001/plan.md` — 수정 `stage.py`·`stage_service.py`·`schemas/sector.py`·`sector_ranking_service.py`·`sector_metrics.py`·`aggregate_types.py`·`types/stage.ts`·`types/market.ts`·`StockExplorer/{stockFilter.ts,StockExplorer.tsx,StockTable.tsx,stockTableColumns.ts}`·`SectorRankingTable.tsx`·`CHANGELOG.md`, M0가 `/api/stage/overview`·`/api/sectors/ranking` 응답 키 목록을 변경 전에 캡처. 셋 모두 `AppContent.tsx`·`FilterBar`·`ChartGrid.tsx`를 목록에 올리지 않았다. 개정 뒤 상태(plan-audit iter-3 확인): t41·t42 모두 `PBG_STRIP_KEYS`·`TV_STRIP_KEYS` 시험 파일 수정을 예외 행(확정)으로 올렸고, t41 plan은 병합 순서를 "순서 무관"으로 적었다 | 위 세 plan의 해당 절(줄 번호는 인용하지 않는다) |
| R9-9 | `DataFreshnessApp.test.tsx`는 `ChartGrid`를 목으로 바꾸지 않는다(`vi.mock`은 api·`lightweight-charts`·`echarts-for-react`만, `:27-117`). 스크린 목이 섹터 'P'에 종목 한 개씩 2개를 돌려주므로(`:188-198,245`) 실제 `ChartGrid`가 그려지고 띠도 그려진다. 텍스트 조회는 정확한 문자열('DB 업데이트' 다수, `:310` 'weekly fetch failed', `:325` '상태 확인 불가')이다. `ThemeFreshness.test.tsx`는 스크린 목이 `{total: 0, sectors: []}`(`:171`)라 빈 그리드이고 띠가 없다 | 위 파일·줄 |
| R9-10 | 백엔드 추가 확인(§R8-3 목록 중 이름이 빠졌던 파일): `tests/test_response_contract.py:333`은 `/api/stage/overview`의 상위 키 4개 존재만 보고, `:224-246`의 `_metric_slots`는 `{value, reason}` 두 키뿐인 dict 노드를 훑으므로 평범한 float인 `dd_52w_pct`는 대상이 아니다. `tests/test_ac_sag_037_endpoint_date_consistency.py:115-117,181-191`은 `get_stage_overview(...).as_of_date`만 쓴다. `tests/test_market_api.py:236-269`는 상위 키·분포 합계만 단언한다(`:274` `test_stage2_candidates_have_required_fields` 본문은 읽지 않았다). `tests/test_universe.py:358-363,416-429`는 `stage_service` 소스에 `"Unknown"`이 없는지와 `all_stocks`의 `sector_major`를 읽는다. `tests/test_rsr_m4_rs1m_responses.py:90-104`는 `all_stocks`·`stage2_candidates`의 RS 필드만 비교한다. `tests/test_m6_gap_closure.py:148-165`는 `trading_value`만 비교한다. `backend/tests/test_stage_service.py:82-122`는 `get_stage_overview`를 직접 부르고 종목 이름 집합만 본다. `tests/test_screen_service.py:291`·`tests/test_screen_codes_filter.py:147`·`tests/test_index_prices.py:261`은 함수 이름에 `all_stocks`가 들어간 것일 뿐 스크린·RS 라인 대상이다(스크린 서비스·RS 라인 — 이 SPEC과 무관). `tests/fixtures/golden/pre-sector-ux/capture_baseline.py`는 읽지 않았다 | 위 파일·줄 |
