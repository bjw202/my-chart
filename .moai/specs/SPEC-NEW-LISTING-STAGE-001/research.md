# SPEC-NEW-LISTING-STAGE-001 — 사전 확인 (research.md)

> 읽기 전용 조사다. 운영 DB는 `file:...?mode=ro`로만 열었고, 서버·테마 캐시·코드는 건드리지 않았다. 기준 커밋: main `32c8772`(워크트리 t49, 브랜치 `WT-new-listing-stage`). 날짜 2026-12-03. 줄 번호는 이 커밋 기준이다(계획 문서의 `main b1ebe89` 기준 줄과 다르다 — 아래 R1 참조).

## R1. 제외 지점 (현재 main 재확인)

계획 문서는 `stage_service.py:415-419`라고 적었다. 현재 main에서는 같은 분기가 **`backend/services/stage_service.py:416-419`**다.

```
410    # Build all_stocks enriched with RS/price data. ... AC-SAG-026 — 분류 불가(SMA40/SMA10 NULL) 종목은
412    # StageStock.stage 가 non-optional int 이므로 목록에서 제외한다(0 치환 대신
413    # 완전 배제 — REQ-SAG-023).
415    all_stocks_list: list[StageStock] = []
416    for stock in raw_stocks:
417        stage_val, detail_val = classify_stage_or_none(stock)
418        if stage_val is None:
419            continue
```

- 분류 불가 판정은 `my_chart/analysis/stage_classifier.py:165-177` `classify_stage_or_none`: `SMA10` 또는 `SMA40`이 NULL이면 `(None, None)`.
- 이 제외는 우연이 아니라 **SPEC-SECTOR-AGGREGATION-001 REQ-SAG-023 / AC-SAG-026**의 의도적 설계다. 이유는 "`StageStock.stage`가 필수 정수라서"이며(코드 주석), 이 SPEC이 그 이유(스키마 제약)를 푼다.
- 같은 파일의 분포·섹터 집계(`stage_service.py:320-361`)는 분류 불가 종목을 **이미 세고 있다**: `distribution.unclassified_count`, `by_sector[].unclassified_count`, `total = stage1..4 + unclassified`. 즉 "숫자로는 22가 이미 있고 목록에서만 빠져 있다".

## R2. 제외되는 종목 수와 목록 (운영 DB 읽기 전용)

명령: 주봉 DB `Output/stock_data_weekly.db`를 `mode=ro`로 열어 최신 주차(`2026-12-02`)의 `stock_prices`에서 `SMA10 IS NULL OR SMA40 IS NULL` 조회.

```
date 2026-12-02
total rows 2539          (지수 KOSPI·KOSDAQ 2행 포함 → 종목 2537)
unclassified 22
sma10 null 6 sma40 null 22
unclassified with RS rating: 0 vol0: 0
```

22종목: 글로벌테크놀로지, 동원파츠, 래블업, 리센스메디컬, 마키나락스, 메쥬, 보원케미칼, 세미티에스, 아이엠바이오로직스, 액스비스, 에이엘로봇, 영광, 영광와이케이엠씨, 인벤테라, 인텔리빅스, 채비, 카나프테라퓨틱스, 케이피항공산업, 코스모로보틱스, 폴레드, 피스피스스튜디오, 한패스.

추가 측정(같은 22종목, 같은 날짜):

```
22 rs12m null: 22 vol>0: 22 sma10 present: 16 chg1m present: 19
```

| 사실 | 값 | 의미 |
|---|---|---|
| `SMA40` NULL | 22 / 22 | 분류 불가의 공통 원인은 40주선 없음(상장 40주 미만) |
| `SMA10` NULL | 6 / 22 | 22종목 중 6개는 10주선도 없다 → `sma50` 필드에 0.0이 나가면 **거짓 0** |
| `CHG_1M` 있음 | 19 / 22 | 3종목은 1개월 수익률도 없다 → 현재 코드는 `float(None or 0.0)`로 **0.0을 만든다**(`stage_service.py:422` 부근) |
| RS 등급 없음 | 22 / 22 | 22개 모두 `RS_12M` NULL이고 거래량 > 0 → SPEC-NEW-LISTING-GAP-001의 규칙으로 전원 `insufficient_history` |
| 거래정지(Volume 0) | 0 / 22 | 거래는 정상이다. 거래대금·RS선·낙폭은 계산할 수 있다 |

