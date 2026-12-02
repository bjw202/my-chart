# SPEC-THEME-TAGS-001 — 진행 기록 (progress.md)

## §E.1 Plan-phase Audit-Ready Signal

plan 단계 기록(2026-12-02, manager-spec). 감사 준비 신호는 아직 쓰지 않았다 — 사용자 결정 Q1~Q6은 v0.2.0에서 반영됐고, plan-auditor 재감사가 남아 있다.

- 산출물: `research.md`, `spec.md`(v0.1.0, `status: draft`, Tier M), `plan.md`, `acceptance.md`, `progress.md`
- 요구사항 16개(REQ-TTG-001~016), 인수 기준 16개(AC-TTG-001~016) — v0.1.0 기준
- 작업 위치: 워크트리 `t38`, 브랜치 `WT-stock-theme-tags`, HEAD `96fedf0`. 커밋하지 않았다(오케스트레이터가 커밋)
- 이 단계에서 한 일: 읽기 전용 코드 확인, 운영 일봉 DB `stock_meta` 읽기 전용(`mode=ro`) 조회 1회, 저장소 픽스처 읽기. 네이버 라이브 호출·서버 기동·운영 DB 쓰기·테마 캐시 쓰기는 하지 않았다. 라이브 프로브 2건은 오케스트레이터가 실행했고 출력은 research.md §1에 그대로 옮겼다
- 열린 결정(v0.1.x 당시, v0.2.0에서 모두 결정됨): Q1 저장 위치, Q2 갱신 시점, Q3 표시 화면, Q4 개수·순서·자리, Q5 화면 전달 경로, Q6 기존 스냅샷의 50개 잘림
- v0.1.1(2026-12-02, manager-spec): plan-audit 1회차(FAIL 0.82)의 작성자 결함 D2~D22 반영. 사용자 결정은 내리지 않았다. 요구사항 16개 유지, 인수 기준 16 → 15개(옛 AC-009를 AC-008에 합치고 뒤 번호를 당김). Q2에 (d) 정해진 시각, Q4에 생략 표기·툴팁 내용 항목을 더했다. 감사 준비 신호는 여전히 쓰지 않는다 — 재감사와 사용자 결정 Q1~Q6이 남아 있다
- v0.2.0(2026-12-02, manager-spec): 사용자 결정 Q1~Q6(2026-12-02, 모두 작업자 추천안)을 반영했다 — Q1 백엔드 별도 파일 `Output/naver_theme_stock_tags.json`, Q2 종목 표의 별도 버튼(시작 202 + 상태 조회), Q3 종목 표만, Q4 2개·소속 종목 수 오름차순(같으면 이름순)·이름 칸 아래·`+k`·툴팁(전체 목록 + 완료 시각), Q5 별도 엔드포인트, Q6 기존 스냅샷 그대로(후속 카드). 조건부 표시와 고르지 않은 가지를 지웠고 버린 안은 plan.md 결정 기록에 남겼다. plan-audit 2회차 경미 결함 N1·N2·N3을 고쳤다. 허용 파일 22개로 확정(plan.md §3.1 = acceptance.md §C.1, v0.1.1 대비 추가 3개: `useThemeTags.ts`, `ThemeTagsCollectBar.tsx`, `global.css`). 요구사항 16개·인수 기준 15개 그대로. `StockExplorer.tsx`·`StockTable.tsx` 변경 범위를 HEAD `305fa9d` 줄 번호로 적었다(plan.md §6.1·§6.2). 감사 준비 신호는 쓰지 않는다 — 3회차 plan-audit 통과 뒤 오케스트레이터가 쓴다
- plan-audit 3회차(2026-12-02): PASS 0.91(명확성 0.90·완결성 0.90·시험 가능성 0.90·추적성 0.95), MP-1~MP-7 통과(MP-4 해당 없음). 남은 경미 결함 R1(수집 `failed` 상태의 화면 표시 미정)·R2(plan.md:202 줄 번호 범위 소폭 어긋남)·R3(plan.md:214 StockTable 시험 개수 6 → 실제 8)은 판정에 영향이 없어 run 단계에서 함께 정리한다. 근거: `plan-audit.md` 3회차 절
- plan_complete_at: 2026-12-02T12:10:00+09:00
- plan_status: audit-ready
- run 착수 승인(Implementation Kickoff Approval)은 아직 받지 않았다 — 리더가 따로 받는다

