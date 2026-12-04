# t60 — Sector Analysis '순위 대상 제외' 영역과 작은 그룹 칩 가독성 (SPEC 없음, 웨이브 8)

- 워크트리: /Users/byunjungwon/orca/workspaces/my_chart/t60 (브랜치 WT-excluded-chip-style)
- 시작점: main 02e8de6 (웨이브 8 전 카드 병합본)
- 공통 규칙: .moai/state/orca-trial/common-w8-nospec.md (기준선은 main 02e8de6 기준으로 교체 읽기)

## 기준선 (코드를 고치기 전 측정, 2026-12-04)

- tsc: `tsc --noEmit -p tsconfig.app.json` → 출력 없음, exit 0 (오류 0). `-p tsconfig.test.json` → 출력 없음, exit 0 (오류 0). 직접 실행 확인.
- vitest 전체: `.moai/state/verify/t60/vitest-baseline.log` (실행 뒤 아래에 결과 기록)
- 첫 npm ci는 `.moai/state/verify/` 디렉터리 부재로 리다이렉트 실패(미실행) → mkdir 후 재실행, exit 0.

## 조사 결과

### 사유 코드 전수 확인 (grep, 2026-12-04)

생산자는 my_chart/analysis/sector_metrics.py 3곳뿐이다:

| 줄 | 코드 | 의미 |
|---|---|---|
| 624 | `excess_return_missing` | 초과수익률 산출 불가 |
| 932 | `no_members` | 구성 종목 없음 |
| 937 | `insufficient_members` | 구성 종목 5개 미만 (AG-5) |

그 외 사유 코드는 존재하지 않는다(backend·my_chart·tests 전체 grep). 칩 내부 {value,reason}의
사유(아래 TV_REASON_TITLE)는 별개 계층이며 이미 한글 문구로 표시된다.

### 기존 시험의 사유 원문 단언 목록 (화면 텍스트 단언만)

| 파일 | 줄 | 단언 | 카드 허용 |
|---|---|---|---|
| SectorRankingTable.smallgroups.test.tsx | 142 | `toContain('— excess_return_missing (n=5)')` | 허용 (t57 시험) |
| SectorRankingTable.smallgroups.test.tsx | 148 | `toContain('— insufficient_members (n=3)')` | 허용 (t57 시험) |
| SectorRankingTable.m4.test.tsx | 174 | `getAllByText(/insufficient_members/).length === 2` | **허용 목록 밖 → ask** |

fixture로만 사유 문자열을 쓰고 화면 단언을 하지 않는 파일(영향 없음): SectorAnalysis.smallgroups,
SectorAnalysis.m4(15), SectorAnalysis.minor(81·89·90), M7.regression-gate(241-244),
M7.perf-mobile(173).

### SPEC §5.1 대비 칩 title 정정 (카드 예시와 SPEC 불일치 1건)

카드 예시의 동반 칩 뜻은 '거래대금이 늘어난 비율'이지만 SPEC §5.1 정의는
`tv_breadth_5d` = "동반 상승: 5일 수익률 +5% 이상 종목 비율 %"이다. 카드 지시가
"정확한 정의는 SPEC §5.1을 읽고 맞춘다"고 했으므로 SPEC 정의를 따른다(수익률 기준).

## 변경 사유 표 (사유 코드 → 한글 이름)

| 코드 | 화면 표시 | 원문 코드 위치 |
|---|---|---|
| insufficient_members | 구성 종목 부족 | meta span title |
| no_members | 구성 종목 없음 | meta span title |
| excess_return_missing | 초과수익률 없음 | meta span title |
| (그 밖의 코드) | 원문 그대로 | meta span title |

## CSS 선택자 ↔ className 대조표 (grep 대조, 병합 뒤 리더 화면 확인용)

컴포넌트 className(SectorRankingTable.tsx 제외 영역) ↔ 추가한 CSS 선택자(global.css 끝 블록):