응답 건수: 현재 `all_stocks` 2,515 → 포함 시 **2,537 예상**(2,515 + 22). 일봉 `stock_meta` 행 수와 같다(R3).

## R3. 검색(screen)과 stage overview의 모집단이 다른 이유

화면 아래 "2537개 종목 검색됨"은 `frontend/src/components/StatusBar/StatusBar.tsx:27`(`${total}개 종목 검색됨`)이 그린다. 모집단은 **`/api/screen`** 이다.

- `backend/services/screen_service.py:189-192`: `SELECT ... FROM stock_meta WHERE {where_sql}`. 일봉 DB의 `stock_meta` 테이블이고 Stage와 무관하다. 운영 DB 실측 `select count(*) from stock_meta` = **2,537**.
- 반면 `/api/stage/overview`의 `all_stocks`는 주봉 DB `stock_prices` ∖ 지수에서 `classify_stage_or_none`이 None인 22개를 뺀 **2,515**다.
- 따라서 두 숫자의 차이 22 = 분류 불가 종목 수. 같은 22개다(aside 리뷰 회신 4절의 "종목 수 차이" 원인과 일치).
- 종목 탐색 탭이 활성이면 푸터는 표에 보이는 행 수(`StockExplorer.tsx:162-176` `visibleRows` → `publishVisibleCount`)를 대신 보여 준다. 즉 탭에 따라 푸터가 2,537(screen)이거나 2,515(explorer, 필터 전)가 된다. 이 SPEC 이후 둘이 같아진다.

## R4. 현재 화면의 불일치 (코드로 확인, run M0에서 관측으로 재확인)

종목 탐색의 Stage 분포 막대는 이미 5번째 칸 "미분류"(22)를 그리고(`StageDistributionBar.tsx:27,105`), 클릭하면 `stageFilter='unclassified'`가 걸린다(`StockExplorer.tsx:113-121`). 필터 술어 `isUnclassified`(`stockFilter.ts:9-11`)는 `stage == null`인 행을 통과시킨다. **그런데 `all_stocks`에 그 22행이 없으므로 "미분류" 칸을 눌러도 표가 비어 있다**(코드 추론). 이 SPEC은 이 불일치도 함께 해소한다.

## R5. t41(SPEC-NEW-LISTING-GAP-001)과의 겹침·재사용

`.moai/specs/SPEC-NEW-LISTING-GAP-001/`(status: completed, main 병합됨)을 읽었다.

| 항목 | t41이 이미 한 것 | 이 SPEC의 처리 |
|---|---|---|
| RS 결측 사유 | `StageStock.rs_missing_reason`(`halted`/`insufficient_history`/`excluded`), 판정 `_missing_reason`(`stage_service.py:485-512`), 두 생성부에 전달 | **재사용**. 포함되는 22종목은 `all_stocks` 루프(`stage_service.py:416-460`)를 그대로 지나가므로 `rs_missing_reason`이 자동으로 채워진다(R2: 전원 `insufficient_history`). 새 사유 판정 코드를 만들지 않는다 |
| RS 칸 표시 | `StockTable.tsx:141-145` `RS_REASON_TITLE`, `:456-463` 사유 span("계산 불가" + 툴팁) | **재사용**. 신규 상장주는 이미 RS 칸이 "계산 불가"로 그려진다 |
| 52W고 칸 | `near_52w_high === null` → "계산 불가" | 재사용 |
| Stage | **하지 않음**(REQ-NLG-014: "Stage 판정을 바꾸지 않는다"). 종목 목록 모집단도 건드리지 않았다 | 이 SPEC의 몫 |
| 알려진 제약 §6 | "섹터 평균 RS·버블·테마 표는 사유 필드를 읽지 않아 결측 종목의 RS를 0으로 계산" | 이 SPEC은 섹터·버블 집계에 새 종목을 **추가하지 않는다**(R6). 제약이 커지지 않는다 |

