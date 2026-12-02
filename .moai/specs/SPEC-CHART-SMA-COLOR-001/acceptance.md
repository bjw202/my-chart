# SPEC-CHART-SMA-COLOR-001 수용 기준

> Tier S SPEC이므로 AC 목록의 기준 문서는 `spec.md` §3.2다. 이 파일은 요청에 따라 같은 ID(AC-1~AC-7)의 상세 Given/When/Then, 엣지 케이스, 완료 정의를 담는다. 두 문서가 어긋나면 `spec.md`가 우선한다.

배경색 `#1a1a2e` 기준. 대비비는 WCAG 상대 휘도 공식 `(L1 + 0.05) / (L2 + 0.05)`로 계산한다.

## 1. 시나리오

### AC-1 — 일봉 SMA200 가시성 (REQ-SMACOL-001)

- **Given** 일봉 색 맵 `MA_COLORS_DAILY`가 `frontend/src/components/ChartGrid/maColors.ts`에 export되어 있고
- **When** 테스트가 `sma200` 색과 배경 `#1a1a2e`의 대비비를 계산하면
- **Then** 대비비가 4.5 이상이다 (채택색 `#e879f9`는 6.93).
- 검증: `npm --prefix frontend run test -- ChartCellMaColors`

### AC-2 — 주봉 SMA40 가시성 (REQ-SMACOL-002)

- **Given** 주봉 색 맵 `MA_COLORS_WEEKLY`가 export되어 있고
- **When** 테스트가 `sma40` 색과 배경 `#1a1a2e`의 대비비를 계산하면
- **Then** 대비비가 4.5 이상이다.
- 검증: 위와 동일 파일의 해당 테스트

### AC-3 — 이평선 간 구분 (REQ-SMACOL-003)

- **Given** 일봉 맵(키 6개)과 주봉 맵(키 4개)이 있고
- **When** 테스트가 각 맵에서 장기선(`sma200` / `sma40`) 색상각과 나머지 모든 키 색상각의 원형 차이(0~180도)를 계산하면
- **Then** 모든 차이가 45도 이상이다 (채택색은 일봉 최소 68도 ema10, 주봉 최소 74도 sma30).
- 일봉·주봉 사이의 색 공유(예: 일봉 sma50과 주봉 sma10이 둘 다 `#06d6a0`)는 기존 설계라 검사하지 않는다. 검사는 맵 내부에만 적용한다.
- RS 선·캔들·거래량은 이동평균 색 맵의 키가 아니므로 이 검사의 대상이 아니다. RS 선과의 구분은 DoD의 수동 확인이 맡는다 (spec.md A5).

### AC-4 — 색과 키 집합 보존 (REQ-SMACOL-004)

- **Given** 변경 전 값이 테스트에 기준선으로 고정되어 있고 (일봉 ema10 `#ff6b6b`, ema20 `#ffd166`, sma50 `#06d6a0`, sma100 `#118ab2`, sma150 `#9ca3af` / 주봉 sma10 `#06d6a0`, sma20 `#118ab2`, sma30 `#9ca3af`)
- **When** 테스트가 변경 후 두 맵의 해당 키 값을 읽으면
- **Then** 모두 기준선과 같고, 두 맵의 키 집합이 변경 전과 같다 (일봉 6개, 주봉 4개).
- 이 시나리오는 색 값과 키 집합만 판정한다. 선 굵기와 시리즈 생성 코드는 AC-7이 판정한다.

### AC-5 — 옛 색 제거 (REQ-SMACOL-001, 002)

- **Given** 변경이 적용된 작업 트리에서
- **When** `grep -rni "073b4c" frontend/src`를 실행하면 (대소문자 구분 없음)
- **Then** 결과가 0건이다. 테스트 파일은 옛 색 리터럴을 어떤 대소문자로도 쓰지 않는다 (대비비 단언의 실패 출력으로 RED 증거를 남긴다).

### AC-6 — 회귀 없음 (REQ-SMACOL-004)

- **Given** run 단계 사전 단계에서 변경 전 기준선(`test` 통과 수, `lint` 종료 코드와 오류·경고 수, `typecheck` 종료 코드)이 `progress.md` §E.2에 원문으로 기록되어 있고
- **When** 변경 후 `npm --prefix frontend run typecheck`, `npm --prefix frontend run lint`, `npm --prefix frontend run test`를 실행하면
- **Then** 세 명령의 종료 코드가 기준선과 같거나 개선되고(기준선이 0이면 0), `ChartCellGoose.test.tsx`, `ChartCellRsBadge.test.tsx`를 포함한 기존 ChartGrid 테스트의 통과 수가 기준선보다 줄지 않으며, lint 오류·경고 수가 늘지 않는다.
- 기준선이 기록되지 않은 채 이 AC를 PASS로 보고하면 근거 없는 통과 주장이므로 FAIL로 취급한다.

### AC-7 — 선 굵기·시리즈 생성 코드 불변 (REQ-SMACOL-004)

- **Given** 변경 전 기준 커밋 SHA가 `progress.md` §E.2에 기록되어 있고, `git cat-file -e <기준 SHA>^{commit}`이 종료 코드 0이다 (기준 SHA가 실제 커밋이 아니면 아래 diff가 빈 출력으로 조용히 통과할 수 있으므로 이 선행 조건이 없으면 AC-7은 FAIL이다)
- **When** 다음 명령을 실행하면 (`<기준 SHA>`는 기록된 값)

  ```
  git diff -U0 <기준 SHA> -- frontend/src/components/ChartGrid/ChartCell.tsx | grep -E '^[+-]' | grep -vE '^(\+\+\+|---)' | grep -Ei 'lineWidth|addLineSeries|maSeries'
  ```

