# SPEC-CHART-SMA-COLOR-001 구현 계획

> 이 문서는 계획이다. **run(구현) 단계는 이 SPEC 작성 범위 밖이며, 코드는 변경하지 않았다.** 구현은 plan-audit와 Implementation Kickoff Approval 이후 `/moai run SPEC-CHART-SMA-COLOR-001`에서 수행한다.

## §A. 맥락과 조사 메모

### A.1 조사 메모 (research)

- **출처 보고서 부재**: 카드가 가리키는 `.moai/reports/swing-scan-feedback-2026-12-01.md`는 이 워크트리에 없다. 확인 명령 `ls -la .moai/reports/swing-scan-feedback-2026-12-01.md`의 결과는 `No such file or directory`였다. 다른 체크아웃에는 있을 수 있으나 이 실행에서 확인하지 않았다. 따라서 F05/Q2의 상세 내용은 인용하지 않았고, 카드 본문과 코드 관측만을 근거로 삼았다.
- **색 정의 위치**: `frontend/src/components/ChartGrid/ChartCell.tsx`의 `MA_COLORS_DAILY`(36-43행), `MA_COLORS_WEEKLY`(45-50행). 두 맵 모두 `const`이며 export되지 않는다. 이동평균 시리즈는 190-198행 부근에서 이 맵으로 `lineWidth: 1` 선을 만든다.
- **`#073b4c` 사용처**: `grep -rn "073b4c" frontend/src backend` 결과가 `ChartCell.tsx:42`, `:49` 두 줄뿐이다. 과거 SPEC 문서 `SPEC-WEEKLY-CHART-001`(`spec.md:169`, `acceptance.md:146`)도 sma40을 `#073b4c`로 적고 있으나 기록 문서이며 이번에 수정하지 않는다.
- **RS 선 (D1 정정)**: `rgba(108, 92, 231, 0.5)`는 거래량이 아니라 RS 선이다. `ChartCell.tsx` 202-210행의 `addLineSeries`, `lineWidth: 2`, 가격 스케일 `rs-line`(세로 여백 위 0.1·아래 0.3, 눈금은 숨김), `showRsLine` 초기값 `true`(60행), 토글 버튼(373행). 거래량 막대는 `#ef535055`/`#1565ef55`다. 따라서 제안색에서 색상각이 가장 가까운 대상(247). 채택색 `#e879f9`와의 차이는 45도은 가격 영역을 가로지르는 선이다.
- **기존 테스트**: `frontend/src/components/ChartGrid/__tests__/`에 `ChartCellGoose.test.tsx`, `ChartCellRsBadge.test.tsx` 등이 있으나 MA 색이나 `lineWidth`를 참조하지 않는다(감사가 grep으로 확인). 색 전용 테스트는 없다.
- **테스트 도구**: `frontend/package.json`의 스크립트 `test: vitest run`, `lint: eslint .`, `typecheck: tsc -b`. `frontend/tsconfig.test.json`이 `src/**/__tests__/**/*`와 `*.test.ts(x)`를 포함한다.
- **의존성 상태**: 이 워크트리에는 `frontend/node_modules`가 없다 (`ls -d frontend/node_modules` 결과 "No such file or directory"). `frontend/package-lock.json`과 `frontend/pnpm-lock.yaml`이 둘 다 있다.
- **측정 도구**: 대비비·색상각·알파 합성은 python(`colorsys` + WCAG 상대 휘도 공식)으로 이번 실행에서 재계산했다 (수치는 spec.md §1.3).

### A.2 후보 색 비교 (배경 `#1a1a2e`)

| 후보 | 대비비 | 색상각 | 같은 맵 최소 색상각 차이 | 판정 |
| --- | --- | --- | --- | --- |
| `#e879f9` (밝은 자홍) | 6.93 | 292 | 일봉 68 (ema10 `#ff6b6b`, 0), 주봉 74 (sma30 `#9ca3af`, 218) | **채택** (사용자 결정 2026-12-02) |
| `#c084fc` (연보라) | 6.46 | 270 | 52 (sma150 `#9ca3af`, 218) | 폐기: RS 선과 색상각 차이 23 |
| `#f472b6` (분홍) | 6.44 | 329 | ema10 `#ff6b6b`(0)와 31 | 기각: 코랄 ema10과 혼동 |
| `#fb923c` (주황) | 7.54 | 27 | ema10(0)와 27, ema20 `#ffd166`(42)와 15 | 기각: 코랄·노랑과 혼동 |

