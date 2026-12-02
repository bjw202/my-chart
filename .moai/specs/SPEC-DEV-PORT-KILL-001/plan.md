# SPEC-DEV-PORT-KILL-001 구현 계획

Tier S. 마일스톤은 M1 하나뿐이다. 의사결정이 바뀔 가능성이 큰 항목을 앞에 두고, 기계적인 치환은 뒤에 둔다.

개정 이력: iter-2(plan-auditor iter-1 지적 반영). REQ 구성이 바뀌었다(REQ-002 호스트 바인딩, REQ-003 프록시 대상, REQ-004 주소 정렬, REQ-005 변경 범위 제한). AC는 7개(AC-001 ~ AC-007)다.

알려진 참고 사항: (D5) 출처 보고서 `.moai/reports/swing-scan-feedback-2026-12-01.md`는 이 워크트리에 없어 F11·F14는 검증하지 못했고 기록 원본은 카드 t32 본문이다. (D6) Tier S 표준은 2개 파일이지만 오케스트레이터 요청에 따라 4개 파일로 구성했으며, 명령과 기대 출력은 `acceptance.md`가 단독으로 소유한다.

## 접근 방식

의사결정 순서(변경 가능성이 큰 순):

1. Vite 프록시 대상을 `127.0.0.1`로 바꾸는 것(REQ-003)은 카드 본문에 없는 인접 변경이다(아래 `[NEEDS CLARIFICATION]` 참고). 사용자가 거부할 수 있다.
2. Vite `server.host`를 `'127.0.0.1'`로 고정한다(REQ-002). `port`와 `strictPort`는 추가하지 않는다.
3. `launch-dev.sh`의 `lsof -ti:PORT` 4곳을 LISTEN 소켓만 고르는 형태로 바꾼다(REQ-001). 카드가 지정한 형태는 `lsof -ti tcp:PORT -sTCP:LISTEN`이며 이 형태를 쓴다. 검증은 이 형태에 묶이지 않고 LISTEN 필터를 갖춘 올바른 형태를 모두 허용한다(AC-001, AC-003). `2>/dev/null`, `|| true`, `kill -9` 대 `kill`의 구분은 그대로 둔다.
4. `launch-dev.sh`의 준비 확인·브라우저 열기 URL 3곳을 `127.0.0.1`로 치환한다(REQ-004).

`frontend/playwright.config.ts`는 정렬 기준이므로 변경하지 않는다(REQ-005).

### [NEEDS CLARIFICATION: Vite 프록시 대상 변경 승인]

카드 본문은 "Vite 개발 서버 바인딩 주소를 e2e와 맞춘다"까지만 말한다. 프록시 대상(`http://localhost:8000` -> `http://127.0.0.1:8000`)은 백엔드가 `127.0.0.1`에서만 듣는 지금, Node 17 이상에서 `localhost`가 `::1`로 풀리면 백엔드를 놓칠 수 있다는 판단에서 범위에 포함했다. 이 판단은 `::1` 해석을 실제로 관측한 것이 아니라 일반 동작에 근거한 추정이다.

이 항목은 사용자가 결정한다. 사용자가 거부하면 REQ-003과 AC-005를 통째로 제거하고 아래 수정 예정 파일 표의 `vite.config.ts` 10행 항목을 뺀다. REQ-002와 AC-004는 그대로 유지된다. 승인되면 이 마커를 제거한다.

## 수정 예정 파일

| 파일 | 줄 범위 | 변경 내용 | REQ |
|------|---------|-----------|-----|
| `launch-dev.sh` | 13-14 | `lsof -ti:8000`, `lsof -ti:5173` 를 `lsof -ti tcp:8000 -sTCP:LISTEN`, `lsof -ti tcp:5173 -sTCP:LISTEN` 로 치환 (`kill -9`, `2>/dev/null`, `\|\| true` 유지) | REQ-001 |
| `launch-dev.sh` | 24 | `curl -s http://localhost:8000/health` 를 `http://127.0.0.1:8000/health` 로 | REQ-004 |
| `launch-dev.sh` | 39 | `curl -s http://localhost:5173` 를 `http://127.0.0.1:5173` 로 | REQ-004 |
| `launch-dev.sh` | 46 | `open -a "Google Chrome" "http://localhost:5173"` 를 `http://127.0.0.1:5173` 로 | REQ-004 |
| `launch-dev.sh` | 56-57 | 종료 정리의 `lsof -ti:8000`, `lsof -ti:5173` 를 13-14행과 같은 LISTEN 필터 형태로 치환 (`kill` 기본 신호, `\|\| true` 유지) | REQ-001 |
| `frontend/vite.config.ts` | 7-14 (`server` 블록) | `host: '127.0.0.1'` 추가. `port`, `strictPort` 추가 금지 | REQ-002 |
| `frontend/vite.config.ts` | 10 | 프록시 `target` 을 `'http://127.0.0.1:8000'` 로 변경 (승인 대기) | REQ-003 |

