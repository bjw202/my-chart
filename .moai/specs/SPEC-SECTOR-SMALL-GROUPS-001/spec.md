---
id: SPEC-SECTOR-SMALL-GROUPS-001
title: "구성 종목 5개 미만 중분류에 거래대금 그룹 지표를 내려보낸다"
version: "0.1.0"
status: draft
created: 2026-12-03
updated: 2026-12-03
author: jw
priority: P2
phase: "v-next target (card t57)"
module: "backend/services/sector_ranking_service.py, backend/routers/sectors.py, frontend/src/components/SectorAnalysis"
lifecycle: spec-anchored
tags: "sector, minor-group, trading-value, excluded, ag-5, aside"
tier: M
---

# SPEC-SECTOR-SMALL-GROUPS-001

## HISTORY

| 버전 | 날짜 | 내용 |
|---|---|---|
| 0.1.0 | 2026-12-03 | 최초 작성(plan 단계, 카드 t57). 증거는 `research.md`. 코드는 바꾸지 않았다. |

## 1. 배경과 목표

### 1.1 문제

`group_by=minor` 응답에서 구성 종목이 5개 미만인 중분류 12개(33종목)는 AG-5(`MIN_SECTOR_MEMBERS=5`)로 `data[]`·`sectors[]`에서 빠지고 `excluded[]`에 `{sector, reason: insufficient_members, count}` 세 값만 남는다. 그 결과 aside 같은 소비자는 생명보험(한화생명·미래에셋생명·삼성생명)이 함께 올랐어도 거래대금 배수를 "-배"로 본다. 대장·동반 상승도 없다. (research.md §1, §2, §5)

### 1.2 사전 확인 결과 (research.md 요약)

1. 거래대금 스냅숏(`compute_tv_snapshot`)은 작은 그룹 12개를 이미 계산한다. 값이 사라지는 곳은 응답 조인(`_apply_tv_fields`)이 `sectors[]`·`data[]`만 도는 지점이다. 새 계산은 필요 없다. (research §3)
2. "그룹 액션·동반 상승"은 이미 있다: `group_action`, `tv_breadth_5d`. 새 지표를 만들지 않는다. (research §1)
3. 순위·시총가중 수익률·초과수익률·composite는 AG-4(유효 시총 종목 5개 미만)가 걸려 AG-5를 꺼도 나오지 않는다. 카드도 이 값들은 빼기로 했다. (research §4)
4. 표 행은 `sectors[]`(non-null 실수 필드)에서 나오므로 작은 그룹을 표 행으로 넣으려면 스키마와 정렬 로직을 크게 바꿔야 한다. 제외 목록 블록이 가장 영향이 작다. (research §6.1)
5. 종목 단위 필드(`tv_rank_in_group`, `is_tv_leader`)는 작은 그룹 33종목에 이미 채워져 있다. 이 SPEC은 그룹 단위만 다룬다. (research §5)

### 1.3 목표

작은 중분류(`excluded[]`, 사유 `insufficient_members`)에도 거래대금 그룹 지표(배수·대장·1위 비중·쏠림·동반 상승·그룹 액션·비중 변화)를 표본 크기(`count`)와 함께 보낸다. 기본(대분류) 응답과 `data[]`/`sectors[]`의 키 집합·값은 바꾸지 않는다.

### 1.4 Out of Scope

- 작은 그룹의 순위, 시총가중 수익률, 초과수익률, composite 점수(AG-4/AG-5 유지).
- `MIN_SECTOR_MEMBERS` 값 변경, `compute_sector_aggregates`·`_rank_sectors` 로직 변경.
- 작은 그룹의 등가중 지표(`rs_avg`, `stage2_pct`, `nh_pct`) — 표본 1~4종목에서 0/25/33/50/100% 계단 값이라 뜻이 약하고 카드 범위 밖이다(결정 D2 선택지로만 올림).
- 새 거래대금 지표 신설, 임계값(`TvThresholds`) 변경.
- 대분류 응답, `/api/stage/*` 응답, Bump/RRG/bubble 경로.
- aside 코드 수정(저장소 밖). aside가 새 키를 읽는 일은 소비자 몫이다.
- 운영 DB·테마 캐시 쓰기, 개발 서버 기동.

## 2. 전제와 다른 카드

- t51(SectorAnalysis/MarketContext 로딩 게이트)과 t52(stage_classifier/stage_service/schemas/stage/types)는 이 SPEC보다 먼저 병합된다. run은 병합 뒤 시작하므로 M0에서 모든 파일·줄을 다시 읽는다(plan §D M0).
- 이 SPEC은 SPEC-SECTOR-MINOR-GROUPS-001(minor 전용 키 주입, REQ-SMG-004)과 SPEC-VALUE-LEADERS-001(거래대금 지표, REQ·AC-VLD)이 만든 계약 위에 얹는다. 두 SPEC의 기존 단언은 바꾸지 않는다.