Stage에 대한 사유는 별도 필드(`stage_missing_reason`)로 둔다. 이름·모양은 `rs_missing_reason`을 따른다(선택 필드, 기본 `null`).

## R6. 계약 변경 지점과 정수 가정 전수 조사

### R6.1 서버

| 위치 | 현재 | 영향 |
|---|---|---|
| `backend/schemas/stage.py:129-130` | `stage: int`, `stage_detail: str` 필수 | `int | None`, `str | None`로 완화(기본값은 두지 않는다 — 항상 명시) |
| 같은 파일 `:131-137` | `rs_12m: float`, `chg_1m: float`, `volume_ratio: float`, `close: float`, `sma50: float`, `sma200: float` 필수 | 분류 불가 종목에 거짓 0이 나가는 필드: `sma50`(10주선, 6종목 NULL), `sma200`(40주선, 22종목 전원 NULL), `chg_1m`(3종목 NULL). `rs_12m`은 t41 결정(Q5)으로 0.0 유지 |
| `stage_service.py:420-427` | `sma50=round(float(SMA10 or 0.0),2)`, `sma200=...SMA40 or 0.0`, `chg_1m=round(float(CHG_1M or 0.0)*100,2)` | NULL이면 `None`으로 내보내도록 바꾼다(결정 D4) |
| `stage_service.py:107,131,138,146,562,594` | `[*stage2_candidates, *all_stocks]` 순회(거래대금·가격 배지·약세·베이스 주입) | 종목명 키 사전 조회라 stage 값을 읽지 않는다. 입력 `raw_stocks`는 이미 분류 불가 행을 포함한다(`stage_service.py:295` 이후 필터는 시장 필터뿐). 순회 대상 22개가 늘 뿐이다. 주입 실패 시 `missing_badges(...)` 이유 코드 결측으로 채우는 기존 분기가 있다 |
| `backend/services/sector_detail_service.py:44,173-181` | `classify_stage_or_none` → `stage_map`, `TopStockItem.stage: int | None`(이미 선택) | 변경 없음. 분모 처리 AC-SAG-026은 이 파일 소관이고 `all_stocks`와 무관하다 |
| `backend/services/sector_advanced_service.py:191-192,456` / `schemas/sector.py:111` / `sector_advanced.py:60` | `stage_detail: str | None` 이미 선택 | 변경 없음 |
| `/api/stage/overview` 외 소비자 | `grep -rn "all_stocks" backend my_chart` → `stage_service.py`, `schemas/stage.py`, `naver_theme_v2/service.py`(변수명 일치일 뿐, 무관) | 서버 내부에서 `StageOverviewResponse.all_stocks`를 읽는 다른 서비스 없음 |
| 외부 소비자 | aside 스킬(앱 밖). `/Users/byunjungwon/Dev/aside-project/MyChart-Report/feedback/2026-12-03_mychart-review.md`(앱 저장소 밖, 읽기 전용 확인) — "신규 상장 `stage: null`(t49 이후)을 기록했다" | 이미 null을 전제로 기록돼 있다. 공지 문안은 spec §6 |

### R6.2 프런트

