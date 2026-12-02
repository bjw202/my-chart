# SPEC-DEV-PORT-KILL-001 — 진행 기록 (progress.md)

## §E.1 Plan-phase Audit-Ready Signal

- plan_complete_at: 2026-12-02T02:22:00Z
- plan_status: audit-ready

```yaml
plan_status: audit-ready
plan_complete_at: 2026-12-02T02:22:00Z
plan_revision: iter-2
tier: S
artifacts: [spec.md, plan.md, acceptance.md, progress.md]
spec_id: SPEC-DEV-PORT-KILL-001
card: t32
notes: >
  iter-1 plan-auditor 판정 FAIL 0.79를 받아 iter-2로 개정했다.
  반영: D1(범위 가드 AC-007이 커밋·미커밋·스테이징·미추적 변경을 모두 보고 .moai/ 허용을
  SPEC 디렉터리·plan-audit 보고서·런타임 로그로 좁힘), D2(동작 검증 AC-003을 필수로 승격,
  launch-dev.sh의 실제 포트 정리 줄을 임시 listener+client에 실행), D3(REQ-002를 호스트
  바인딩과 프록시 대상으로 분리), D4(AC-007을 REQ-005에 연결), D8(AC-001이 올바른 LISTEN
  필터 형태를 모두 허용). D5(출처 보고서 파일이 이 워크트리에 없음)와 D6(4개 파일 구성)은
  알려진 참고 사항으로 spec.md와 plan.md에 기록했다. D7(progress.md 자리표시 제목이
  시대 분류에 영향)은 §E.2~§E.4 자리표시 제목을 그대로 두는 알려진 참고 사항이다.
  [NEEDS CLARIFICATION] 1건(Vite 프록시 대상 변경 승인, plan.md)은 사용자 결정 대기 상태로
  열려 있으며 해소하지 않았다. 해소 전에는 Implementation Kickoff Approval을 진행할 수 없다.
  [v0.1.2 개정, 2026-12-02] 사용자가 프록시 대상을 바꾸지 않기로 결정해 마커를 해소했다.
  프록시 REQ와 AC를 삭제하고 번호를 당겼다(REQ 4개, AC 6개). plan-auditor iter-2 부채
  D9~D12를 반영했다(AC-001 완화, AC-006 파일명 끝 앵커, 문구 정리). 위 notes의 AC·REQ 번호는
  v0.1.1 기준이다.
```

## §E.2 Run-phase Evidence

run 커밋 39b7ec1(`fix(SPEC-DEV-PORT-KILL-001): t32 M1 ...`). 아래는 이 커밋(HEAD 39b7ec1)에서 `acceptance.md`의 코드 블록을 그대로 추출해 실행한 결과다. 명령은 모두 저장소 루트에서, AC-003은 `TMPDIR`을 세션 임시 폴더로 두고 실행했다.

| AC | 명령 | 출력 끝부분 |
|----|------|-------------|
| AC-001 | acceptance.md AC-001 블록 | `PASS` |
| AC-002 | `bash -n` + `grep -c` 2종 | `SYNTAX_OK`, `2`, `2` |
| AC-003 | acceptance.md AC-003 블록(임시 포트, 인자 `launch-dev.sh` 절대 경로) | 네 줄 모두 `OK   client 생존, listener 종료`, 마지막 줄 `PASS` |
| AC-004 | acceptance.md AC-004 블록 | `PASS` |
| AC-005 | acceptance.md AC-005 블록(주소 정렬) | `PASS` |
| AC-006 | acceptance.md AC-006 블록(범위 가드) | `PASS` |

실제 개발 서버 불변 확인: 실행 전후 `lsof -nP -iTCP:8000 -iTCP:5173 -sTCP:LISTEN`이 같은 두 프로세스(PID 59160 `127.0.0.1:8000`, PID 59234 `[::1]:5173`)를 보였다. `launch-dev.sh`, `dev.sh`, uvicorn, vite는 실행하지 않았다.

미관측: 실제 브라우저가 연결된 상태의 종단 동작, `localhost` 북마크 접속, Playwright e2e, Vite를 실제로 `127.0.0.1`에 바인딩해 띄우는 것, 프록시가 `::1`에서 백엔드를 놓치는지(프록시 대상은 사용자 결정으로 변경하지 않음).

## §E.3 Run-phase Audit-Ready Signal

```yaml
run_status: audit-ready
run_commit_sha: 39b7ec1
acs: [AC-001, AC-002, AC-003, AC-004, AC-005, AC-006]
ac_result: 6/6 PASS
```

## §E.4 Sync-phase Audit-Ready Signal

```yaml
sync_status: audit-ready
sync_commit_sha: c1103ff
changelog: 없음 (REQ-004가 문서 파일 수정을 금지하고 AC-006이 CHANGELOG.md를 허용 집합 밖으로 판정해 항목을 되돌렸다)
spec_status: completed
pr: none (push·PR·main 병합은 하지 않음, 카드 t32 지시)
```

sync-auditor 독립 감사는 이 카드 지시 범위(커밋까지)에 포함되지 않아 실행하지 않았다.
