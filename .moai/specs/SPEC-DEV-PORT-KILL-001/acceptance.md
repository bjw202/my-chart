# SPEC-DEV-PORT-KILL-001 인수 기준

모든 검증은 저장소 루트에서 bash로 실행하며 개발 서버를 기동하지 않는다. 각 AC는 명령과 기대 결과가 이진(통과/실패)으로 판정된다. 이 파일이 명령과 기대 출력의 기준이고, `spec.md` 4절은 대응표 요약이다.

기준선(수정 전) 관측, 2026-12-02: 이 파일의 코드 블록을 그대로 추출해 수정 전 트리에서 일곱 AC를 모두 실행했다. AC-001 FAIL(`N=4 L=0 bare=4`), AC-002 통과(`SYNTAX_OK`, 2, 2 — 보존 확인용이라 처음부터 통과), AC-003 FAIL(네 줄 모두 client 종료), AC-004 FAIL, AC-005 FAIL, AC-006 FAIL. AC-007은 `.moai/state/` 허용을 추가하기 전에는 훅이 다시 쓴 `.moai/state/session-memo.md` 때문에 FAIL했고, 허용 집합에 포함한 뒤 아래 사전 관측 절의 결과를 얻었다.

## AC-001 — LISTEN 필터 적용 (REQ-001)

**Given** `launch-dev.sh` 수정이 끝난 상태에서
**When** `lsof`로 시작하는 줄을 모두 세고, 그 중 `-sTCP:LISTEN`을 포함한 줄을 센다
**Then** 두 값이 같고 4이며, `-sTCP:LISTEN` 없이 포트만 지정하는 맨 `lsof -ti:PORT` 형태는 0건이다. LISTEN 필터를 갖춘 올바른 형태(`lsof -ti tcp:PORT -sTCP:LISTEN`, `lsof -nP -iTCP:PORT -sTCP:LISTEN -t` 등)는 모두 통과한다.

```bash
N=$(grep -cE '^[[:space:]]*lsof[[:space:]]' launch-dev.sh)
L=$(grep -E '^[[:space:]]*lsof[[:space:]]' launch-dev.sh | grep -c -- '-sTCP:LISTEN')
B=$(grep -cE 'lsof -ti:' launch-dev.sh)
[ "$N" = "4" ] && [ "$L" = "$N" ] && [ "$B" = "0" ] && echo PASS || echo "FAIL N=$N L=$L bare=$B"
```

기대 출력: `PASS`

## AC-002 — 종료 신호와 문법 보존 (REQ-001)

**Given** 같은 파일에서
**When** 문법을 검사하고, 시작 시 정리(`kill -9`) 2곳과 종료 시 정리(기본 신호) 2곳의 형태를 센다
**Then** 문법 오류가 없고, `kill -9` 형태 2건과 기본 `kill` 형태 2건이 각각 `2>/dev/null || true`와 함께 유지된다

```bash
bash -n launch-dev.sh && echo SYNTAX_OK
grep -cE 'xargs kill -9 2>/dev/null \|\| true' launch-dev.sh   # 기대: 2
grep -cE 'xargs kill 2>/dev/null \|\| true' launch-dev.sh      # 기대: 2
```

기대 출력: `SYNTAX_OK`, `2`, `2`

## AC-003 — 연결만 된 클라이언트는 종료되지 않는다 (REQ-001, 필수, 동작 검증)

**Given** 임의 포트에서 듣는 listener 프로세스와 그 포트에 연결한 client 프로세스가 별개로 떠 있을 때
**When** `launch-dev.sh`의 포트 정리 줄 네 개를 그대로 뽑아(리터럴 포트 8000·5173만 임시 포트로 치환) 실행하면
**Then** 네 줄 모두에서 client는 살아 있고 listener는 종료된다

이 AC는 `launch-dev.sh` 자신의 텍스트를 실행하므로 수정 전후를 구분한다. 어떤 올바른 LISTEN 필터 형태도 통과하고, 수정 전 텍스트는 client까지 종료해 FAIL한다. 종료되는 것은 이 AC가 띄운 임시 프로세스뿐이다. 줄이 포트를 변수로 참조하면 `set -u` 때문에 실패하므로 실제 8000·5173 프로세스는 건드리지 않는다. 임시 파일은 `TMPDIR`에 만들므로 세션 임시 폴더를 지정해서 실행한다. `Killed`·`Terminated` 형태의 작업 종료 메시지는 정상 출력이다.

