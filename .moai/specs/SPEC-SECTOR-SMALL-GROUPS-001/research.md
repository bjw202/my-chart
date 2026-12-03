# SPEC-SECTOR-SMALL-GROUPS-001 research (읽기 전용 사전 확인)

> 기준: main 4a23a86, 워크트리 `/Users/byunjungwon/orca/workspaces/my_chart/t57`(브랜치 WT-small-minor-groups), 2026-12-03.
> 측정 방식: 운영 DB(`Output/stock_data_daily.db`, `stock_data_weekly.db`)를 **스크래치 디렉터리로 복사한 사본**에 서비스 함수를 직접 호출했다. 서버 기동 없음, 운영 DB·테마 캐시 쓰기 없음. 파이썬은 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python -I`, `sys.path` 맨 앞에 이 워크트리를 넣었다. 호출 스크립트 원본은 같은 폴더의 `evidence-probe1/2/3-*.py`(경로는 측정 당시 스크래치 경로 고정).
> 이 문서의 모든 줄 번호는 main 4a23a86 기준이다. run M0에서 병합된 main으로 다시 읽는다(plan §G.1).

## §1 결론 요약

1. **거래대금 지표는 작은 그룹에서도 이미 계산되고 있다.** `compute_tv_snapshot(..., group_level="minor")`의 `group_metrics`는 161개 중분류 전부(12개 작은 그룹 포함)를 담는다(§3 출력 1). 값이 사라지는 곳은 계산이 아니라 **응답 조인**이다: `sector_ranking_service._apply_tv_fields`(`backend/services/sector_ranking_service.py:62-89`(필드 복사는 `_apply_group_metrics` 46-59))가 `response.sectors`와 `response.data`만 순회하는데, 작은 그룹은 AG-5로 두 배열에 없고 `excluded[]`에만 있다.
2. **"그룹 액션(동반 상승)"은 앱에 이미 있다.** `GroupTvMetrics.breadth`(5일 +5% 이상 종목 비율 = 동반 상승), `multiple`(5일/60일 거래대금 배수), `action`(breadth ≥ 50% 그리고 multiple ≥ 1.3)이다(`my_chart/analysis/trading_value_metrics.py:116-134, 298-420`). aside 보고서 §7이 쓰는 기준(동반 상승 50% 이상·배수 1.3배 이상)과 앱 기본 임계(`TvThresholds`, 같은 파일 45-56행)가 같다. 새 지표를 만들 필요가 없다.
3. **종목 단위 필드(stage 응답의 `tv_rank_in_group`·`is_tv_leader`)는 작은 그룹에서도 채워진다**(§3 출력 3: 작은 그룹 33종목 전부 `per_stock`에 있음).
4. 응답 `excluded[]` 항목은 `{sector, reason, count}`뿐이다(`backend/schemas/envelope.py:140-145`). 프런트 표는 `sectors[]`로 그려지고(`SectorAnalysis.tsx:155-185`) `sectors[]` 항목은 순위·수익률·composite가 non-null float을 요구한다(`sector_ranking_service._rank_item`). 그래서 작은 그룹을 표 행으로 넣는 길은 스키마 영향이 크다(§6).

## §2 증거 1 — 작은 그룹 12개 (카드 수치와 일치)

명령: `python -I evidence-probe1-universe.py` (발췌)

```
date 2026-12-03 data 149 sectors 149 excluded 12
universe 161 small 12
1 디스플레이_패널 ['LG디스플레이']
2 메모리반도체 ['삼성전자', 'SK하이닉스']
2 배터리셀 ['LG에너지솔루션', '삼성SDI']
2 비메모리_Foundry ['쏘닉스', 'DB하이텍']
2 프랜차이즈 ['교촌에프앤비', '더본코리아']
3 라면 ['삼양식품', '오뚜기', '농심']
3 방사성의약품 ['듀켐바이오', '퓨쳐켐', '셀비온']
3 생명보험 ['한화생명', '미래에셋생명', '삼성생명']
3 식자재_유통 ['CJ프레시웨이', '현대그린푸드', '보라티알']
4 농기계 ['대동', '대동기어', 'TYM', '아세아텍']
4 자동차부품_대형사 ['한온시스템', '현대모비스', 'HL만도', '현대위아']
4 자동차부품_타이어 ['한국타이어앤테크놀로지', '넥센타이어', '다이나믹디자인', '금호타이어']
excluded: [(... 12건 모두 'insufficient_members', count 위 크기와 같음)]
```

크기 1·2·2·2·2·3·3·3·3·4·4·4, 합 33종목 — 카드 수치와 일치. 응답 `data` 149 + `excluded` 12 = 161(전체 중분류). `group_by=minor` 현재 응답에서 작은 그룹이 가진 값은 `sector`·`reason`·`count` 셋뿐이다.

## §3 증거 2 — 거래대금 스냅숏은 12개 그룹을 이미 계산한다

명령: `python -I evidence-probe2-tv-and-aggregates.py` (발췌, 값은 소수 둘째 자리)

```
snapshot groups 161 small present 12
그룹              n  leader                         top1%  single conc  breadth% mult   action  share_chg(%p)
디스플레이_패널    1  LG디스플레이                    100.0  True   False 100.0   0.82   False   -0.01
메모리반도체      2  SK하이닉스                       62.6   False  False 100.0   0.95   False   -1.32
배터리셀          2  삼성SDI                          74.94  False  False 100.0   0.73   False   -2.76
비메모리_Foundry  2  DB하이텍                         96.44  False  True  100.0   0.41   False   -0.05
프랜차이즈        2  below_liquidity_floor            78.45  False  False  50.0   2.5    True     0.0
라면              3  삼양식품                         89.52  False  True    0.0   1.07   False   -0.02
방사성의약품      3  below_liquidity_floor            41.71  False  False 100.0   0.55   False    0.0
생명보험          3  삼성생명                         70.63  False  False 100.0   1.45   True     0.2
식자재_유통       3  below_liquidity_floor            93.16  False  True   33.33  1.13   False   -0.0
농기계            4  below_liquidity_floor            42.42  False  False  25.0   0.72   False    0.0
자동차부품_대형사 4  현대모비스                       70.38  False  False  75.0   1.12   False    0.06
자동차부품_타이어 4  한국타이어앤테크놀로지           82.94  False  True    0.0   1.17   False    0.03
```

- 카드가 든 사례: **생명보험(한화생명·미래에셋생명·삼성생명)은 배수 1.45배·동반 상승 100%·그룹 액션 참·대장 삼성생명(비중 70.6%)** 으로 이미 계산돼 있다. aside가 "-배"를 본 이유는 값이 없어서가 아니라 응답에 실리지 않아서다.
- 주목할 값: 대장 칸이 `below_liquidity_floor`(1위의 5일 평균 거래대금 < 50억 하한)인 그룹이 4개다. 값이 아니라 **사유**로 온다 — 화면·계약이 사유를 처리해야 한다.
- 소표본 값의 성질(§5 표 참고): 2종목 그룹의 동반 상승은 0·50·100 세 값뿐이고, 프랜차이즈의 `action = True`는 두 종목 중 한 종목이 +5%를 넘어서 생긴 값이다.

## §4 증거 3 — 집계(AG-4/AG-5/순위) 경로에서 무엇이 되는가

같은 명령의 후반부(`compute_sector_aggregates(..., apply_min_members=False, group_level="minor")`):

```
aggs 161 excluded [... 12건 모두 'excess_return_missing' ...]
자동차부품_타이어 n 4 capw False ret1w None insufficient excess1w None rank None rs_avg 45.46 stage2 0.0 nh 0.0
생명보험          n 3 capw False ret1w None insufficient excess1w None rank None rs_avg 88.73 stage2 33.33 nh 0.0
... (12개 모두 capw False, 시총가중 수익률 insufficient, 초과수익률 None, rank None)
```

- AG-5를 꺼도 작은 그룹의 **시총가중 수익률은 나오지 않는다**(AG-4: 유효 시총 종목 5개 미만 → `insufficient`, `my_chart/analysis/sector_metrics.py:57-60, 370-510`). 그러므로 초과수익률·rank·composite는 이 카드로 풀 수 없다 — 카드도 "순위·시총가중처럼 표본이 필요한 값은 지금처럼 뺀다"고 했다.
- 등가중 값(`rs_avg`·`stage2_pct`·`nh_pct`)은 집계 경로에서 계산된다(생명보험 `stage2_pct` 33.33 등). 표본 1~4종목의 이 값들은 0/25/33/50/100% 같은 계단 값이다. 카드의 지정 범위(거래대금 배수·대장·동반 상승)에는 없다.
- `excess_return_missing`은 위 호출 결과 쪽의 이유다. 현재 응답(AG-5 적용)에서는 `insufficient_members`가 먼저 걸려 `excluded[]`에 들어간다. 집계 단계의 `excluded` 분기: `sector_metrics.py:931-938`(`no_members` 0명, `insufficient_members` `< MIN_SECTOR_MEMBERS`), 순위 단계: `_rank_sectors` 593-651행(초과수익률 결측 → `excess_return_missing`, 이 경우 집계 항목은 `data[]`에 `rank: null`로 남는다).

## §5 증거 4 — 응답 표면별 "있다/없다" (현재, group_by=minor)

| 값 | 작은 그룹 12개 현재 응답 | 큰 그룹(5종목 이상) | 근거 |
|---|---|---|---|
| `sector`·`reason`·`count` | 있음(`excluded[]`) | — | `ExcludedSectorModel` |
| `rank`·`rank_change`·`composite_score` | 없음 | 있음 | `data[]`·`sectors[]`에 항목이 없다 |
| 수익률 1w/1m/3m, 초과수익률 | 없음 | 있음 | 〃 (AG-4 때문에 AG-5를 꺼도 없음, §4) |
| 시총가중 관련(`cap_weighted_available`, `effective_n`) | 없음 | 있음 | 〃 |
| `tv_multiple_5d_60d`(배수) | **없음** (계산은 됨, §3) | 있음 | `_apply_tv_fields`가 `data[]`·`sectors[]`만 순회 |
| `tv_leader_name`·`tv_top1_share`·`tv_concentrated`·`tv_single_member` | **없음** (계산은 됨) | 있음 | 〃 |
| `tv_breadth_5d`(동반 상승)·`group_action` | **없음** (계산은 됨) | 있음 | 〃 |
| `tv_share_change_1w` | **없음** (계산은 됨) | 있음 | 〃 |
| `rs_avg`·`stage2_pct`·`nh_pct`(등가중) | 없음 (집계 경로에서는 계산됨, §4) | 있음 | 〃 |
| `rs_1m_med` 등 RS 1M | 없음 | 있음 | `apply_sector_rs_1m`이 `aggregates`만 대상 |
| 종목 단위 `tv_share_in_group`·`tv_rank_in_group`·`is_tv_leader`(`/api/stage/overview?group_by=minor`) | **있음** — 작은 그룹 33종목 전부 | 있음 | `snapshot.per_stock` 33/33 (아래 출력) |
| 섹터 상세 `/api/sectors/{name}/detail?group_by=minor` | **응답함** — 생명보험 `top_stocks` 3종목(`stock_meta` 직접 조회, AG-5 무관) | 응답함 | `sector_detail_service.py:68-120` |

종목 단위·상세 확인 명령: `python -I evidence-probe3-stage-detail.py`

```
small stocks 33 in per_stock 33
한화생명 share 6.1 rank 3 leader False
미래에셋생명 share 23.3 rank 2 leader False
삼성생명 share 70.6 rank 1 leader True
detail top_stocks ['미래에셋생명', '삼성생명', '한화생명']
```

즉 **종목 단위 응답은 이미 작은 그룹을 지원**하고, **그룹 단위 응답만** 작은 그룹을 빠뜨린다.

## §6 응답 계약과 소비자

### 6.1 `excluded[]` / `data[]` / `sectors[]` 소비 지점 (코드 읽기)

- 백엔드 소비: `get_sector_ranking`은 `backend/routers/sectors.py:74` 한 곳에서만 불린다(grep: `get_sector_ranking(` 호출 1곳). 응답 `excluded`는 `envelope_fields(excluded=agg.excluded)`(`sector_ranking_service.py:239`)로 실린다.
- 프런트 소비: `SectorAnalysis.tsx:233`(`sectorRanking?.excluded`) → `SectorRankingTable.tsx:458-475`(제외 목록 렌더, `{sector} — {reason} (n={count})`), `SectorAnalysis.tsx:241, 370-374`(선택 섹터가 제외 대상이면 안내문). `data[]`는 `SectorAnalysis.tsx:157`에서 `sectors[]`와 **이름으로 조인**해 기간별 rank를 덮어쓴다(`d.rank != null`일 때만).
- 표 행의 원천은 `sectors[]`다. `SectorRankItem`은 `returns`·`excess_returns`·`composite_score`·`rank`를 non-null float으로 요구한다(`_rank_item`). 작은 그룹을 표 행으로 넣으려면 이 스키마와 정렬·순위 마커·`partialFallbackCount` 계산(`SectorAnalysis.tsx:187-189`)을 함께 바꿔야 한다.
- `data[]` 항목 쪽에서 작은 그룹을 받을 수 있는지: `data[]`는 "순위가 매겨진 섹터 + `excess_return_missing`으로 `rank: null`인 큰 섹터"만 담는다. 기존 시험이 `data[]` 항목의 `member_count >= 5`를 전역 불변식으로 단언한다(`backend/tests/test_group_by_api.py:366-367`).
- aside 쪽: aside 코드는 이 저장소 밖이라 읽지 못했다. **관측 가능한 사실만**: aside 보고서 §4 표는 "섹터 거래대금 60일 대비" 열에 미래에셋생명(생명보험)을 `-배`로 적었고(§8 I26 원문 "생명보험(삼성생명·미래에셋생명·한화생명)이 함께 올랐지만 그룹 판정에서 빠짐"), README-AI.md는 "구성 종목 5개 미만 그룹은 `excluded[]`에 `insufficient_members`로 들어간다"(README-AI.md:272)고 aside 같은 소비자에게 안내한다. 즉 소비자는 `excluded[]`를 "순위에서 빠진 그룹" 목록으로 읽도록 안내받았고, `data[]`는 순위 대상 목록으로 읽는다. → `excluded[]` 항목에 **필드를 더하는** 방식은 기존 파서를 깨지 않지만(키 추가), 작은 그룹을 `data[]`로 옮기면 "`data[]` = 순위 대상" 가정과 충돌한다. 이 가정은 확인하지 못했다(§9).

### 6.2 기본 응답 키 집합 골든

- `tests/fixtures/golden/minor-groups/default-keysets.json`의 `sectors_ranking.excluded_item_keys`(캡처 2026-12-03)와 `backend/tests/test_group_by_api.py:131-147`이 **기본(대분류) 응답의 `excluded[]` 항목 키 집합**을 고정한다. `ExcludedSectorModel`에 필드를 더하면 기본 응답에도 키가 생겨 이 골든이 깨진다. 선례: SPEC-SECTOR-MINOR-GROUPS-001 REQ-SMG-004는 `group_by=minor`일 때만 `parent_major`를 라우터가 JSON dict에 얹어 기본 키 집합을 지켰다(`backend/routers/sectors.py:76-84`).
- 같은 이유로 `tests/test_response_contract.py:155-162`(`excluded`가 배열이고 키가 항상 있음), `tests/fixtures/golden/pre-sector-ux/ranking-current.json`도 영향권이다(기본 응답 불변이면 영향 없음).

## §7 표본 크기별 "뜻이 있는가"

| 값 | 1종목 | 2종목 | 3~4종목 | 판단 |
|---|---|---|---|---|
| 대장(`tv_leader_name`)·1위 비중(`tv_top1_share`) | 자명(자기 자신, 100%). `tv_single_member = true`로 이미 표시됨 | 1위 비중이 50~100% 사이. 뜻 있음 | 뜻 있음 | 포함. 1종목은 `single_member` 표지로 구분 |
| 쏠림(`tv_concentrated`) | 정의상 거짓(`single_member`면 거짓) | 1위 ≥ 80%면 참(비메모리_Foundry 96%) | 뜻 있음 | 포함 |
| 배수(`tv_multiple_5d_60d`) | 그 종목 자신의 5일/60일 비율 | 두 종목 합산 비율 | 합산 비율 | 포함 — 합계 기반이라 표본이 작아도 정의가 안정적 |
| 동반 상승(`tv_breadth_5d`) | 0 또는 100 | 0·50·100만 가능 | 0·25·33·50·67·75·100 | **포함하되 `count`와 같이 읽어야 한다.** 표본이 작을수록 한 종목이 값을 뒤집는다 |
| 그룹 액션(`group_action`) | 종목 하나의 동반 상승×배수 | 한 종목이 뒤집음(프랜차이즈) | 두 종목 이상 동의 필요(3종목 → 67%·100%만 50% 통과) | 포함하되 소표본 주의를 표시 |
| 비중 변화(`tv_share_change_1w`) | 정의상 시장 내 점유 변화로 뜻 있음 | 〃 | 〃 | 포함 (분모는 U(m) 전체이므로 표본 크기와 무관) |
| 시총가중 수익률·초과수익률·rank·composite | 표본 부족(AG-4/5) | 〃 | 〃 | **제외** (카드와 같음) |
| 등가중 `stage2_pct`·`rs_avg`·`nh_pct` | 0/100 계단 | 0/50/100 | 5단계 이하 | 이 카드 범위 밖(§1.4). 결정 D2 선택지로만 올림 |

이 표의 "1종목은 자명" 판단은 **코드 읽기 + §3 출력**(디스플레이_패널 `single True`, top1 100.0)으로 확인했다.

## §8 기존 시험 영향 전수 조사 (grep)

명령(모두 이 워크트리):

```
grep -rn "insufficient_members\|MIN_SECTOR_MEMBERS\|apply_min_members\|\[\"excluded\"\]\|\.excluded\b\|excluded=" backend/tests tests --include='*.py'
grep -rn "excluded" frontend/src ... (파일 목록: 아래)
```

### 8.1 백엔드 (이 카드의 권장 구현 = 대분류·기본 응답 불변, `group_by=minor`의 `excluded[]` 항목에만 키 추가)

| 시험 | 줄 | 단언 | 권장안에서 바뀌는가 |
|---|---|---|---|
| `backend/tests/test_group_by_api.py` | 131-147 | 기본 응답 키 집합 골든, `excluded[0].keys() == excluded_item_keys` | **불변이어야 한다** — 이 SPEC의 AC-SSG-002가 감시 |
| 〃 | 354-374 (AC-SMG-004) | minor: 4명 그룹이 `excluded[]`에 있고 `reason == insufficient_members`, `count == 4`, `data[]`의 `member_count >= 5`, 대분류 `excluded[]` 사유 조성 | **불변** — 추가 키는 단언을 깨지 않는다 |
| 〃 | 415-420 (AC-SMG-006) | kospi·1w minor: KOSDAQ 전용 그룹이 `excluded[]`에 있고 `reason in (no_members, insufficient_members)` | 불변 |
| `tests/test_response_contract.py` | 155-162 | `excluded`가 배열이고 키가 항상 존재 | 불변 |
| `tests/test_sag_m6_router_wiring.py` | 233-238, 262-277 | kospi `excluded[]` 이름·사유 집합, `apply_min_members=False` 되돌림 변형이 `insufficient_members`를 없앰 | 불변 — 집계 코어(`apply_min_members`)를 바꾸지 않는다 |
| `tests/test_sector_ranking_sectors_unify.py` | 169 | 합성 DB에서 `SMALL`이 `resp.excluded`에 있음(`e.sector`) | 불변 |
| `tests/test_sector_history_provisional.py` | 179-180 | 표 응답 `excluded`에 `(_SMALL, "insufficient_members")` | 불변 |
| `tests/test_sector_history_rank_alignment.py` | 223-224, 246 | `SMALL == insufficient_members`, Bump `excluded == []` | 불변(Bump 경로는 건드리지 않는다) |
| `tests/test_universe.py` | 433 | `apply_min_members=False` 호출의 이름 집합 | 불변 |
| `tests/test_sector_rrg.py` | 63, 105, 317-319 | RRG `result.excluded` (다른 타입) | 무관 |
| `backend/tests/test_bubble_ranking_parity.py` | 20 | AG-5 때문에 봉투에만 있는 섹터 메모 | 불변 |
| `tests/test_sector_group_by.py` | 156-179, 190-202, 50-75 | AC-SMG-011 `compute_tv_snapshot` 호출 횟수 `{"map":5,"agg":2,"tv":1}`, AC-SMG-023 서비스 직접 호출 | **불변이어야 한다**: 스냅숏을 두 번째로 계산하면 깨진다(AC-SSG-003이 감시) |
| `backend/tests/test_stage_30w_api.py:356`, `tests/test_response_contract.py:272`, `tests/test_sector_metrics.py:22`, `tests/test_rsr_m4_rs_med.py` | — | `get_sector_ranking` 직접 호출(서비스 반환 타입 의존) | 불변 — 반환 타입을 바꾸지 않는다. §6.1의 "호출 지점 1곳"은 프로덕션 코드(라우터)에 한정한 말이다 |
| `backend/tests/test_value_leaders_api.py` | 56-67, 95 | `TV_STRIP_KEYS` — stage·ranking 응답에서 tv 필드를 **벗겨** 불변을 비교 | **확인 필요(M0)**: minor `excluded[]`에 tv 키가 생기면 `_strip_tv`가 벗기는 키 이름과 같아 같은 이름을 재사용하는 안(D2-A)은 이 벗기기에 걸려 자연스럽게 통과한다. 새 이름을 쓰는 안은 `TV_STRIP_KEYS` 확장 행이 필요하다 |
| `tests/fixtures/golden/minor-groups/default-keysets.json`, `tests/fixtures/golden/pre-sector-ux/ranking-current.json` | — | 기본 응답 키 집합 | 불변이어야 한다 |
| `backend/tests/test_stage_service.py`, `backend/tests/test_sector_explore_api.py`, `test_weak_base_api.py`, `test_price_badges_api.py` | — | stage 응답 키 집합(`PBG_STRIP_KEYS`·`BASE_KEYS`) | 불변(stage 응답을 바꾸지 않는다) |

### 8.2 프런트엔드

| 파일 | 줄 | 내용 | 바뀌는가 |
|---|---|---|---|
| `components/SectorAnalysis/__tests__/SectorRankingTable.m4.test.tsx` | 162-197 | `excluded-sectors` 영역: 섹터명·사유·종목수 텍스트, 빈 배열이면 렌더 안 함 | 기존 `excluded-sector-meta` 텍스트(`— {reason} (n={count})`)를 **그대로 두고** 칩을 별도 요소로 더하면 불변 |
| `.../M7.regression-gate.test.tsx` | 251-270 | `excluded-sectors` 텍스트에 `순위 대상 제외 (1)` 포함 | 불변 |
| `.../SectorAnalysis.m4.test.tsx` | 14, 169-171 | `excluded` 봉투 픽스처 → `excluded-sectors` 렌더 | 불변 |
| `.../SectorAnalysis.minor.test.tsx` | 81-88, 156 | minor 모드 `excluded` 픽스처 → 안내 경로 | 불변 |
| `frontend/src/components/StockExplorer/__tests__/M7.perf-mobile.test.tsx` | 170-185 | 제외 블록 렌더 + `hoverOnlyElements == []` 단언 | 칩이 title 전용 정보면 안 된다(REQ-SSG-008 제약) |
| `.../SectorAnalysis.keepmounted.test.tsx`, `SectorRankingRs1m.test.tsx`, `BumpChart.m4.test.tsx`, `common/__tests__/asof-screens.test.tsx` | — | `excluded: []` 또는 `excluded-sectors` 부재 단언 | 불변 |
| `types/market.ts:162-167`(`ExcludedSector`) | — | 시험의 `ExcludedSector[]` 타입 | 선택 필드만 더하면 tsc 영향 없음(tsconfig.test.json이 모의 타입을 검사하므로 AC에 tsc 0건) |

결론: 권장안(spec §5 D1(나, 확정), 추가형)에서는 **기존 시험 수정이 필요 없을 것으로 예상**하지만, 계약을 지키는 감시 단언(키 집합 골든·AG-5 불변식)을 새 AC로 건다. 예외로 수정이 필요해질 가능성이 있는 한 곳은 `test_value_leaders_api.py`의 `TV_STRIP_KEYS`(M0 확인) 하나뿐이라 acceptance §2.3 예외 행에 처음부터 올린다.

## §9 확인하지 못한 것

1. aside 파서가 `data[]`·`excluded[]`를 정확히 어떻게 읽는지 — aside 코드는 저장소 밖이다. 위 §6.1은 보고서 문구와 README-AI 안내문에서 추정한 것이다.
2. 화면: 작은 그룹 12개를 제외 목록 안에 칩으로 보여 줬을 때의 실제 렌더 폭·가독성(개발 서버를 띄우지 않았다). run에서 시험 렌더로만 확인하고, 화면 확인은 병합 후 리더 몫이다.
3. `compute_tv_snapshot`의 응답 시간 증가 — 새 계산이 없고 같은 스냅숏의 `group_metrics`를 더 읽을 뿐이라 증가가 없다고 **코드 읽기로 판단**했다. 측정하지 않았다.
4. 상한 분모: `count`(= 필터 후 구성원 수)와 동반 상승·배수의 실제 분모(r5 유효·정지 아님, avg5·avg60 둘 다 있는 종목)는 다를 수 있다. 표본 수 표시를 `count` 재사용으로 하면 이 차이가 가려진다(D3, 확정: spec §5).
5. t51이 `SectorAnalysis.tsx`에 넣는 로딩 게이트의 정확한 모양 — 병합 전이라 읽지 못했다. 이 SPEC은 권장안에서 `SectorAnalysis.tsx`를 수정하지 않는다.