## 3. 요구사항 (EARS)

- **REQ-SSG-001 (이벤트)**: `group_by=minor` 요청에서 `excluded[]` 항목의 사유가 `insufficient_members`이고 그 그룹이 거래대금 스냅숏에 있으면, 시스템은 그 항목에 `tv_leader_name`, `tv_top1_share`, `tv_concentrated`, `tv_single_member`, `tv_breadth_5d`, `tv_multiple_5d_60d`, `group_action`, `tv_share_change_1w`를 `data[]` 항목과 같은 이름·같은 값 의미로 싣는다.
- **REQ-SSG-012 (상시)**: 사유가 `excess_return_missing`인 항목(구성 5종목 이상, `data[]`에도 `rank: null`로 있는 그룹)과 `no_members` 항목에는 새 키를 싣지 않는다. 새 키의 의미는 "AG-5로 빠진 작은 그룹"에 한정한다.
- **REQ-SSG-002 (상시)**: 기본(`group_by` 미지정 또는 `major`) 응답의 `excluded[]` 항목 키 집합은 `{sector, reason, count}` 그대로다. 골든 `default-keysets.json`과 일치한다.
- **REQ-SSG-003 (상시)**: `group_by=minor`의 `data[]`·`sectors[]` 항목 키와 값, 그리고 AG-5 불변식(`data[]` 항목 `member_count >= 5`)은 바뀌지 않는다.
- **REQ-SSG-004 (금지)**: minor `excluded[]` 항목의 키 집합은 `{sector, reason, count}`와 REQ-SSG-001의 tv 키 8개로 한정된다. 순위, 수익률, 초과수익률, composite, 시총가중, 등가중 지표(`rs_avg`, `stage2_pct`, `nh_pct`) 키를 싣지 않는다.
- **REQ-SSG-005 (상시)**: 시스템은 표본 크기를 기존 `count`로 전달하고 새 표본 크기 키를 만들지 않는다(결정 D3 권장안 가정). 소표본 판별은 `count`와 `tv_single_member`를 쓴다.
- **REQ-SSG-006 (조건)**: 스냅숏에 그룹이 없거나(예: `no_members`), 일봉 DB 경로가 없거나, 계산이 예외를 내면, 시스템은 거래대금 키를 싣지 않고 기존 `excluded[]` 필드와 `data[]`/`sectors[]`를 그대로 둔다. 응답은 200이다.
- **REQ-SSG-007 (조건)**: 시스템은, 대장 칸 값이 사유(`below_liquidity_floor` 등)인 그룹을 사유 상태로 전달한다. 빈 값으로 바꾸지 않는다. (research §3: 12개 중 4개가 해당)
- **REQ-SSG-008 (이벤트)**: 프런트 제외 목록 블록은 거래대금 키가 있는 항목에 칩 영역(`data-testid="excluded-sector-tv-chips"`)을 그린다. 칩: 배수(`excluded-tv-multiple`, "1.45배" 형식), 대장(`excluded-tv-leader`, 이름 또는 사유 문구), 동반 상승(`excluded-tv-breadth`, "동반 100%"), 그룹 액션(`excluded-tv-action`, 참일 때만 "액션"), 소표본(`excluded-tv-sample`, "n={count}"), 단일 종목(`excluded-tv-single`, 텍스트 "단일", `tv_single_member`가 참일 때만). 정보는 title 속성에만 두지 않는다(hover 전용 요소 금지, M7.perf-mobile 시험 준수). 키가 없는 항목은 지금과 똑같이 그린다.
- **REQ-SSG-009 (상시)**: 기존 제외 항목 텍스트(`{sector} — {reason} (n={count})`, `excluded-sector-meta`)는 그대로 유지한다.
- **REQ-SSG-010 (상시)**: 시스템은 `SectorAnalysis`가 받은 `excluded[]`(tv 키 포함)를 `SectorRankingTable`에 그대로 넘긴다.
- **REQ-SSG-011 (상시)**: README-AI.md의 `excluded[]` 설명과 CHANGELOG.md를 이 변경에 맞춰 갱신한다.

요구사항 12개(Tier M 상한 16 이내).

## 4. 영향

| 영역 | 영향 |
|---|---|
| 응답 계약 | `group_by=minor`의 `excluded[]` 항목에 선택 키 8개 추가(추가형). 기본 응답 불변. |
| 백엔드 | `sector_ranking_service.py`(스냅숏 값을 제외 항목용으로 모음), `routers/sectors.py`(minor 전용 주입, `parent_major` 선례), 필요 시 `schemas/envelope.py`(직렬화 제외 보조 필드). |
| 프런트 | `SectorRankingTable.tsx` 제외 블록 칩, `types/market.ts` `ExcludedSector` 선택 필드. |
| 소비자(aside) | 새 키를 읽는 것은 선택. 안 읽어도 깨지지 않는다(추가형). |
| 성능 | 새 계산 없음(코드 읽기 판단, 미측정 — research §9-3). |

