---
id: SPEC-DEV-PORT-KILL-001
title: "개발 서버 스크립트의 포트 종료 범위 축소와 로컬 주소 정렬"
version: "0.1.1"
status: draft
created: 2026-12-02
updated: 2026-12-02
author: manager-spec
priority: P2
phase: "v0.6.0 target"
module: "launch-dev.sh, frontend/vite.config.ts"
lifecycle: spec-anchored
tier: S
tags: "dev-server, launch-dev, lsof, vite, loopback, playwright, kanban-t32"
---

# SPEC-DEV-PORT-KILL-001 — 개발 서버 스크립트의 포트 종료 범위 축소와 로컬 주소 정렬

## HISTORY

| 버전 | 날짜 | 변경 내용 |
|------|------|-----------|
| 0.1.0 | 2026-12-02 | 최초 작성 (칸반 카드 t32, plan-phase, Tier S) |
| 0.1.1 | 2026-12-02 | plan-auditor iter-1 지적 반영. REQ-002를 호스트 바인딩(REQ-002)과 프록시 대상(REQ-003)으로 분리하고 기존 REQ-003을 REQ-004로 이동. 변경 범위 제한 요구사항 REQ-005 추가(AC-007의 근거). 동작 검증 AC-003을 필수로 승격. 범위 가드 AC-007이 미커밋·미추적 변경까지 보도록 재작성. AC-001은 올바른 LISTEN 필터 형태를 모두 허용하도록 완화 |

## 1. 배경 및 문제 정의

`launch-dev.sh`는 개발 서버를 띄우기 전과 종료할 때 포트 8000·5173을 쓰는 프로세스를 정리한다. 현재 이 정리는 `lsof -ti:PORT | xargs kill` 형태인데, 이 조회는 포트를 **듣고 있는(LISTEN) 서버**뿐 아니라 그 포트에 **연결해 있는 클라이언트**(예: 5173에 접속 중인 브라우저)까지 모두 잡는다. 그 결과 스크립트를 다시 실행하거나 종료할 때 사용자가 쓰던 브라우저가 함께 강제 종료될 수 있다.

두 번째 문제는 주소 불일치다. 백엔드는 이미 `127.0.0.1`에만 바인딩하도록 바뀌었지만(main 커밋 f032cce), Vite 개발 서버는 `host`가 지정되지 않아 기본값 `localhost`로 바인딩한다. `localhost`는 환경에 따라 `::1`(IPv6)로 풀릴 수 있어, e2e 설정(`frontend/playwright.config.ts`)이 쓰는 `127.0.0.1:5173`과 어긋날 수 있다. 같은 이유로 Vite 프록시 대상 `http://localhost:8000`도, 백엔드가 `127.0.0.1`에서만 듣는 지금은 `::1`로 풀리면 백엔드를 놓칠 수 있다.

출처: 칸반 카드 t32 본문(기록 원본). 카드가 인용한 swing-scan 장부 F11·F14(`.moai/reports/swing-scan-feedback-2026-12-01.md` Q1)의 보고서 파일은 이 워크트리에 없어 F11·F14 항목은 여기서 검증하지 못했다(알려진 참고 사항 5절 참조).

## 2. 조사 결과 (직접 관측한 사실)