(`#f472b6`, `#fb923c`의 값은 plan-audit가 독립 재계산으로 일치를 확인했다. 이 표의 채택 결정은 이동평균 색 사이의 구분만 기준으로 했으며, RS 선과의 관계는 spec.md A5에 따로 기록한다.)

## §B. 변경 예정 파일과 방법론

### B.1 개발 방법론

`.moai/config/sections/quality.yaml`의 `development_mode: "tdd"` (관측). 사이클은 RED-GREEN-REFACTOR이며 cycle_type=tdd다. 커버리지 목표는 85%(`test_coverage_target: 85`)이나, 이번 변경은 상수 값 교체와 상수 모듈 분리라 새 분기가 없다.

### B.2 변경 예정 파일 (정확한 경로)

| 구분 | 경로 | 내용 |
| --- | --- | --- |
| 수정 | `frontend/src/components/ChartGrid/ChartCell.tsx` | 36-50행의 두 색 맵 정의를 제거하고 `./maColors`에서 import. 색 값 변경은 이 파일이 아니라 새 모듈에서 이루어진다 |
| 신규 | `frontend/src/components/ChartGrid/maColors.ts` | `MA_COLORS_DAILY`, `MA_COLORS_WEEKLY`를 `export`. sma200/sma40만 `#e879f9`로 교체 |
| 신규 | `frontend/src/components/ChartGrid/__tests__/ChartCellMaColors.test.ts` | AC-1~AC-4를 검증하는 순수 함수 테스트 (JSX 없음, `node:fs` 미사용, 옛 색 리터럴 미사용) |

변경 예정 파일은 3개이며 Tier S 범위(5개 미만)에 든다. SPEC 산출물(`.moai/specs/SPEC-CHART-SMA-COLOR-001/`)은 별도다. 의존성 설치로 락 파일(`package-lock.json`, `pnpm-lock.yaml`)이 바뀌면 안 된다 (§C.1 사전 단계).

### B.3 testability를 위한 export 방식 결정

색 맵은 현재 export되지 않아 테스트가 접근할 수 없다. 두 안이 있다.

- **안 1 (채택)**: 새 모듈 `maColors.ts`로 분리해 export.
- 안 2 (대안): `ChartCell.tsx`에서 `export const`로 직접 노출. `eslint.config.js` 17행이 `reactRefresh.configs.vite`를 쓰며, 감사가 같은 버전(플러그인 0.4.26, `package-lock.json` 고정)의 설정을 읽어 확인한 바로는 `only-export-components`가 **error** 수준이고 `allowConstantExport`는 원시 리터럴 상수만 허용한다. `Record` 객체를 컴포넌트 파일에서 export하면 lint 오류가 된다. (이 수준은 이번 실행에서 직접 관측하지 않았다. node_modules가 없어 lint를 실행할 수 없었다.)

안 1이 맞는 이유는 이 오류 회피다. 같은 규칙은 `.tsx`/`.jsx`만 검사하고 `.test.` 파일은 건너뛰므로, 새 `.ts` 모듈과 `.test.ts` 파일은 이 규칙의 검사 대상이 아니다. 따라서 **lint 변경 전후 비교가 의미를 갖는 것은 `ChartCell.tsx`를 수정하는 단계뿐**이다. 비교 방법은 §C.1 사전 단계에서 기록한 기준선(오류·경고 수와 종료 코드)과 `ChartCell.tsx` 수정 후 결과를 대조하는 것이다. 새 `.ts` 파일의 lint 통과는 일반 규칙(typescript-eslint 등) 기준이다.

## §C. 마일스톤 (우선순위 순, 시간 추정 없음)

높은 변경 가능성이 있는 결정(색 값, 검증 기준)을 앞에, 기계적 이동 작업을 뒤에 둔다. 아래 번호는 **검토 순서**이고, 실제 실행 순서는 §C.1에 따로 적었다.

