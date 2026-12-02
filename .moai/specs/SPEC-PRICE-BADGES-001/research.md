# SPEC-PRICE-BADGES-001 조사 기록

> 이 문서는 plan 단계에서 실행한 읽기 전용 조사의 명령과 결과다. 원문이 이 문서에 그대로 있는 것은 "원문", 세션 초반에 관측했지만 원문을 보존하지 못한 것은 "관측 요약(원문 미보존)", 실행하지 않은 것은 **미검증**으로 표시한다. 임시 스크립트는 세션 스크래치 디렉터리(`/private/tmp/claude-501/-Users-byunjungwon-orca-workspaces-my-chart-t36/c7e9c422-4c4b-4424-94ba-ecaa934b2024/scratchpad/`의 `dist.py`, `dist2.py`, `dist3.py`, `dist.json`)에 있으며 산출물이 아니다. 운영 DB는 `file:…?mode=ro&immutable=1`로만 열었고 쓰기는 없다.

## 1. 대상 DB 위치

- 실제 DB: `/Users/byunjungwon/Dev/my-project-01/my_chart/Output/stock_data_weekly.db`, `stock_data_daily.db`(주 체크아웃). 이 worktree에는 없다.
- 카드 원문의 `daily.db.db`는 0바이트 파일이며 실제 일봉 DB가 아니다(경로 오기).
- 인덱스(읽기 전용 질의, 원문): 주봉 `idx_stock_prices_date`, `idx_stock_prices_name`, 복합 PK. 일봉 `idx_daily_date`, `idx_daily_name`, 복합 PK. 행 수 주봉 832,847, 일봉 1,672,487. `journal_mode` 둘 다 `delete`.

## 2. 코드 사실 (현재 트리 `2e4e550`에서 직접 읽음)