| 위치 | 현재 | 영향 |
|---|---|---|
| `frontend/src/types/stage.ts:31-32` | `stage: number`, `stage_detail: string`(주석 "API always returns integer stage values (1-4)") | `number | null`, `string | null`. 주석 갱신 |
| `stage.ts:37-38` | `sma50: number`, `sma200: number`, `chg_1m: number`(`:35`) | `number | null`로 완화(D4). `Stage2Candidate`를 읽는 곳 전수는 아래 |
| `StockTable.tsx:99-110` `getStageBadgeClass` | `stage` 1-4 외 → `'stage-badge--s1'` | null이면 S1 색으로 그려진다 → 별도 클래스 필요 |
| `StockTable.tsx:365` | `c.stage_detail.toLowerCase().includes('entry')` | **`stage_detail`이 null이면 TypeError — 렌더가 죽는다.** 가장 위험한 한 줄 |
| `StockTable.tsx:418` | `S{c.stage}` | null이면 화면에 **"Snull"** (계획 문서 `:418`과 일치) |
| `StockTable.tsx:250-256` 정렬 | `a[sortKey] ?? ''`와 숫자 비교가 섞임 | `stage` 키를 눌러 정렬하면 null(→`''`)과 숫자가 섞여 비교 결과가 JS 규칙에 의존(`'' < 1`은 true로 평가돼 맨 앞으로 간다). "맨 뒤"는 명시 처리 필요 |
| `StockTable.tsx` `stageCellTitle`(`utils/priceBadges`) | `stage_basis`로 근거 툴팁 | `stage_basis`가 결측 이유 코드로 오므로 null stage에서도 그려진다. 단언은 run M0 관측 |
| `stockFilter.ts:9-11,45-50` | `isUnclassified`가 이미 null 허용, 정수 필터는 `c.stage !== stageFilter`로 null 제외 | **변경 불필요**(R4: 지금까지 22행이 없어 쓰이지 않았을 뿐) |
| `StageDistributionBar.tsx`, `StockExplorer.tsx:134-160` | `unclassified_count` 이미 처리 | 변경 불필요 |
| `ChartGrid.tsx:84,142-145,174,301` | `map.set(stock.code, stock.stage)`; `stock.stage ?? null` | `stageMap: Map<string, number>`의 값 타입 확인 필요(null 삽입 시 tsc 오류 가능). 시험 `ChartGrid*.test.tsx` 영향 |
| `SectorComparePanel.tsx:27,140,210` | `stage: number | null`, 표시 `row.stage != null ? row.stage : '—'` | 이미 null 허용 — "—" 표기 선례(D2가 따른다) |
| `ChartCell.tsx:484`, `SectorDetailPanel.tsx:202`, `StockBubbleChart.tsx:191-200`, `TreemapHeatmap.tsx:63,157`, `types/{sector,stock,bubble,treemap}.ts` | 이미 `number | null` | 변경 없음 — 다른 API 경로 |
| `api/__tests__/stage.test.ts`, `types/__tests__/stage.test.ts` | 계약 단언 | 영향 시험 목록(acceptance §C) |

### R6.3 분모(섹터 Stage 2 %, 시장 집계) 확인

- **서버 분모**: `distribution.total`·`by_sector[].total`은 이미 `unclassified_count`를 포함한다(`stage_service.py:336,352`, 불변식 `stage1+..+stage4+unclassified == total`, `test_stage_service.py:98-113`). `SubSectorItem.stage2_pct`(sector_detail_service)는 분류 불가를 **분모에서 제외**한다(AC-SAG-026, `test_sector_detail_service.py:182`). 모두 `all_stocks`가 아니라 `raw_stocks`/`stage_map`에서 계산한다.
  → `all_stocks`에 22행을 넣어도 **서버의 어떤 분모도 바뀌지 않는다**(코드 근거. 라이브 전후 비교는 AC-NLS-007).
- **프런트에서 `all_stocks`를 세어 분모를 만드는 곳**: `grep -rnE "all_stocks|allStocks" frontend/src` → `StockExplorer.tsx:168,304`(표·푸터 행 수), `ChartGrid.tsx:142`(code→stage·비교 표 map). Stage 2 비율을 `all_stocks`에서 직접 세는 곳은 없다. 바뀌는 것은 **표 행 수와 푸터 종목 수**(2,515 → 2,537)뿐이다.
- 시장 필터: `stage_service.py:300-306`이 `raw_stocks`를 시장으로 거른 뒤 분류 → 시장별로도 신규 상장주가 자기 시장 목록에만 들어간다.

## R7. 기존 시험 영향 전수 조사 (`grep -rn`, 명령은 progress.md §E.1)

백엔드 `all_stocks`·`stage_detail`·`unclassified`·`classify_stage_or_none` 사용 시험을 전수 확인했다. **직접 바뀌는 단언은 1곳**, 나머지는 입력에 분류 불가 행이 없으면 불변이다(run M0에서 입력 행 확인).