```bash
# 사용: TMPDIR=<세션 임시 폴더> bash <이 블록을 저장한 파일> [launch-dev.sh 경로]
F=${1:-launch-dev.sh}
W=$(mktemp -d "${TMPDIR:-/tmp}/ac003.XXXXXX")
LINES=$(grep -E '^[[:space:]]*lsof[[:space:]]' "$F")
N=$(printf '%s\n' "$LINES" | grep -c .)
fails=0
[ "$N" = "4" ] || { echo "FAIL: 포트 정리 줄 수=$N (기대 4)"; fails=1; }
while IFS= read -r line; do
  [ -n "$line" ] || continue
  rm -f "$W/port"
  python3 -I -c 'import socket,time;s=socket.socket();s.bind(("127.0.0.1",0));s.listen(5);print(s.getsockname()[1],flush=True);c,_=s.accept();time.sleep(30)' > "$W/port" &
  LP=$!
  for _ in $(seq 1 50); do [ -s "$W/port" ] && break; sleep 0.1; done
  P=$(cat "$W/port")
  python3 -I -c 'import socket,sys,time;c=socket.create_connection(("127.0.0.1",int(sys.argv[1])));time.sleep(30)' "$P" &
  CP=$!
  sleep 0.5
  cmd=$(printf '%s' "$line" | sed -E "s/8000|5173/$P/g")
  bash -c "set -euo pipefail; $cmd"
  sleep 0.5
  st=$(ps -o stat= -p "$LP" 2>/dev/null | tr -d ' ')
  if kill -0 "$CP" 2>/dev/null && { [ -z "$st" ] || [ "${st#Z}" != "$st" ]; }; then
    echo "OK   client 생존, listener 종료: $line"
  else
    echo "FAIL client=$(kill -0 "$CP" 2>/dev/null && echo alive || echo killed) listener_stat='${st:-gone}': $line"; fails=$((fails+1))
  fi
  kill "$CP" "$LP" 2>/dev/null; wait "$CP" "$LP" 2>/dev/null
done <<< "$LINES"
rm -rf "$W"
[ "$fails" = "0" ] && echo PASS || echo FAIL
```

기대 출력: 네 줄 모두 `OK ...`, 마지막 줄 `PASS`

plan 단계 사전 관측(2026-12-02): 수정 전 텍스트에서 네 줄 모두 `FAIL client=killed`로 끝나 마지막 줄이 `FAIL`이었다. `lsof -ti tcp:PORT -sTCP:LISTEN` 형태로 고친 임시 복사본과 `lsof -nP -iTCP:PORT -sTCP:LISTEN -t` 형태로 고친 임시 복사본은 각각 네 줄 모두 `OK`, 마지막 줄 `PASS`였다. 실행 후 남은 프로세스는 없었다.

## AC-004 — Vite 호스트 바인딩 (REQ-002)

**Given** `frontend/vite.config.ts` 수정이 끝난 상태에서
**When** 호스트 지정과 금지 항목을 검사한다
**Then** `host: '127.0.0.1'`이 정확히 1건 있고, `strictPort` 지정과 `port:` 지정은 0건이다

```bash
F=frontend/vite.config.ts
[ "$(grep -cE "host:[[:space:]]*'127\.0\.0\.1'" $F)" = "1" ] \
 && [ "$(grep -cE 'strictPort|^[[:space:]]*port:' $F)" = "0" ] && echo PASS || echo FAIL
```

기대 출력: `PASS`

## AC-005 — Vite 프록시 대상 (REQ-003)

REQ-003이 사용자 승인 대기 상태이므로, 사용자가 거부하면 이 AC와 REQ-003을 함께 제거한다. AC-004는 영향을 받지 않는다.

**Given** `frontend/vite.config.ts` 수정이 끝난 상태에서
**When** 프록시 대상과 `localhost` 잔존을 검사한다
**Then** 프록시 `target: 'http://127.0.0.1:8000'`이 정확히 1건 있고 `localhost`는 0건이다

```bash
F=frontend/vite.config.ts
[ "$(grep -cE "target:[[:space:]]*'http://127\.0\.0\.1:8000'" $F)" = "1" ] \
 && [ "$(grep -c 'localhost' $F)" = "0" ] && echo PASS || echo FAIL
```

기대 출력: `PASS`

## AC-006 — 준비 확인과 브라우저 열기 주소 정렬 (REQ-004)

**Given** `launch-dev.sh` 수정이 끝난 상태에서
**When** `curl`·`open` 줄의 호스트를 검사한다
**Then** `localhost`를 쓰는 `curl`·`open` 줄이 0건이고, `127.0.0.1:8000` 또는 `127.0.0.1:5173`을 쓰는 줄이 정확히 3건(백엔드 확인, 프론트엔드 확인, 브라우저 열기)이다

```bash
[ "$(grep -cE '(curl|open).*localhost' launch-dev.sh)" = "0" ] \
 && [ "$(grep -cE '127\.0\.0\.1:(8000|5173)' launch-dev.sh)" = "3" ] && echo PASS || echo FAIL
```