## §E.2 Run-phase Evidence

run 단계 기록(2026-12-02, 작업자 세션 — 리더의 착수 승인(2026-12-02)을 받아 이 워크트리에서 직접 구현했다. GLM 하위 컨텍스트 사망 전례(교훈)에 따라 하위 에이전트를 쓰지 않았고, 모든 변경은 이 세션에서 했다).

- **작업 위치**: 워크트리 `t38`, 브랜치 `WT-stock-theme-tags`, BASE `9240b52`(= M0 시점 HEAD)
- **증거 위치**: `.moai/state/verify/08774e20/`(아래 파일명으로 관측 출력 전체가 남는다)

### M0 기준선 (수정 전)

| 측정 | 명령 | 결과 |
|---|---|---|
| 백엔드 회귀 | `HOME=$(mktemp -d) AI_REPORT_GOOSE_HARNESS_DIR=$(mktemp -d) <venv python> -m pytest tests backend/tests -q` | 4 failed·52 errors·1,967 passed (`baseline_backend_pytest.txt`, 실패 집합 `baseline_failures.txt` 56줄) |
| 프런트 영향 영역 | `npm --prefix frontend run test -- src/components/ThemeAnalysis src/api/__tests__/themes.test.ts src/components/StockExplorer` | 139 passed (`baseline_frontend_test.txt`) |
| 타입 | `cd frontend && ./node_modules/.bin/tsc --noEmit -p .` | 종료 0 (`baseline_tsc.txt`) |
| lint | `npm --prefix frontend run lint`(기준선 실측: 작업 분을 잠시 stash로 걷어내고 측정) | 48문제(46 errors·2 warnings) — 모두 기존 파일 |
| 파이썬 | 워크트리에 .venv가 없어 주 체크아웃의 `/Users/byunjungwon/Dev/my-project-01/my_chart/.venv/bin/python` 절대 경로 사용(카드 지시) | — |

### RED (구현 전 관측)

- `red_backend.txt`: `test_naver_theme_v2_stock_tags.py` 모듈 전체 — `ImportError: cannot import name 'stock_tags'` (수집·저장·상태 기능 부재)
- `red_backend_rest.txt`: 신규 시험 8건 FAILED — crawler cursor 인자 2건, parser `parse_detail_next_cursor`, 라우트 5건(태그 읽기·빈 결과·202 시작·수집 중 202·main 등록). `8 failed, 49 passed` — 통과 49건 중 AC-TTG-007 [불변] 시험 2건이 포함돼 **BASE에서 GREEN 기준선을 기록**했다(AC-TTG-007의 확인 방법 절차 그대로)
- `red_frontend.txt`: 신규 시험 파일 3개 모듈 부재로 실패(`Failed to resolve import '../useThemeTags'`, `'../ThemeTags'` 등)

### 표적 되돌림 RED (구현 뒤, 해당 조건만 되돌려 관측)