- 직접 변경: `backend/tests/test_stage_service.py:81-92` `test_ac_sag_026_unclassified_excluded_with_stage_none` — "결측1/결측2가 `all_stocks`에 없다" 단언이 반대로 뒤집힌다.
- 입력에 분류 불가 행이 있어 같은 파일 `:98-124`(AC-SAG-027)·`:152-175`·`:226-232`를 훑었다: AC-SAG-027 둘은 `distribution`만 보고 `all_stocks`를 안 읽어 불변. `:152-175`(`_nlr_row`)는 SMA가 전부 채워진 행이라 불변.
- 열 부재 픽스처(`test_stage_service.py:205-232`, REQ-NLG-004): SMA10/40 열은 있으나 값을 확인해야 한다(run M0 [관측]).
- **정정(감사 D2)**: 인라인 픽스처에는 SMA NULL 행이 없지만, **동결 픽스처 `tests/fixtures/frozen/aggregation-2026-08-11/weekly.db`에는 있다**. 측정(`mode=ro`): 최신 `Date=2026-08-11`, 전체 323행 중 `SMA10 IS NULL OR SMA40 IS NULL`이 **24행**. 이 픽스처를 쓰는 시험(`grep -rln "aggregation-2026-08-11" backend/tests tests`는 시험 파일 21개 + 보조 파일을 돌려준다). 그중 `/api/stage/overview`·`all_stocks`·`get_stage_overview`를 **읽는** 시험(재측정): `backend/tests/test_price_badges_api.py`, `test_weak_base_api.py`, `test_value_leaders_api.py`, `tests/test_response_contract.py`, `tests/test_period_returns.py`, `tests/test_rsr_m4_rs1m_responses.py`, `tests/test_sag_m6_router_wiring.py`, `tests/test_sectors_bubble_market_contract.py`, `tests/test_m6_gap_closure.py`. 이들은 `all_stocks`가 24행 늘어난다. 나머지 12개(`test_bubble_*`, `test_ac_sag_*`, `test_sector_aggregation`, `test_golden_baseline`, `test_aggregation_fixture` 등)는 이 응답을 읽지 않는다. 단언이 전체 행 수·키 집합·전 종목 순회면 영향이 있어 M0에서 파일별로 실제 실행해 확정한다(plan R-3·acceptance §C). `test_sector_explore_api.py:82`의 `None, None`은 다른 열이다.
- 동결 기준선(`PBG_BASELINE_DIR`·`VLD_BASELINE_DIR`) 비교는 환경 변수가 있을 때만 돌고, 기준선이 변경 전 종목 집합이면 신규 포함 행 때문에 비교가 깨진다 → plan 위험 R-3.
- 프런트 시험: `Stage2Candidate`를 만드는 픽스처는 그대로 컴파일돼야 한다(필드를 `| null`로 넓히는 것은 기존 값을 거부하지 않는다). `isUnclassified`/`StockTable`/`StockExplorer`/`ChartGrid` 계열 시험 파일 목록은 acceptance §C.

## R8. 결론

1. 제외는 의도적 설계(REQ-SAG-023)이며 "stage가 필수 정수"라는 스키마 제약이 이유다. 스키마를 `| None`으로 풀면 제외 분기를 지울 수 있다.
2. 서버 분모는 이미 분류 불가를 올바르게 다룬다. `all_stocks` 포함은 분모를 바꾸지 않는다.
3. 실제 위험은 프런트 3곳(`StockTable.tsx:365` TypeError, `:418` "Snull", `:250` 정렬)이다.
4. RS 결측 사유(t41)는 그대로 재사용한다. Stage 사유만 새로 둔다.
5. 정수 가정이 있는 곳은 이 한 API(`/api/stage/overview` `all_stocks`) 계약과 그 프런트 소비자뿐이다.

## R9. 감사 정정 기록

- `chg_1m` 생성 줄은 `stage_service.py:425` 부근이다(R2·R6.1의 `:422`는 ±3 오차).
- 회귀 기준선 목록 파일은 이 워크트리가 아니라 기본 체크아웃에 있다: `/Users/byunjungwon/Dev/my-project-01/my_chart/.moai/state/verify/9fda51a9-w6/t46-fail-set.txt`(읽기 전용, 존재 확인함).
- 신규 상장 판정 정의: 현재 측정에서 `SMA10`만 NULL이고 `SMA40`은 있는 종목은 0건(22건 전원 `SMA40` NULL).
- 분류된 종목 중 `CHG_1M` NULL은 0건(2026-12-02 측정; 분류 가능 2,515종목 기준).