1. `launch-dev.sh` 13·14행은 `lsof -ti:8000|5173 ... | xargs kill -9`, 56·57행은 `... | xargs kill`을 쓴다. 네 곳 모두 `-sTCP:LISTEN` 필터가 없다.
2. 소켓 실험으로 차이를 확인했다(2026-12-02, 임시 listener+client, 임시 포트). 맨 `lsof -ti:PORT`는 listener PID와 client PID 둘 다 반환했고, `lsof -ti tcp:PORT -sTCP:LISTEN`은 listener PID만 반환했다. 이어서 현재 `launch-dev.sh`의 네 줄을 임시 포트로 바꿔 실행하자 네 줄 모두 연결된 client까지 종료했다(AC-003이 이 실험을 재현한다).
3. `launch-dev.sh` 24행(`curl http://localhost:8000/health`), 39행(`curl http://localhost:5173`), 46행(`open -a "Google Chrome" "http://localhost:5173"`)이 `localhost`를 쓴다. 49행 알림 문구는 호스트명 없이 `Backend :8000 / Frontend :5173`이므로 주소 정렬 대상이 아니다.
4. `frontend/playwright.config.ts`는 `use.baseURL = 'http://127.0.0.1:5173'`이고 `webServer` 블록이 없다. 정렬의 기준점이다.
5. `frontend/vite.config.ts`의 `server`에는 `proxy['/api'].target = 'http://localhost:8000'`만 있고 `host`·`port`·`strictPort`가 없다.
6. `backend/main.py:92`의 CORS 허용 출처에는 `http://localhost:5173`과 `http://127.0.0.1:5173`이 이미 둘 다 있다. 변경이 필요 없다.
7. 브라우저 저장소는 출처(origin)별로 분리된다. `frontend/src/components/ThemeAnalysis/ThemeAnalysis.tsx`는 localStorage 캐시를 쓴다. 열리는 주소가 `localhost:5173`에서 `127.0.0.1:5173`으로 바뀌면 첫 진입 시 캐시가 한 번 비어 있게 된다(캐시 미스 시 서버에서 다시 가져오므로 기능 영향은 낮음).

## 3. 요구사항 (GEARS)

### REQ-001 — 포트 정리는 LISTEN 소켓만 대상으로 한다 (Event-driven)

**When** `launch-dev.sh`가 포트 8000 또는 5173의 기존 프로세스를 정리할 때(시작 시 정리와 종료 시 정리 모두), the script shall 해당 포트를 LISTEN 상태로 점유한 프로세스만 선택하여 종료하고, 그 포트에 연결만 되어 있는 클라이언트 프로세스(브라우저 등)는 종료하지 않아야 한다. 종료 신호의 종류(시작 시 `-9`, 종료 시 기본 신호)와 실패 무시 동작은 기존과 같아야 한다.

### REQ-002 — Vite 개발 서버는 루프백 주소에 바인딩한다 (Ubiquitous)

The Vite dev server shall `127.0.0.1`에 바인딩하여, e2e 기준 주소(`127.0.0.1:5173`) 및 백엔드 바인딩 주소와 일치해야 한다. 포트 번호는 바꾸지 않으며 `strictPort`를 추가하지 않는다.

### REQ-003 — Vite 개발 서버는 `/api`를 루프백 주소의 백엔드로 프록시한다 (Ubiquitous)

The Vite dev server shall `/api` 요청을 `http://127.0.0.1:8000`의 백엔드로 프록시해야 한다.

이 요구사항은 카드 본문에 없는 인접 변경이며 사용자 승인 대기 상태다(`plan.md`의 `[NEEDS CLARIFICATION]` 참조). 사용자가 거부하면 REQ-003과 AC-005만 떼어내면 되고 REQ-002는 그대로 남는다.

### REQ-004 — 준비 확인과 브라우저 열기는 바인딩 주소와 같은 주소를 쓴다 (Ubiquitous)

The `launch-dev.sh` script shall 백엔드 준비 확인, 프론트엔드 준비 확인, Chrome 열기에 `127.0.0.1` 주소(`127.0.0.1:8000`, `127.0.0.1:5173`)를 사용하여, 실제 바인딩 주소와 접속 주소가 어긋나지 않아야 한다.

### REQ-005 — 변경 범위 제한 (Unwanted)

The change set shall not `frontend/playwright.config.ts`, `dev.sh`, `backend/` 아래의 파일, 문서 파일을 수정하지 않아야 하며, 수정되는 파일은 `launch-dev.sh`, `frontend/vite.config.ts`, 그리고 본 SPEC의 산출물로 한정되어야 한다.