| 컴포넌트 className | CSS 선택자 | 비고 |
|---|---|---|
| `excluded-sectors` (div, 534행) | `.excluded-sectors` | 영역 박스(테두리·배경·작은 글씨 영역) |
| `excluded-sectors-header` (div, 535행) | `.excluded-sectors-header` | 소제목 |
| `excluded-sectors-list` (ul, 538행) | `.excluded-sectors-list` | 점 없음(list-style:none), 들여쓰기 제거 |
| `excluded-sector-item` (li, 540행) | `.excluded-sector-item` (+ `+` 인접 형제 간격) | 한 줄에 한 그룹 |
| `excluded-sector-name` (span, 541행) | `.excluded-sector-name` | 이름 강조 |
| `excluded-sector-meta` (span, 543행) | `.excluded-sector-meta` | 흐린 작은 글씨 |
| `excluded-sector-tv-chips` (span, renderExcludedTvChips) | `.excluded-sector-tv-chips` | 칩 가로 나열·간격(gap 4px) |
| `excluded-tv-chip` (span, 칩 공통) | `.excluded-tv-chip` | 작은 둥근 테두리 상자(radius 4px·패딩·nowrap) |
| `excluded-tv-multiple` | (전용 규칙 없음 — `.excluded-tv-chip` 공통 적용) | |
| `excluded-tv-leader` | (전용 규칙 없음 — 공통 적용) | |
| `excluded-tv-breadth` | (전용 규칙 없음 — 공통 적용) | |
| `excluded-tv-action` | `.excluded-tv-action` | 액션 신호 강조(var(--accent)) |
| `excluded-tv-sample` | (전용 규칙 없음 — 공통 적용) | |
| `excluded-tv-single` | (전용 규칙 없음 — 공통 적용) | |

- 색은 전부 기존 :root 변수만 사용: `--border`, `--bg-secondary`, `--bg-surface`, `--text-primary`, `--text-secondary`, `--text-muted`, `--accent`.
- 톤 참고: `.bump-loading`(2372행, var(--text-muted)+13px), `.sector-parent-major`(3143행, var(--text-muted)+11px)의 작은 흐린 글씨 톤.
- grep 재확인 명령: `grep -n "excluded" frontend/src/styles/global.css` — 3154행 아래 t60 블록만 매칭(기존 규칙 없음 확인 완료).

## 기존 시험에서 바꾼 단언 (허용된 t57 시험만)

파일: `frontend/src/components/SectorAnalysis/__tests__/SectorRankingTable.smallgroups.test.tsx`

1. 142행: `toContain('— excess_return_missing (n=5)')` → `toContain('— 초과수익률 없음 (n=5)')`
2. 148행: `toContain('— insufficient_members (n=3)')` → `toContain('— 구성 종목 부족 (n=3)')`
3. (따라붙은 시험 이름 2건도 새 표시를 말하도록 정정 — 단언 문자열 자체는 위 2건뿐)

SectorAnalysis.smallgroups.test.tsx는 사유 원문을 화면 단언하지 않아(픽스처만) 수정 없음.

## 재현 시험 RED → GREEN → 되돌림 RED (직접 실행, 2026-12-04)

- 신규 시험 파일: `frontend/src/components/SectorAnalysis/__tests__/SectorRankingTable.excludedStyle.t60.test.tsx` (4 시험)
- 구현 전 RED: `vitest run …excludedStyle.t60.test.tsx` → `3 failed | 1 passed (4)`. 실패 3건: 한글 표시·title 원문·칩 title. 통과 1건(모르는 코드 원문 표시)은 기존 동작이 그렇기 때문 — 예상과 일치. 로그: `.moai/state/verify/t60/t60-test-red.log`
- 구현 후 GREEN: 같은 파일 + smallgroups → `11 passed (11)` (t60 4건 + smallgroups 7건). 로그: `.moai/state/verify/t60/t60-test-green.log`
- 되돌림 RED: meta span 한글 변환 1줄(`EXCLUDED_REASON_LABEL[item.reason] ?? item.reason` → `item.reason`)을 되돌리자 신규 시험 2건 실패 관측(`2 failed | 2 passed (4)`) → 복원 → 같은 파일 `4 passed (4)`. 로그: `.moai/state/verify/t60/t60-test-reversion-red.log`
- 칩 title(SPEC §5.1 문구)의 되돌림 RED는 별도로 돌리지 않았다 — 칩 title 단언이 위 GREEN 실행에서 함께 검증된다(title이 비면 '칩 6종마다 title' 시험이 실패). 미관측: 칩 title 문구 자체를 되돌리는 RED는 실행하지 않음.