변경하지 않는 파일(명시): `frontend/playwright.config.ts`(정렬 기준), `dev.sh`, `backend/` 전체, 문서 파일(REQ-005).

## 다른 카드와 겹칠 수 있는 파일

- `launch-dev.sh` 는 개발 서버 기동의 단일 진입점이라 다른 카드(예: 개발 환경 정비, 알림·로그 개선, 경로 하드코딩 정리 계열)가 같은 파일을 만질 가능성이 높다. 특히 7행 `ROOT` 하드코딩 경로와 18행 uvicorn 기동 줄 근처는 인접 변경이 일어나기 쉽다. 본 SPEC의 변경은 13-14, 24, 39, 46, 56-57행에 한정되어 줄 단위 충돌 범위는 작지만, 같은 파일을 수정하는 카드와는 병합 순서를 맞춰야 한다. 이는 파일 구조에서 추정한 가능성이며 실제 대기 중인 카드를 확인한 것이 아니다.
- `frontend/vite.config.ts` 는 `test` 블록(15-20행, vitest 설정)을 공유한다. 이미 완료된 SPEC-TEST-HERMETIC-001에서도 이 파일의 vitest root/include 고정이 후보로 언급되었으므로, 다른 카드가 `test` 블록을 수정하면 인접 줄이라 병합 충돌이 날 수 있다. 본 SPEC은 `server` 블록(7-14행)만 만진다.
- 위 두 파일은 모두 단일 워크트리(카드당 하나)에서 작업하되, 통합 시 다른 카드의 변경이 먼저 들어와 있으면 줄 번호가 달라질 수 있다. run 단계는 줄 번호가 아니라 패턴(`lsof`, `localhost`)으로 대상을 다시 찾아야 한다.
- 범위 가드(AC-007)는 허용 집합 밖의 파일 변경을 막으므로, 다른 카드의 변경이 같은 브랜치에 병합되어 들어오면 그 파일이 허용 집합 밖으로 잡혀 FAIL할 수 있다. 그 경우 병합으로 들어온 변경인지 본 카드의 변경인지 구분해 판정한다.

## 마일스톤

### M1 — 포트 종료 범위 축소와 주소 정렬 (단일 마일스톤)

- `launch-dev.sh` 와 `frontend/vite.config.ts` 를 위 표대로 수정한다.
- 위험이 가장 큰 항목(프록시 대상)을 먼저 적용하고 정적 검증으로 확인한 뒤, 기계적 치환을 적용한다.
- 완료 조건: `acceptance.md` 의 AC-001 ~ AC-007 모두 통과. REQ-003이 거부되면 AC-005를 뺀 나머지 전부.

## 검증 방식 (개발 서버를 기동하지 않는다)

정적 검증이 기본이고, REQ-001의 핵심 주장(연결만 된 클라이언트는 종료되지 않는다)은 격리된 임시 소켓으로 동작을 검증한다. 각 명령의 기대 출력은 `acceptance.md` 에 있다.