- **M1 (Priority High) — 색 값과 검증 기준 확정**: 장기선 색 `#e879f9`, 대비 하한 4.5, 색상각 하한 45도. 사용자가 색 취향을 바꾸거나 RS 선 혼동이 수동 확인에서 드러나면 이 마일스톤만 다시 연다 (spec.md A5). 후보 비교는 §A.2.
- **M2 (Priority High) — 테스트 계약 작성**: `ChartCellMaColors.test.ts`. 대비비·색상각 계산 보조 함수(테스트 파일 안), 보조 함수 자체 검증(흰색 대 검정 21:1), AC-1~AC-4 단언. 옛 색 리터럴은 테스트에 쓰지 않는다(AC-5 grep 보호). 변경 전 값은 대비비 단언의 실패 출력으로 증거를 남긴다.
- **M3 (Priority Medium) — 상수 모듈 분리**: `maColors.ts` 생성 후 `ChartCell.tsx`가 import하도록 변경. 이 단계에서는 값을 바꾸지 않는다(동작 불변).

### C.1 실행 순서 (TDD)

0. **사전 단계 (환경·기준선)**: 
   - 의존성을 설치한다: `npm --prefix frontend ci`. `package-lock.json`이 npm의 기준 락 파일이다. `pnpm-lock.yaml`도 존재하지만 이 계획의 모든 명령이 npm 스크립트를 쓰므로 pnpm은 쓰지 않는다. 설치 후 `git status --short -- frontend/package-lock.json frontend/pnpm-lock.yaml`이 비어 있어야 한다 (락 파일 불변). `package.json`의 `packageManager` 필드는 이번에 확인하지 않았다.
   - 변경 전 기준 커밋 SHA(`git rev-parse HEAD`)를 `progress.md` §E.2에 기록한다. AC-7의 기준이다.
   - 변경 전 기준선을 측정해 `progress.md` §E.2에 원문으로 기록한다: `npm --prefix frontend run test`(통과·실패 수), `npm --prefix frontend run lint`(종료 코드, 오류·경고 수), `npm --prefix frontend run typecheck`(종료 코드).
1. **동작 불변 이동**: M3. 값은 그대로 두고 `maColors.ts` 분리. 위 세 명령이 기준선과 같은지 확인한다 (특성화 기준).
2. **RED**: M2의 테스트를 작성하고 실행해 AC-1, AC-2, AC-3이 실패함을 관측한다. 예상 실패는 sma200/sma40 대비비 1.41 < 4.5, 그리고 색상각 195가 sma100(195)과 차이 0 < 45다. RED 출력은 원문 그대로 §E.2에 남긴다. AC-4는 이 시점에 이미 통과한다(변경 전 값을 보존한 기준선 단언이므로 RED 대상이 아니다).
3. **GREEN**: M1의 두 줄 교체 (`sma200`, `sma40` -> `#e879f9`). 테스트 전체 통과 확인.
4. **REFACTOR**: 필요 시 테스트 보조 함수 정리. 새 동작 추가 없음.
5. **전체 검증**: `typecheck`, `lint`, `test` 전체, AC-5 grep, AC-7 diff 검사.

### C.2 검증 명령 (run 단계에서 실행)

```
npm --prefix frontend ci
npm --prefix frontend run test -- ChartCellMaColors
npm --prefix frontend run test
npm --prefix frontend run typecheck
npm --prefix frontend run lint
grep -rni "073b4c" frontend/src
git cat-file -e <기준 SHA>^{commit}
git diff -U0 <기준 SHA> -- frontend/src/components/ChartGrid/ChartCell.tsx | grep -E '^[+-]' | grep -vE '^(\+\+\+|---)' | grep -Ei 'lineWidth|addLineSeries|maSeries'
```

`git cat-file -e <기준 SHA>^{commit}`을 AC-7 diff 검사 앞에 실행해 종료 코드 0을 확인한다(기준 SHA가 실제 커밋인지 먼저 확인. 잘못된 SHA에서 diff가 빈 출력으로 조용히 통과하는 것을 막는다). 마지막 두 명령은 출력이 0줄이어야 통과다 (grep 종료 코드 1이 정상). 저장소 루트에서 vitest를 직접 돌리면 `.claude/worktrees`의 테스트까지 수집되어 가짜 실패가 난 전례가 있으므로, 반드시 `npm --prefix frontend`로 실행한다.