| 실험 | 되돌린 것 | 결과 파일 | 관측 |
|---|---|---|---|
| AC-TTG-006 (가) | crawler의 요청 단위 간격 잠금 제거(두 함수 모두) | `red_exp_006_lock_removed.txt` | 3회 연속 `2 failed` — 최단 간격이 설정 값 미만 |
| AC-TTG-005 (다) | 목록 쪽 수 상한을 정상 종료(break)로 변경 | `red_exp_005_ceiling_break2.txt` | `1 failed` — 첫 시도(상세 대역 없이)는 되돌린 코드도 예외 경로로 `failed`에 도달해 **우연 통과**했다. 상세 대역을 갖춰 "되돌리면 done"이 성립하게 시험을 판별력 있게 고친 뒤 RED를 관측했다(lessons #9 절차 준수) |
| AC-TTG-008 (나) | 임시 이름→바꿔 끼우기를 빼고 제자리 쓰기 | `red_exp_008_inplace_write.txt` | `1 failed` — 반쯤 쓴 내용이 파일에 보임 |
| AC-TTG-006 (나) | 단일 실행 가드 제거 | `red_exp_006_single_run.txt` | `1 failed` — 네이버 요청이 수집 두 번 분량 |
| AC-TTG-010 | `StockExplorer.tsx`의 `themeTags={themeTags}` 전달 줄만 삭제 | `red_exp_010_prop_line.txt` | `6 failed` — 행 단위 태그·`+1`·결측 단언 전부 RED(웨이브 3 배선 결함 패턴이 잡힌다) |

### GREEN (구현 뒤)

- 백엔드 신규·영향 시험: `green_backend_final.txt` — `74 passed, 1 deselected`(모든 되돌림 복원 후 재실행)
- 프런트 신규 시험: `green_frontend_try2.txt` — `26 passed`
- 프런트 영향 영역 전체: `after_frontend_test.txt` — `196 passed`(ThemeAnalysis + api + StockExplorer + common)
- 타입: `after_tsc.txt` — `tsc --noEmit -p .` 종료 0
- lint: `after_lint2.txt` — 48문제(46 errors·2 warnings) = 기준선 48과 동일(델타 0). 변경 파일에는 lint 문제 없음 — 신규 훅의 `react-hooks/set-state-in-effect` 1건은 사유 주석과 함께 지워 델타를 만들지 않았다
- 커버리지: `coverage run --source=backend/services/naver_theme_v2 -m pytest tests/test_naver_theme_v2_stock_tags.py` → **stock_tags.py 96%**(`coverage_report.txt`, 기준 85% 충족)
- 전체 회귀 비교: `after_backend_pytest.txt` — `4 failed, 1,995 passed, 8 skipped, 95 deselected, 1 xpassed, 52 errors`. 실패 집합(`after_failures.txt`)과 기준선(`baseline_failures.txt`)의 diff = **빈 집합(동일)**, 통과 1,967→1,995(+28 신규)

### AC-TTG-014 [관측] — 라이브 cursor 사슬 프로브 (읽기 전용 GET 9회, 서버 미기동)

`ac_ttg_014_live_probe.txt` 전문:

```
calls=9 themes=265 theme=27 members=145 pages=3 ended=True items=146 unique=146 non6digit=['0004V0', '0010F0']
PROBE FAIL
```

- **사슬은 끝난다**: 상위 테마(id 27, members 145)의 상세는 3쪽(50+50+46)에서 `hasNext=False`로 끝났고, cursor 되풀이·중복이 없었다(unique == items). 가정 A2의 "사슬이 끝난다"는 오늘 성립.
- **개수 차이**: 받은 종목 146이 목록의 `members` 합 145보다 1 많다. REQ-TTG-003은 개수 초과를 오류로 보지 않으므로(받은 수 > members도 멈춤 조건 아님) 이 SPEC의 구현은 그대로 동작한다. 원인(관측된 사실 이상 추정하지 않음)과 일반화 여부는 후속 관측 과제로 기록한다.
- **가정 A3 예외**: `non6digit=['0004V0', '0010F0']` — itemCode에 알파벳이 섞인 6자리 코드가 존재한다(6자리 숫자 문자열이라는 A3는 예외가 있다). 구현은 코드를 문자열 그대로 저장하고 화면은 종목 표에 있는 코드만 그리므로(REQ-TTG-012·R10) 동작에 영향은 없다. 운영 `stock_meta.code`와의 대응률은 병합 뒤 첫 실제 수집 때 확인한다.
- 프로브는 acceptance.md §B AC-TTG-014의 스크립트를 그대로 한 번 돌렸고(호출 상한 10회, 실제 9회), 재실행하지 않았다. 서버·앱을 띄우지 않았고 운영 DB·테마 캐시를 쓰지 않았다.

### AC-TTG-015 [불변] — 무변경 점검

- (가) 금지 경로: `git diff --name-only 9240b52 HEAD -- <§C.3 목록>` → 출력 없음
- (나) 테마 캐시 키: `git diff 9240b52 HEAD -- frontend/src ':(exclude)*/__tests__/*' | grep 'theme-analysis-cache'` → 출력 없음(rc=1)
- (다) 테마 탭·종목 표 시험: `after_frontend_test.txt` 196 passed ≥ M0 기준선 139

### §C.4 범위 점검 (커밋 뒤 최종 실행 결과는 아래 §E.3에 기록)

- (1) 허용 목록 밖 변경: 출력 없음(신규 파일 7개는 모두 허용 목록 행에 대응)
- (2) 금지 경로: 출력 없음
- (3) 커밋되지 않은 변경: SPEC 문서·증거 외 없음(런타임 잡음은 필터로 걸러짐)

### 결함 R1·R2·R3 정리

- **R1**(수집 `failed` 때 화면 표시): `ThemeTagsCollectBar`가 `state == "failed"`에 실패 문구(`data-testid="theme-tags-collect-error"`, title에 failure_reason)를 그린다. 시작 요청 자체의 실패도 훅이 failed 상태로 반영한다.
- **R2**(plan.md 줄 번호): §6.1 "건드리지 않는 것"의 `visibleRows와 게시 효과`를 실제 `:157-171`로, 이른 반환을 `:175-192`로 고쳤다(BASE `9240b52`에서 재측정).
- **R3**(기존 StockTable 시험 수): §6.2의 "단위 시험 6개"를 측정 구성으로 고쳤다 — `StockTable`을 직접 그리는 기존 시험 파일 6개(`StockTable.test.tsx`·`m4`·`rsHeat`·`PriceBadges`·`Tv`·`M7.perf-mobile`) + 컨테이너를 그리는 기존 시험. (`grep -rln '<StockTable' …` 6개 실측)

### Gaps (이번 run에서 확인하지 못한 것)

- 병합 뒤 화면 확인(버튼 → 수집 → 진행 → 완료 시각 → 태그 2개·`+k`·툴팁)은 리더·사용자 몫이다(개발 서버 기동 금지, DoD).
- 수집 중 테마 탭 갱신의 실제 지연(R11)은 라이브에서만 관측된다 — 병합 뒤 확인 항목.
- cursor 사슬의 개수 차이(+1)와 6자리 비숫자 코드의 운영 DB 대응률은 첫 실제 수집 때 관측한다(AC-TTG-014 결과).
- 265개 테마 전체 수집(302회 호출)은 버튼으로만 일어나는 운영 동작이라 run에서 실행하지 않았다(카드 지시 — 운영 Output/ 파일을 만들지 않는다).

### Residual-risk

- AC-TTG-006 (가)의 간격 잠금 대조는 되돌린 코드에서도 우연히 통과할 수 있는 성질이 있다(AC 본문이 이 사례를 예상한다). 이번 관측은 3회 연속 RED로 안정됐으나 스레드 스케줄링에 따른 우연 통과 가능성은 남는다.
- members와 실제 소속 종목 수의 ±1 차이가 모든 테마에서 만들어 내는 표시 차이(소속 종목 수 순서의 경계)는 미관측이다.

## §E.3 Run-phase Audit-Ready Signal

- run_complete_at: 2026-12-02T22:10:00+09:00
- run_status: audit-ready
- 구현 범위: plan.md §3.1 허용 22행 안(§C.4 (1) 출력 없음). REQ-TTG-001~016 전부 구현. AC-TTG-001~013 GREEN(대조 RED 관측 포함), AC-TTG-014 관측 기록, AC-TTG-015 [불변] 유지, AC-TTG-008 (라)·AC-TTG-015 (가)(나) 명령 출력 무사고.
- 회귀: 백엔드 실패 집합 기준선과 동일, 프런트 영향 영역 196 passed, tsc 종료 0, lint 델타 0.
- run 커밋: 이 문서와 같은 커밋에 들어간다(브랜치 `WT-stock-theme-tags`, 카드 t38 표기).

## §E.4 Sync-phase Audit-Ready Signal

sync 단계 기록(2026-12-02, 작업자 세션 — 카드 지시에 따라 push·PR·main 병합 없이 이 워크트리 브랜치에서 커밋까지 한다).

- sync_commit_sha: pending-backfill — 커밋은 자신의 SHA를 모르므로 직후 커밋에서 실제 SHA로 되돌려 적는다(SHA placeholder backfill exemption)
- 이 sync 커밋이 가진 것: `CHANGELOG.md` [Unreleased] Added 항목(카드 t38 표기), spec.md `status: implemented → completed` 전환(3-phase close), 이 §E.4. 기존 스냅샷의 50개 잘림은 CHANGELOG의 알려진 한계로 기록했다(사용자 결정 Q6)
- PR: 없음(카드 지시 "PR 없음")
- sync_complete_at: 2026-12-02T22:30:00+09:00
- sync_status: audit-ready