## 4. 인수 기준 요약

상세한 검증 명령은 `acceptance.md`에 있다. 이 절은 AC와 REQ의 대응만 보여 주는 요약이며, 명령과 기대 출력의 기준은 `acceptance.md`다.

| AC | 대응 REQ | 요약 |
|----|----------|------|
| AC-001 | REQ-001 | `launch-dev.sh`의 모든 `lsof` 줄이 `-sTCP:LISTEN`을 포함하고 맨 `lsof -ti:PORT` 형태가 없다 |
| AC-002 | REQ-001 | 종료 신호와 `\|\| true` 동작이 그대로이고 `bash -n launch-dev.sh`가 통과한다 |
| AC-003 | REQ-001 | 스크립트의 실제 포트 정리 줄을 임시 listener+client에 실행하면 client는 살아 있고 listener만 종료된다 (필수) |
| AC-004 | REQ-002 | `frontend/vite.config.ts`에 `host: '127.0.0.1'`이 있고 `strictPort`·`port`가 없다 |
| AC-005 | REQ-003 | 프록시 대상이 `http://127.0.0.1:8000`이고 `localhost`가 남지 않는다 |
| AC-006 | REQ-004 | `launch-dev.sh`의 `curl`·`open` 3곳이 `127.0.0.1`을 쓰고 `localhost`가 남지 않는다 |
| AC-007 | REQ-005 | 커밋·미커밋·스테이징·미추적 변경을 모두 합친 파일 목록이 허용 집합 안에 있다 |

## 5. 제약, 가정, 알려진 참고 사항

- 개발 서버를 실제로 기동하지 않고 정적 검증과 격리된 임시 소켓 실험만으로 확인한다.
- `frontend/playwright.config.ts`는 정렬의 기준이므로 수정하지 않는다(REQ-005).
- 가정: 본 개발 환경은 macOS이며 `lsof`의 `-sTCP:LISTEN` 필터를 지원한다(소켓 실험으로 관측함).
- 알려진 영향: 열리는 주소가 바뀌어 브라우저 저장소 출처가 달라진다(조사 결과 7). 기능 영향은 낮다.
- 알려진 참고 사항 (plan-auditor iter-1 D5): 출처 보고서 파일 `.moai/reports/swing-scan-feedback-2026-12-01.md`는 이 워크트리에 없다(`ls` 실패, git 미추적 0건). 주 체크아웃에 미추적 상태로 있을 수 있으나 확인하지 않았다. 따라서 F11·F14는 미검증이며 기록 원본은 카드 t32 본문이다.
- 알려진 참고 사항 (D6): Tier S의 표준은 2개 파일(AC를 spec.md에 포함)이지만, 오케스트레이터 요청에 따라 4개 파일(`spec.md`, `plan.md`, `acceptance.md`, `progress.md`)로 구성했다. 중복에 따른 어긋남을 줄이려고 4절을 대응표로만 두고 명령과 기대 출력은 `acceptance.md`가 단독으로 소유한다.

## 6. 범위 밖

### Out of Scope — 백엔드와 다른 실행 스크립트

- 백엔드 코드 일체. 백엔드 바인딩은 main 커밋 f032cce에서 이미 `127.0.0.1`로 바뀌었고, `launch-dev.sh` 18행과 `dev.sh`도 `--host 127.0.0.1`을 이미 쓴다.
- `dev.sh` 수정. 포트 기준 종료 로직이 없고(`kill 0` 사용) 안내 문구만 `localhost`를 출력하는 외형상 문제이므로 건드리지 않는다.

### Out of Scope — 문서와 종료 로직 재설계

- 문서(`tech.md`, README 등)의 `localhost` 표기 정리.
- 종료 로직 자체의 재설계(PID 파일 방식, 프로세스 그룹 종료 등). 본 SPEC은 조회 조건만 좁힌다.
- 개발 서버 기동, e2e 실행, `strictPort` 도입, 포트 번호 변경.