## 5. 미결정 사항 (사용자 결정 대기, worker_done에 질문으로 올림)

각 결정은 선택지, 권장안, 권장이 성립하는 전제를 갖는다.

### D1. 작은 그룹을 응답 어디에 싣는가

| 선택지 | 내용 | 기본 응답 영향 | 기존 소비자 영향 |
|---|---|---|---|
| (가) `data[]`에 값 null + 사유로 넣기 | 표/aside가 한 목록에서 다 읽음 | `data[]` 의미("순위 대상") 파괴, `member_count>=5` 불변식 시험 깨짐 | 큼 |
| **(나) `excluded[]` 항목에 선택 키 추가 (권장)** | 이미 "작은 그룹이 있는 곳"이다. minor일 때만 키를 얹는다 | 없음(minor 전용 주입) | 없음(키 추가) |
| (다) 별도 배열(`small_groups[]`) | 의미가 가장 깔끔 | 없음 | 소비자가 새 배열을 따로 읽어야 함, 사유 이중 표현 |

권장 (나). 전제: aside가 `excluded[]`를 "순위에서 빠진 그룹" 목록으로 읽고(README-AI.md:272 안내), 키가 늘어도 깨지지 않는다. 이 전제는 aside 코드를 못 읽어 확인하지 못했다(research §9-1). 어긋나면 (다)로 바꾼다.

### D2. 어떤 지표를, 최소 표본 몇 종목부터

- 지표 범위: **(권장) 거래대금 8개 필드 전부**(카드 지정: 배수·대장·동반 상승 + 동반 계열 1위 비중·쏠림·액션·비중 변화는 같은 스냅숏이라 추가 비용 없음) / 카드 지정 3개(배수·대장·동반 상승+액션)만 / 등가중 지표(`rs_avg`, `stage2_pct`)까지.
- 최소 표본: **(권장) 제한 없음(1종목 포함)**. 1종목 그룹은 대장이 자기 자신이므로 `tv_single_member=true`가 이미 붙는다(research §7). / 2종목 이상만 / 3종목 이상만.
- 권장 전제: 소비자가 `count`와 `tv_single_member`를 함께 읽는다. 소표본에서 동반 상승은 0/50/100 계단이고 프랜차이즈(2종목)의 `group_action=true`는 한 종목이 뒤집은 값이다. 이 해석 주의는 표지(칩의 n 표기)로 전달한다.

### D3. 표본 크기를 어떻게 알리는가

**(권장) 기존 `count` 재사용**(새 키 없음, 기본 응답 불변) / 새 키 `tv_sample_n`(스냅숏 분모 종목 수 — `count`와 다를 수 있다, research §9-4) 추가.
권장 전제: 소표본 판정에 필요한 것은 대략의 크기이고 분모 차이(정지·결측 종목)는 무시해도 된다. 분모 정확성이 필요하면 후자.

### D4. 화면 처리

**(권장) 기존 제외 블록 안에 칩 추가**(표 행·정렬·`sectors[]` 스키마 불변) / 표 행으로 넣고 "표본 부족" 표지(`SectorRankItem` 스키마 변경 + 정렬·순위 마커·`partialFallbackCount` 영향).
권장 전제: 작은 그룹은 "읽을거리"이지 순위 경쟁 대상이 아니다. 표 행 편입은 별도 SPEC 규모다.

## 6. 위험

| # | 위험 | 대응 |
|---|---|---|
| R1 | 소표본 지표 오독(동반 상승 100%가 2종목) | 칩에 n 표기, `tv_single_member` 표지, README-AI에 해석 주의 |
| R2 | 기본 응답 키 집합 변경 | minor 전용 주입, AC-SSG-002 골든 단언 |
| R3 | `TV_STRIP_KEYS` 계열 불변 시험이 새 키에 걸림 | M0에서 확인, 같은 이름 재사용이라 벗기기에 걸려 통과할 가능성이 높음(미확인) |
| R4 | t51/t52 병합으로 파일·줄이 이동 | M0 재확인 조항 |
| R5 | 칩이 제외 블록 폭을 넘김 | 시험 렌더로만 확인 가능, 실화면은 병합 후 리더 몫 |

## 7. 확인하지 못한 것

research.md §9 참조: aside 파서의 실제 동작, 칩 실렌더 폭, 성능 무영향의 실측, `count`와 지표 분모 차이, t51 게이트의 최종 모양.