- **Then** 출력이 0줄이다 (diff의 추가·삭제 줄 중 선 굵기·시리즈 생성 코드를 건드린 줄이 없다).
- 이 검사는 `ChartCell.tsx` 하나만 본다. 다른 파일로 선 굵기가 옮겨지는 경우는 DoD의 변경 파일 집합 확인이 잡는다 (plan.md R6).

## 2. 엣지 케이스

| ID | 상황 | 기대 동작 |
| --- | --- | --- |
| E1 | 대비비 계산 보조 함수가 틀린 경우 | 흰색 대 검정 대비비 21:1 자체 검증 테스트가 먼저 실패해 보조 함수 오류를 드러낸다 |
| E2 | 색상각 계산에서 0도와 359도처럼 경계를 넘는 경우 | 차이는 `min(|a-b|, 360-|a-b|)`로 구한다. ema10(0도)과의 차이를 계산하는 케이스가 이 경로를 쓴다 |
| E3 | 일봉과 주봉이 같은 색을 공유 | 맵 내부 유일성만 검사하므로 일봉 sma200과 주봉 sma40이 같은 `#e879f9`여도 통과한다 |
| E4 | 색 문자열 대소문자·`#` 표기 차이 | 테스트는 소문자 6자리 `#rrggbb`만 받는다. 형식이 다르면 단언이 명확한 메시지로 실패한다 |
| E5 | 향후 누군가 sma100(`#118ab2`, 4.31)을 4.5 미만이라고 같은 테스트에 넣으려는 경우 | 이 SPEC은 장기선 두 키만 대상으로 하므로 해당 키는 단언하지 않는다. 범위 확장은 별도 SPEC 몫 |
| E6 | 향후 누군가 `#073B4C`(대문자)로 옛 색을 되살리는 경우 | AC-5의 `grep -i`가 대소문자와 무관하게 잡는다 |

## 3. 품질 게이트

| 게이트 | 기준 | 명령 |
| --- | --- | --- |
| 테스트 | 새 테스트 통과, 기존 ChartGrid 테스트 회귀 0 | `npm --prefix frontend run test` |
| 타입 | 오류 0 | `npm --prefix frontend run typecheck` |
| 린트 | 기준선 대비 오류·경고 증가 없음. `ChartCell.tsx` 수정 전후 비교가 의미 있는 구간이다 (react-refresh 규칙은 `.tsx`만 검사, plan.md B.3) | `npm --prefix frontend run lint` |
| 잔존 색 | 대소문자 무관 `073b4c` 0건 | `grep -rni "073b4c" frontend/src` |
| 선 굵기·시리즈 불변 | 기준 SHA 커밋 존재(`git cat-file -e`) + AC-7 명령 출력 0줄 | AC-7 참조 |
| 커버리지 | 새 코드 대부분이 상수라 별도 분기 없음. 프로젝트 목표 85% 유지 | `quality.yaml`의 `test_coverage_target` |

## 4. 완료 정의 (Definition of Done)

- [ ] 사전 단계(plan.md §C.1-0)에서 의존성 설치, 기준 커밋 SHA, 변경 전 기준선이 `progress.md` §E.2에 원문으로 기록되어 있다
- [ ] AC-1~AC-7이 모두 PASS이고, 각 항목의 명령과 실제 출력이 `progress.md` §E.2에 기록되어 있다
- [ ] RED 단계에서 새 테스트가 AC-1·AC-2·AC-3에서 실패한 원문 출력이 남아 있다 (test-first 증거)
- [ ] 변경 파일 집합 확인: `git status --short -- . ':!.moai/specs/SPEC-CHART-SMA-COLOR-001' ':!.moai/logs' ':!.moai/harness' ':!.moai/lessons-inbox.jsonl' ':!.moai/state'` 출력이 `ChartCell.tsx`(수정), `maColors.ts`(신규), `ChartCellMaColors.test.ts`(신규) 세 줄뿐이다. SPEC 산출물 디렉터리(`progress.md` 기록 포함)와, 이 카드와 무관하게 이미 있던 미추적·수정 항목(`.moai/logs`, `.moai/harness`, `.moai/lessons-inbox.jsonl`, `.moai/state`)은 이 확인에서 제외한다(감사 부채 D11 해소). 락 파일(`frontend/package-lock.json`, `frontend/pnpm-lock.yaml`)이 나타나면 안 된다
- [ ] **수동 시각 확인 (RS 선 비교, R1 대응)**: 개발 서버를 재시작한 뒤 실제 차트에서 다음을 사람이 확인했다. (a) 일봉 sma200과 주봉 sma40 선이 어두운 배경에서 눈에 보인다. (b) 인접 이평선과 구분된다. (c) **RS 선을 켠 상태**에서 RS 선(굵기 2, 반투명 보라)과 sma200/sma40 선(굵기 1, 밝은 자홍)이 교차하는 지점에서 서로 구분된다. (d) **RS 선을 끈 상태**(토글 버튼)에서도 같은 장기선이 또렷하다. 두 선이 서로 헷갈리면 이 항목은 미통과이며 plan.md M1을 다시 연다. 자동 판정이 불가능한 항목이다
- [ ] 확인하지 못한 항목이 있으면 `progress.md`에 미검증 사항으로 적었다