## 영향 범위 실행 결과 (구현 직후, 전체는 아래 종료 검증)

- 범위 실행(SectorAnalysis 전체 + M7.perf-mobile): `345 passed | 1 failed (346)` — 실패 1건은 `SectorRankingTable.m4.test.tsx:174` `getAllByText(/insufficient_members/)` 로 아래 '허용 목록 밖 시험' 절 참조. 로그: `.moai/state/verify/t60/t60-test-green-scope.log`

## 허용 목록 밖 기존 시험 1줄 수정 — 리더 허용(msg_0e3937d7ad43)

- `SectorRankingTable.m4.test.tsx` 174행 `expect(within(area).getAllByText(/insufficient_members/).length).toBe(2)` — 이 시험은 '사유가 표시된다'는 의도(AC-SUX-019)를 원문 문자열로 단언하고 있다. t60 결정(사유는 한글 표시, 원문은 title)에 따라 원문이 화면 텍스트에서 사라지므로 이 단언은 새 표시에 맞게 고쳐야만 통과한다. 카드 지시가 허용한 것은 t57 시험 2파일뿐이라 공통 규칙 §4에 따라 ask로 물었고, 리더가 옵션 A(1줄 최소 수정)를 승인했다(회신 msg_575378303121, 2026-12-04).
- 수정 내용(조건 이행): 174행을 `/구성 종목 부족/` 2회 단언으로 교체 + 같은 테스트 안에 원문 코드가 사라지지 않았음을 보이는 새 단언 추가(meta span 2개의 title 속성이 'insufficient_members'와 정확히 일치하는지 2회 검사). 단언 수는 줄이지 않았다(1교체+1추가). 같은 파일의 다른 줄은 건드리지 않았다.
- 수정 후: `vitest run SectorRankingTable.m4.test.tsx` → `13 passed (13)`. 로그: `.moai/state/verify/t60/m4-fixed.log`

## 종료 검증 (기준선 비교, 직접 실행 2026-12-04)

- vitest 전체: `1,176 passed (1,176)` / Test Files `1 failed | 146 passed (147)` — 실패 스위트는 기존 수집 실패 1건(`e2e/preset-flow.spec.ts`, Playwright describe 위치 오류)뿐이고 기준선과 같다. 시험 통과 수는 기준선 1,172 → 1,176(+4, 신규 t60 시험). 실패 집합은 기준선과 같음. 로그: `.moai/state/verify/t60/vitest-final.log`
- tsc: `--noEmit -p tsconfig.app.json` → 오류 0, `-p tsconfig.test.json` → 오류 0 — 기준선과 같음.
- 되돌림 RED: §재현 시험 절 참조(2건 실패 관측 → 복원 → 4/4 통과).

## 확인하지 못한 것

- CSS 생김새(실화면) — 시험으로 볼 수 없어 병합 뒤 리더 ego-browser 확인 몫. 선택자↔className 대응은 위 대조표로 grep 확인했다.
- 칩 title 문구(SPEC §5.1 정의)를 하나하나 되돌리는 RED는 실행하지 않았다 — 칩 title 빈 값 검사 시험이 title 존재를 검증하고, 문구 단언('5일 평균 거래대금', '+5%' 포함)은 GREEN 실행에서 함께 통과 확인됐다.
- dev 서버 화면 확인 미실시 — 공통 규칙 §5 금지 항목.