1. 문법·보존: `bash -n launch-dev.sh`, 종료 신호 패턴 개수 (AC-002).
2. LISTEN 필터: `lsof` 로 시작하는 모든 줄이 `-sTCP:LISTEN` 을 포함하고 맨 `lsof -ti:` 형태가 0건 (AC-001). 올바른 대체 형태도 통과한다.
3. 동작 검증(필수, AC-003): `launch-dev.sh` 의 포트 정리 줄 4개를 그대로 뽑아 리터럴 포트 8000·5173 만 임시 포트로 치환해 실행한다. 작업 폴더 밖의 세션 임시 폴더에서 파이썬으로 listener 프로세스와 client 프로세스를 따로 띄우고, 줄 실행 뒤 client 는 살아 있고 listener 만 종료되는지 확인한다. 개발 서버는 기동하지 않으며 종료되는 것은 임시 프로세스뿐이다. plan 단계에서 수정 전 텍스트(4줄 모두 client 까지 종료, FAIL)와 고친 임시 복사본 2종(둘 다 PASS)으로 판별력을 이미 확인했다.
4. Vite 설정: `host: '127.0.0.1'`, `strictPort`·`port:` 부재 (AC-004). 프록시 `target` 과 `localhost` 부재 (AC-005, 승인 대기).
5. URL 정렬: `(curl|open).*localhost` 0건, `127.0.0.1:(8000|5173)` 3건 (AC-006).
6. 범위 가드(AC-007): 커밋된 변경(`git diff --name-only main...HEAD`), 작업 트리·스테이징 변경(`git diff --name-only HEAD`), 미추적 파일(`git ls-files --others --exclude-standard`)을 합쳐 허용 집합과 비교한다. `.moai/` 전체가 아니라 이 SPEC 디렉터리, `.moai/reports/plan-audit/`, 런타임 로그 `.moai/logs/` 만 허용한다. plan 단계에서 임시 복제본으로 9개 시나리오를 실행해 판별력을 확인했다.

## 위험과 대응

| 위험 | 영향 | 대응 |
|------|------|------|
| 열리는 주소가 `localhost` 에서 `127.0.0.1` 로 바뀌어 브라우저 저장소 출처가 달라짐 (`ThemeAnalysis` localStorage 캐시가 첫 진입 시 한 번 비어 있음) | 낮음 | 캐시 미스 시 서버에서 다시 가져오므로 기능 영향 없음. 사용자에게 1회성임을 안내 |
| 기존 북마크 `http://localhost:5173` 접속 | 낮음 | 브라우저는 `localhost` 를 IPv4·IPv6 모두 시도하는 것이 일반적이고 CORS 도 두 출처를 이미 허용한다. 다만 `host: '127.0.0.1'` 로 바인딩하면 `::1` 로만 풀리는 환경에서는 `localhost` 접속이 실패할 수 있다. 실제 접속 관측은 하지 않았으므로 미검증 위험으로 남긴다 |
| `lsof` 필터 문법 차이로 종료 대상이 비어 서버 재기동 시 포트 충돌 | 중간 | 소켓 실험에서 필터 동작을 관측했고(spec.md 조사 결과 2) AC-003 이 스크립트 자체 텍스트로 재현한다. `\|\| true` 를 유지해 `set -e` 로 스크립트가 죽지 않게 한다 |
| 다른 카드와 같은 파일 수정으로 병합 충돌 | 낮음 | 위 "다른 카드와 겹칠 수 있는 파일" 참고. 패턴 기준으로 재적용 |
| `dev.sh` 로 띄운 Vite 도 `host` 고정의 영향을 받음 | 낮음 | `dev.sh` 는 `vite.config.ts` 를 그대로 읽으므로 같은 주소로 바인딩된다. 안내 문구만 `localhost` 로 남는 외형상 불일치이며 범위 밖으로 둔다 |
| `launch-dev.sh` 7행 `ROOT` 가 이 워크트리가 아닌 주 체크아웃 경로를 가리킴 | 낮음 | 데스크톱 런처에는 변경이 그 체크아웃에 반영된 뒤에야 적용된다. 본 SPEC 범위 밖이며 알림만 남긴다 |

## 참조

- `launch-dev.sh`, `frontend/vite.config.ts`, `frontend/playwright.config.ts`
- 출처: 카드 t32 본문 (인용된 swing-scan 보고서 파일은 이 워크트리에 없음, D5)
- 선행 변경: main 커밋 f032cce (백엔드 `127.0.0.1` 바인딩)
- plan-auditor iter-1 보고서: `.moai/reports/plan-audit/SPEC-DEV-PORT-KILL-001-iter1.md`