| 주장 | 근거(파일:행) |
|------|---------------|
| 분류기 구성요소는 `StageResult` | `my_chart/analysis/stage_classifier.py:32-45` |
| 기울기는 `SMA40.pct_change(16)`, 창 16주 | `my_chart/price.py:143`(`4*months`), `SMA40_Trend_4M` |
| SMA30은 주봉 롤링 30, 기울기 열 없음 | `my_chart/price.py:138` |
| 일봉 FromSMA50 단위 % | `my_chart/db/daily.py:233` `(Close-SMA50)/SMA50*100` |
| FromSMA50을 읽는 비테스트 실행 코드 없음 | grep으로 확인(`daily.py`의 기록 경로만). 문서·과거 SPEC 10개 파일(`SPEC-RS-LINE-001`, `SPEC-TOPDOWN-001`, `SPEC-WEB-001` research.md, `SPEC-SMA5-FILTER-001` 5개 파일, `.moai/project/tech.md`, `stock-rl-plan/db-enhance-requirement.md`)의 언급과 테스트 픽스처는 제외 — `grep -rl FromSMA50 --include='*.md' .` 결과 |
| 동결 픽스처 `weekly.db`에는 `SMA30` 열이 없다 | `tests/fixtures/frozen/aggregation-2026-08-11/weekly.db`를 읽기 전용으로 열어 `PRAGMA table_info` 확인: `SMA30` False, `SMA10` True, 385개 날짜(2020-01-03~2026-08-11) |
| 이 worktree에는 `.venv`가 없다 | `ls .venv` 출력 없음. 주 체크아웃에는 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python`이 있다 |
| `chg_3m`은 이미 % 단위 | `backend/services/stage_service.py:43-45`(`_pct`), `:317`, `:362` |
| `sma50`·`sma200` 응답 필드는 주봉 SMA10·SMA40 | `stage_service.py:320-321`, `:340-342`, `:365-366` |
| 응답 모델에 기울기·이격 필드 없음 | `backend/schemas/stage.py:38-70` |
| 라우터는 `WEEKLY_DB_PATH`·`DAILY_DB_PATH`를 복사해 가진다 | `backend/routers/stage.py:6-31` |
| 차트는 이미 주봉 SMA30 선을 그린다 | `backend/services/chart_service.py:164,176`, 커밋 `fd5f11f` |
| 격자 `anchor`는 일수 기준 | `my_chart/analysis/weekly_grid.py:162`, `WeeklyGrid`는 `dates`/`latest`/`history`(`:64-70`) |
| 필수 열 누락 시 DROP·전체 재수집 | `my_chart/db/weekly.py:78` `_REQUIRED_COLS`, `:87-90`(`DROP TABLE IF EXISTS stock_prices`), 주석 `:76-77`("전체 재수집이 유일한 백필 경로") — 작성 마지막에 다시 읽어 확인 |
| 날짜 관용구 가드 | `tests/test_consumer_dates.py:150-173`(allowlist 상한 5) |

주봉 픽스처 중 `SMA30` 열이 **없는** 파일(`grep "SMA20 REAL, SMA40 REAL"`, 원문): `tests/conftest.py`, `tests/test_market_breadth.py`, `tests/test_stage_classifier.py`, `tests/test_sector_history_consistency.py`, `tests/test_meta_service.py`, `tests/test_consumer_dates.py`, `tests/test_rsr_m4_stock_meta_rs1m.py`, `tests/test_market_api.py`, `backend/tests/test_stage_service.py`, `backend/tests/test_minervini_template.py`, `backend/tests/test_sector_detail_service.py`(11개). `SMA30` 열이 **있는** 파일: `tests/test_chart_service.py`뿐(`my_chart/db/weekly.py`는 정의 본체).

## 3. SMA30 4주 기울기 방법의 타당성

방법: 정규 주봉 격자에서 기준 막대보다 4칸 전 막대의 SMA30을 읽어 `SMA30(T)/SMA30(T-4)-1`을 계산한다.

- 관측 요약(원문 미보존): 같은 4칸 규칙으로 SMA40의 변화율을 계산하면 저장된 `SMA40_Trend_1M`과 최대 |diff| = 0.00e+00(n=2,513). 일수 기준 `anchor(grid, T, 28)`는 미완성 최신 주에서 5칸 전을 가리켜 diff 5.47e-02.
- 관측 요약(원문 미보존): 저장된 `SMA30`은 격자 막대 종가 30개로 재계산한 값과 표본 3개 종목에서 일치.
- 주의: 이 검증 스크립트는 `history + latest` 목록으로 4칸을 셌다. `latest`가 `history`에 이미 들어 있는 완성 주에서 같은 목록을 쓰면 한 칸이 겹쳐 셀 수 있는지는 **확인하지 않았다(미검증)**. 그래서 AC-PBG-005가 부분 주·완성 주 두 경우를 모두 고정한다. 실데이터 재측정도 run 단계 몫이다.

## 4. 분포와 교차표 (기준일 2026-12-01, 원문 발췌)

스크립트 `dist3.py` 출력(원문): `comparable stocks (stage + SMA30 + SMA30@-4bar all present): 2515`. 여기서 4칸 전 SMA30은 기준일 한 칸 앞이 아니라 `2026-11-06` 행에서 읽었다(주봉 날짜 질의, 앞 절의 방법과 같은 4칸 규칙).

교차표 (Stage, 30주선 위/아래(같음은 아래에 합쳐 있음), 4주 기울기 3상태, 원문):

```
(1,'above30','down') 1      (1,'above30','flat') 2      (1,'below30','flat') 40
(2,'above30','down') 143    (2,'above30','flat') 79     (2,'above30','up') 105
(2,'below30','down') 4      (2,'below30','flat') 7      (2,'below30','up') 11
(3,'above30','down') 18     (3,'above30','flat') 4      (3,'below30','down') 14
(3,'below30','flat') 5      (3,'below30','up') 1
(4,'above30','down') 134    (4,'above30','flat') 3      (4,'below30','down') 1863
(4,'below30','flat') 73     (4,'below30','up') 8
```

위 표에서 계산한 합계(손 계산, 합 2,515 일치 확인): Stage 1=43, Stage 2=349, Stage 3=42, Stage 4=2,081(82.7%). 30주 기울기 상승 125, 보합 213, 하락 2,177. 30주선 위 489, 아래(같음 포함) 2,026.

추가 출력(원문):
- `30주 기준 '선 위 + 기울기 상승(>=+1%)': 105 | 40주 Stage2: 349 | 교집합: 105 | 30주만: 0 | 40주S2만(30주 조건 불충족 또는 결측): 244`
- `40주 S2 중 30주 기울기 하락(<=-1%): 147 | 30주선 아래: 18`
- `40주 S4 중 30주 위 + 기울기 상승: 0`

**같음 상태 확인 (원문)**: `S2 with s30: 349 | close>s30: 327 | close==s30: 4 | close<s30: 18` 그리고 `all with s30 close==s30: 68`. 교차표의 Stage 2 아래 22개는 같음 4 + 아래 18의 합이다. 같음이 실재하므로 spec.md REQ-PBG-003은 위·같음·아래 3상태다. 같음이 되는 원인(가격 고정·반올림 등)은 조사하지 않았다(미검증).

세션 초반 관측(원문 미보존): "종가가 30주선 위인지와 40주선 위인지가 서로 다른 종목이 172개" — 이 수치는 이 문서에 옮기지 않고 사용하지 않는다(재현 필요, 미검증).

## 5. 과열 임계값 보정 (원문)

모집단 N = 2,537(전체). 단일 성분 도달 개수(원문):

```
FromSMA50 >= 20: 92 (3.6%)   >= 30: 42 (1.7%)   >= 40: 23 (0.9%)   >= 50: 10 (0.4%)   >= 60: 6 (0.2%)
dev10     >= 10: 218 (8.6%)  >= 15: 128 (5.0%)  >= 20: 77 (3.0%)   >= 25: 43 (1.7%)   >= 30: 28 (1.1%)
chg3m     >= 30: 93 (3.7%)   >= 50: 45 (1.8%)   >= 70: 23 (0.9%)   >= 100: 13 (0.5%)
```

후보 조합(원문):

```
cand (30/15/50):   any>=1: 138 (5.4%) | >=2: 48 (1.9%) | all3: 29 (1.1%) | S2 subset any: 94 of S2=349
cand (40/20/70):   any>=1:  80 (3.2%) | >=2: 33 (1.3%) | all3: 10 (0.4%) | S2 subset any: 57 of S2=349
cand (50/25/100):  any>=1:  46 (1.8%) | >=2: 14 (0.6%) | all3:  6 (0.2%) | S2 subset any: 39 of S2=349
```

느슨한 안과 단계별(원문): `loose 20/10/30 any>=1: 243 (9.6%) | >=2: 103 (4.1%) | S2 any: 147`; `severity: 연장(30/15/50 중 1개+): 138 (5.4%) | 과열(2개+): 48 (1.9%) | 극단(50/25/100 중 1개+): 46 (1.8%)`; `S2 중 연장: 94 과열: 41 극단: 39 of 349`; `heat but not S2 (연장): 44`.

**라벨 주의**: 위 원문의 "연장(30/15/50 중 1개+)"과 "S2 중 연장"은 스크립트가 붙인 이름이며 **"하나 이상 도달"** 뜻이다. REQ-PBG-011의 연장(정확히 1개 도달)과 다르다. 정의대로의 개수는 차감으로 계산한다: 연장 = 138 − 48 = 90, Stage 2 안 연장 = 94 − 41 = 53, 과열 = 48(Stage 2 안 41). 해당 없음 = 2,537 − 138 − 6(세 성분 모두 결측) = 2,393이고 합 90 + 48 + 2,393 + 6 = 2,537이다. 이 파생 값들은 직접 관측이 아니다(run 단계 AC-PBG-016 (나)가 합 불변식으로 확인).

Stage 2 모집단 백분위(원문, 이름은 스크립트가 "S2 universe"로 출력): dev10 `{50: 6.48, 80: 17.24, 90: 25.05, 95: 37.07}`, FromSMA50 `{50: 7.45, 80: 19.83, 90: 29.82, 95: 42.52}`, 3개월 `{50: 10.02, 80: 36.02, 90: 56.0, 95: 89.93}`. **전체 모집단 p50/p80/p90/p95/p99와 Stage 2의 p99는 이 문서에 없다(미검증)**; 과제는 p99를 요청했으나 위 도달 개수로 대신했다.

결측 조합(원문): `f50 NULL & dev10 present: 1 | dev10 NULL & f50 present: 0 | any of 3 missing: 7`, 세 성분 모두 결측 6개(`N 2537 | all three missing: 6`).

안랩 표본(원문): `안랩 weekly: stage 2 dev10=64.6 c3=211.0 FromSMA50=81.8`; `안랩 FromSMA50 recompute from last 50 daily closes: 81.78 (stored 81.78)`.

## 6. 저장 vs 요청 시 계산 — 요청당 비용 측정 (원문)

읽기 전용 질의, 3회 중 최소:

```
weekly SMA30 @T      (rows, best-of-3 ms): (2539, 3.9)
weekly SMA30 @T-4bar (rows, best-of-3 ms): (2538, 3.8)
daily FromSMA50 @T   (rows, best-of-3 ms): (2537, 3.0)
daily max(Date) <= 2026-12-01: 2026-12-01
```

따라서 요청 시 계산 추가 비용은 질의 3회 합 약 11ms 수준(캐시된 상태, 파이썬 후처리 제외, 종목 2.5천 건 후처리 비용은 **측정하지 않았다(미검증)**). 주봉 필수 열 누락 시 DROP·전체 재수집 동작은 `my_chart/db/weekly.py:78`을 읽어 확인했다(세션 초반).

## 7. 다른 카드·브랜치와의 겹침 (원문 발췌)

- `git log --oneline main..WT-theme-table-fix` → `3fd6da4 docs(SPEC-THEME-TABLE-FIX-001): t14·t15 재현 조사 기록을 남긴다`. `git diff --stat main...WT-theme-table-fix` → `.moai/specs/SPEC-THEME-TABLE-FIX-001/research.md | 94 +++`, 1파일.
- 같은 문서에 대한 grep(`StockTable|ChartCell|ChartGrid|stage_service|schemas/stage|stage\.ts|global\.css|stockTableColumns`) 결과: 0건.
- 다른 WT 브랜치(`WT-daily-index`, `WT-sma-line-color`, `WT-value-leaders`, `WT-goose-review-pass`, `WT-naver-search-block`, `WT-dev-port-kill`)는 main보다 앞선 커밋 0.
- 큐(`moai todo`): t14·t15·t36 `picked`, t20~t31 `dropped`. 공유 파일명으로 grep하면 `dropped`인 t21(차트 셀 SMA 선 색)과 t36 자신만 걸린다.
- 최근 30개 커밋 중 공유 파일을 건드린 것은 t34(`67b89e3`, `56fb3ed`), t33(`6c1640b`), 그 이전 SPEC들이다(`git log -30 -- <공유 파일>` 원문 확인).

## 8. 결정 근거 요약 (사용자 결정 질문은 plan.md §G)

- D1 [NEEDS CLARIFICATION]: 근거는 위 §4. 병기 권장.
- D2 [NEEDS CLARIFICATION]: 근거는 위 §3·§6과 plan.md §D. 요청 시 계산 권장.
- D3 [NEEDS CLARIFICATION]: 근거는 위 §5. 30/15/50 권장.
- D4~D8 [NEEDS CLARIFICATION]: 근거는 코드 사실(§2)과 plan.md §G.

## 9. 미검증 목록

- 이 SPEC 작성 중 기존 테스트·린트·타입 검사를 실행하지 않았다.
- 날짜 관용구 가드가 새 조회를 잡는지.
- 4칸 규칙이 완성된 최신 주에서 한 칸 겹쳐 세지 않는지(§3).
- 종가가 SMA30과 정확히 같아지는 원인(§4).
- 전체 모집단 p99 분포, 2.5천 건 후처리 시간, 응답 크기 증가량.
- `npm run typecheck` 스크립트 존재 여부, ruff 설치 여부.
- 운영 DB 상태는 2026-12-01 기준일 관측값이며 갱신되면 달라진다.