기대 출력: `PASS`

## AC-007 — 변경 범위 가드 (REQ-005)

**Given** 카드 작업 브랜치에서
**When** 커밋된 변경, 작업 트리·스테이징 변경, 미추적 파일을 모두 합쳐 변경 파일 목록을 만들고 허용 집합과 비교한다
**Then** 허용 집합 밖의 파일이 0건이다

허용 집합:

- `launch-dev.sh`
- `frontend/vite.config.ts`
- `.moai/specs/SPEC-DEV-PORT-KILL-001/` 아래 전체
- `.moai/reports/plan-audit/` 아래 전체 (plan-auditor 보고서)
- `.moai/logs/` 아래 전체 (런타임이 쓰는 로그. 이 SPEC 작성 전부터 이 워크트리에 미추적 상태로 있었고 변경 대상이 아니다)
- `.moai/state/` 아래 전체 (런타임 상태 파일. 추적 파일 `.moai/state/session-memo.md`를 세션 훅(PreCompact)이 세션 ID와 작업 디렉터리로 다시 쓰므로, 카드와 무관하게 매 세션 변경으로 잡힌다. 2026-12-02 관측)

`.moai/` 전체를 허용하지 않는다. 다른 SPEC 디렉터리나 `.moai/config/` 같은 경로의 변경은 FAIL한다. `main`은 로컬 브랜치 `main`을 가리킨다. 런타임 경로 두 곳(`.moai/logs/`, `.moai/state/`)은 커밋 대상이 아니므로 커밋할 때는 경로를 명시해 스테이징해야 한다(`git add -A` 금지).

```bash
ALLOWED='^(launch-dev\.sh|frontend/vite\.config\.ts|\.moai/specs/SPEC-DEV-PORT-KILL-001/|\.moai/reports/plan-audit/|\.moai/logs/|\.moai/state/)'
OUT=$({ git diff --name-only main...HEAD; git diff --name-only HEAD; git ls-files --others --exclude-standard; } | sort -u | grep -vE "$ALLOWED")
if [ -z "$OUT" ]; then echo PASS; else echo "FAIL: $(echo $OUT)"; fi
```

기대 출력: `PASS`

이 명령은 세 가지 출처를 합친다. `git diff --name-only main...HEAD`는 커밋된 변경, `git diff --name-only HEAD`는 스테이징·미스테이징된 추적 파일 변경(삭제 포함), `git ls-files --others --exclude-standard`는 미추적 파일이다.

plan 단계 사전 관측(2026-12-02): 이 절의 코드 블록을 그대로 추출해 실행했다. 실제 트리에서 `PASS`. 임시 복제본에서 시나리오별 결과는 다음과 같다. 깨끗한 트리 PASS, `.moai/state/session-memo.md` 수정 PASS(런타임 허용), `launch-dev.sh` 미커밋 수정 PASS, `frontend/vite.config.ts` 미커밋 수정 PASS, `dev.sh` 미커밋 수정 FAIL(`dev.sh`), 미추적 `backend/n.py` FAIL, `frontend/playwright.config.ts` 스테이징만 한 수정 FAIL, `dev.sh` 커밋된 수정 FAIL, 미추적 `.moai/specs/OTHER/s.md` FAIL, `.moai/config/sections/quality.yaml` 수정 FAIL. 직전 버전의 세 점 비교 단독 명령은 미커밋·미추적 변경을 보지 못했다(plan-auditor iter-1 D1).

## 경계 사례와 완료 정의

- 경계 사례: 포트에 LISTEN 프로세스가 없으면 파이프 앞 단계가 빈 출력을 내고 `|| true` 때문에 스크립트는 계속 진행해야 한다(AC-002가 `|| true` 보존을 확인하고, 빈 포트에서 `lsof -ti tcp:PORT -sTCP:LISTEN`이 종료 코드 1을 내도 `set -euo pipefail`을 통과함은 감사에서 관측되었다).
- 미검증 항목(명시): 실제 개발 서버 기동 상태에서 브라우저가 종료되지 않는다는 종단 관측, `localhost` 북마크 접속, `localhost`가 `::1`로 풀리는 환경, Playwright e2e 실행은 본 SPEC의 검증 범위에 포함하지 않았다. AC-003은 임시 소켓에 대한 동작 검증이며 실제 Chrome·Vite를 쓰지 않는다. `lsof` 동작은 macOS 한 환경에서만 관측했다.
- 완료 정의: AC-001 ~ AC-007 통과(위 명령 출력 인용). REQ-003이 거부되면 REQ-003과 AC-005를 뺀 나머지 전부 통과. 변경은 허용 집합 안에 한정.