## §D. 위험과 대응

| ID | 위험 | 대응 |
| --- | --- | --- |
| R1 | **RS 선과 혼동**: 채택색 `#e879f9`(색상각 292)와 RS 선 `rgba(108,92,231,0.5)`(색상각 247)는 차이가 45도다(0.2.0의 `#c084fc`는 23도였다). RS 선은 굵기 2의 선이고 기본으로 켜져 있으며 이동평균선과 같은 가격 영역을 가로지른다. 불투명 환산 대비비는 3.51이지만 알파 0.5를 배경에 합성하면 `#433b8a`로 대비비 1.81이다 | 장기선은 대비비 6.93이라 합성된 RS 선보다 훨씬 또렷하고, RS 선은 토글 버튼으로 끌 수 있다. 그러나 같은 계열이라 교차 지점에서 헷갈릴 위험은 남는다. 자동 판정이 불가능하므로 DoD에서 RS 선을 켠 상태와 끈 상태로 sma200/sma40 선을 비교하는 수동 확인을 필수 항목으로 둔다. 혼동이 확인되면 M1을 다시 열고 색상각을 RS 선에서 더 벌리는 방향으로 재선정한 뒤 python으로 재측정한다 |
| R2 | 테스트가 차트 배경 `#1a1a2e`를 복제해 쓴다. 배경이 바뀌어도 테스트는 모른다 | 테스트 파일에 상수와 `ChartCell.tsx` 142행 참조 주석을 둔다. 배경 상수화는 범위 밖(spec.md §4) |
| R3 | 안 1(분리) 적용 시 import 경로·순환 의존이 생길 수 있다 | 상수만 담는 리프 모듈이라 순환 가능성이 낮다. `typecheck`와 기존 테스트로 확인 |
| R4 | 색상각은 채도가 낮은 회색(`#9ca3af`)에서 의미가 약하다 | 회색의 색상각 218은 계산값일 뿐이다. 이 SPEC은 기존 회색 선을 바꾸지 않으며, 자홍(채도 약 0.91)과의 차이는 채도·색상각 모두 크다. 최종 판단은 DoD 수동 확인이 맡는다 (spec.md §1.4) |
| R5 | 출처 보고서 내용을 못 봤으므로 카드가 다른 요구를 암시했는지 검증할 수 없다 | 카드 본문의 요구(보이게, 구분되게, 두 지점 변경)만 구현한다. 추가 요구가 있으면 보고서를 확인한 뒤 별도 카드로 다룬다 |
| R6 | AC-7은 `ChartCell.tsx`의 diff만 본다. 선 굵기나 시리즈 생성이 다른 파일로 옮겨져 있으면 놓칠 수 있다 | 변경 예정 파일이 3개로 고정되어 있고(§B.2), DoD가 변경 파일 집합을 정확히 확인하므로 다른 파일 변경은 잡힌다 |

## §E. 하지 않는 일 (계획 수준)

- run 단계, 코드 변경, 커밋, 푸시는 이 문서 작성 범위 밖이다.
- 사용자에게 묻는 일은 오케스트레이터 몫이다. 이 SPEC에는 run 진입 전에 사용자 답변이 필요한 미해결 질문이 없다.
- 시간 추정은 쓰지 않는다.
- `SPEC-WEEKLY-CHART-001` 문서는 수정하지 않는다.

## §F. 참조

- `frontend/src/components/ChartGrid/ChartCell.tsx` 36-50행(색 맵), 60행(`showRsLine`), 142행(배경), 190-198행 부근(MA 시리즈 생성), 202-210행(RS 선), 373행(RS 선 토글 버튼)
- `frontend/eslint.config.js` 17행 (`reactRefresh.configs.vite`)
- `.moai/config/sections/quality.yaml` (`development_mode: "tdd"`)
- `.moai/reports/plan-audit/SPEC-CHART-SMA-COLOR-001-review-1.md` (plan-audit 1차 검토)
- `.claude/rules/moai/development/spec-frontmatter-schema.md` (프론트매터 스키마)
