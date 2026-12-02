"""종목→테마 태그 전수 수집·저장·단일 실행 시험 — SPEC-THEME-TAGS-001.

acceptance.md §A-5 밀폐 규칙:
- requests.Session.get 대역으로 네이버를 부르지 않는다.
- 태그 저장 파일 위치 상수(config.STOCK_TAGS_PATH)를 tmp_path로 바꿔 끼워
  운영 Output/을 만들거나 쓰지 않는다.
- 이 파일은 test_naver_theme_v2_service.py의 간격 무력화 고정구(autouse)를
  쓰거나 베끼지 않는다. 간격 판정 시험(AC-TTG-006)은 판정 전에
  config.REQUEST_SLEEP_SECONDS > 0을 단언하고 기준값을 그 시점 설정에서 읽는다.
"""
from __future__ import annotations

import json
import pathlib
import sqlite3
import sys
import threading
import time
import unittest.mock as mock

import pytest
import requests

for _mod in ("pykrx", "pykrx.stock"):
    if _mod not in sys.modules:
        import types
        sys.modules[_mod] = types.ModuleType(_mod)

from backend.services.naver_theme_v2 import config, stock_tags


# ---------------------------------------------------------------------------
# 대역 (fake) — 네이버 응답 스크립트
# ---------------------------------------------------------------------------


def _sector(code: str, name: str, rising: int, unchanged: int, falling: int) -> dict:
    return {
        "code": code,
        "name": name,
        "changeRate": 1.0,
        "risingCount": rising,
        "unchangedCount": unchanged,
        "fallingCount": falling,
        "topItems": [],
    }


def _item(code: str, name: str = "종목") -> dict:
    # marketValue를 항상 넣는다 — 서비스 경로 재사용 시험이 운영 일봉 DB를 열지 않게(§A-5)
    return {"itemCode": code, "name": name, "marketValue": 1000}


def _list_body(sectors: list, has_next: bool, cursor: str | None = None) -> dict:
    return {
        "isSuccess": True,
        "detailCode": "ok",
        "message": "OK",
        "result": {"sectors": sectors, "hasNext": has_next, "cursor": cursor},
    }


def _detail_body(
    codes: list,
    has_next: bool,
    cursor: str | None = None,
    is_success: bool = True,
) -> dict:
    if not is_success:
        return {"isSuccess": False, "detailCode": "err", "message": "ERR", "result": None}
    result: dict = {
        "sectorInfo": {"sectorName": "테마", "sectorDescription": None},
        "items": [_item(c) for c in codes],
        "hasNext": has_next,
    }
    # cursor 키를 아예 빼는 경우(hasNext=True인데 cursor 없음)를 표현한다
    if cursor is not None:
        result["cursor"] = cursor
    return {"isSuccess": True, "detailCode": "ok", "message": "OK", "result": result}


class FakeNaver:
    """목록·상세 응답을 스크립트대로 소비하는 requests.Session.get 대역.

    호출 기록(calls)은 스레드 안전하게 모은다 — AC-TTG-006이 두 스레드로 부른다.
    """

    def __init__(self) -> None:
        self.list_pages: list[dict] = []
        self.detail_pages: dict[str, list[dict]] = {}
        self.calls: list[dict] = []
        self._lock = threading.Lock()
        self._list_i = 0
        self._detail_i: dict[str, int] = {}

    def add_list_page(self, body: dict, status_code: int = 200, raise_exc=None) -> None:
        self.list_pages.append({"body": body, "status_code": status_code, "raise_exc": raise_exc})

    def add_detail_pages(self, theme_id: str, pages: list[dict]) -> None:
        self.detail_pages[str(theme_id)] = pages

    def detail_spec(
        self,
        codes: list,
        has_next: bool,
        cursor: str | None = None,
        is_success: bool = True,
        status_code: int = 200,
        raise_exc=None,
    ) -> dict:
        return {
            "body": _detail_body(codes, has_next, cursor, is_success),
            "status_code": status_code,
            "raise_exc": raise_exc,
        }

    def __call__(self, url, params=None, headers=None, timeout=None):
        with self._lock:
            self.calls.append({"url": url, "params": dict(params or {}), "time": time.monotonic()})
            if "sectors/all" in url:
                i = self._list_i
                self._list_i += 1
                specs = self.list_pages
                spec = specs[i] if i < len(specs) else specs[-1]
            else:
                code = str((params or {}).get("sectorCode"))
                i = self._detail_i.get(code, 0)
                self._detail_i[code] = i + 1
                specs = self.detail_pages.get(code) or []
                spec = specs[i] if i < len(specs) else specs[-1]
        if spec.get("raise_exc") is not None:
            raise spec["raise_exc"]
        resp = mock.MagicMock()
        resp.status_code = spec.get("status_code", 200)
        resp.headers = {"Content-Type": "application/json; charset=utf-8"}
        resp.json.return_value = spec.get("body", {})
        return resp

    def detail_calls(self, theme_id: str) -> list[dict]:
        return [c for c in self.calls if str(c["params"].get("sectorCode")) == str(theme_id)]

    def list_calls(self) -> list[dict]:
        return [c for c in self.calls if "sectors/all" in c["url"]]


@pytest.fixture
def tags_env(monkeypatch, tmp_path) -> pathlib.Path:
    """저장 위치를 tmp_path로 바꿔 끼우고 수집기 상태를 초기화한다."""
    monkeypatch.setattr(config, "STOCK_TAGS_PATH", tmp_path / "tags" / "naver_theme_stock_tags.json")
    monkeypatch.setattr(config, "REQUEST_SLEEP_SECONDS", 0)
    monkeypatch.setattr(config, "RETRY_BACKOFF_SECONDS", 0)
    stock_tags.reset_for_tests()
    yield tmp_path
    stock_tags.reset_for_tests()


def _collect_sync() -> dict:
    """백그라운드 스레드를 거치지 않고 수집→저장→상태까지 동기 실행."""
    stock_tags.run_collection()
    return stock_tags.get_status()


# ---------------------------------------------------------------------------
# AC-TTG-001 — 상세는 cursor를 끝까지 따라간다 (REQ-TTG-001) [대조]
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_collection_follows_detail_cursor_to_the_end(tags_env, monkeypatch):
    fake = FakeNaver()
    fake.add_list_page(_list_body([_sector("178", "전선", 8, 0, 0)], has_next=True, cursor="LC1"))
    fake.add_list_page(_list_body([_sector("200", "로봇", 2, 1, 1)], has_next=False))
    p1 = [f"1000{i:02d}" for i in range(50)]
    p2 = [f"2000{i:02d}" for i in range(50)]
    p3 = [f"3000{i:02d}" for i in range(20)]
    fake.add_detail_pages("178", [
        fake.detail_spec(p1, has_next=True, cursor="C1"),
        fake.detail_spec(p2, has_next=True, cursor="C2"),
        fake.detail_spec(p3, has_next=False),
    ])
    fake.add_detail_pages("200", [fake.detail_spec(["999001"], has_next=False)])

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        status = _collect_sync()

    assert status["state"] == "done"
    detail_calls = fake.detail_calls("178")
    # (1) 상세 요청 정확히 3회, 2·3번째 요청이 각각 C1·C2를 되돌려 보낸다
    assert len(detail_calls) == 3
    assert detail_calls[1]["params"]["cursor"] == "C1"
    assert detail_calls[2]["params"]["cursor"] == "C2"
    # (3) 어떤 요청도 page 값을 바꿔 다음 쪽을 받으려 하지 않는다
    assert all(c["params"].get("page") == 1 for c in detail_calls)

    # (2) 120개 코드 집합과 저장된 연결 코드 집합의 차집합이 양방향 ∅
    stored = stock_tags.read_tags()
    assert stored is not None
    got = {lnk["stock_code"] for lnk in stored["links"] if lnk["theme_id"] == 178}
    want = set(p1) | set(p2) | set(p3)
    assert got - want == set()
    assert want - got == set()
    assert len(stored["links"]) == 121  # 120 + 테마 200의 1개


# ---------------------------------------------------------------------------
# AC-TTG-002 — 목록 전 쪽과 연결 내용 (REQ-TTG-001·002) [대조]
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_collection_reads_all_list_pages_and_links_content(tags_env):
    fake = FakeNaver()
    fake.add_list_page(_list_body(
        [_sector("178", "가테마", 10, 2, 3), _sector("200", "나테마", 1, 1, 1)],
        has_next=True, cursor="LC1",
    ))
    fake.add_list_page(_list_body([_sector("301", "다테마", 5, 5, 5)], has_next=False))
    # 종목 하나("111111")가 1쪽 테마(가)와 2쪽 테마(다)에 함께 든다
    fake.add_detail_pages("178", [fake.detail_spec(["111111"], has_next=False)])
    # 테마 B(나): 1쪽 [005930], 2쪽 종목 0개(hasNext=True·새 cursor), 3쪽 [005930] — 같은 쌍이 두 쪽에 겹쳐 온다
    fake.add_detail_pages("200", [
        fake.detail_spec(["005930"], has_next=True, cursor="CB2"),
        fake.detail_spec([], has_next=True, cursor="CB3"),
        fake.detail_spec(["005930"], has_next=False),
    ])
    fake.add_detail_pages("301", [fake.detail_spec(["111111"], has_next=False)])

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        status = _collect_sync()

    assert status["state"] == "done"
    stored = stock_tags.read_tags()
    assert stored is not None
    links = stored["links"]

    # (1) 목록 요청 2회
    assert len(fake.list_calls()) == 2

    # (2) 각 연결이 6자리 종목 코드·테마 id·테마 이름·members(세 수의 합)를 가진다
    by_pair = {(lnk["theme_id"], lnk["stock_code"]): lnk for lnk in links}
    a = by_pair[(178, "111111")]
    assert a["stock_code"] == "111111" and isinstance(a["stock_code"], str)
    assert a["theme_name"] == "가테마"
    assert a["members"] == 10 + 2 + 3

    # (3) 겹쳐 온 쌍(005930, 나테마)은 한 번만 기록된다
    b_links = [lnk for lnk in links if lnk["theme_id"] == 200]
    assert len(b_links) == 1
    assert b_links[0]["stock_code"] == "005930"
    assert b_links[0]["members"] == 1 + 1 + 1

    # (4) A·C에 든 종목은 연결 2개를 가진다
    y_links = [lnk for lnk in links if lnk["stock_code"] == "111111"]
    assert {lnk["theme_id"] for lnk in y_links} == {178, 301}

    # (5) 0으로 시작하는 코드가 숫자로 바뀌지 않는다
    assert isinstance(b_links[0]["stock_code"], str)
    assert b_links[0]["stock_code"].startswith("00")

    # (6) 종목이 0개인 쪽은 멈춤 조건이 아니다 — 테마 B의 3쪽까지 요청되고 오류 항목 없다
    assert len(fake.detail_calls("200")) == 3
    assert [e for e in stored["errors"] if e.get("theme_id") == 200] == []
    assert stored["error_count" ] if "error_count" in stored else True


# ---------------------------------------------------------------------------
# AC-TTG-003 — 끝나지 않거나 끊긴 cursor (REQ-TTG-003) [대조]
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_repeated_cursor_stops_theme_and_records_error(tags_env):
    fake = FakeNaver()
    fake.add_list_page(_list_body(
        [_sector("178", "가테마", 1, 0, 0), _sector("200", "나테마", 1, 0, 0)], has_next=False
    ))
    fake.add_detail_pages("178", [fake.detail_spec(["111111"], has_next=True, cursor="LOOP")])
    fake.add_detail_pages("200", [fake.detail_spec(["222222"], has_next=False)])

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        status = _collect_sync()

    assert status["state"] == "done"
    stored = stock_tags.read_tags()
    # 같은 cursor가 두 번째로 온 시점에서 요청이 멈춘다 — 첫 쪽 1회 + 재요청 1회
    assert len(fake.detail_calls("178")) == 2
    # 이미 받은 연결은 남는다
    got = {lnk["stock_code"] for lnk in stored["links"] if lnk["theme_id"] == 178}
    assert got == {"111111"}
    # 그 테마 id가 적힌 오류 항목 1개
    errs = [e for e in stored["errors"] if e.get("theme_id") == 178]
    assert len(errs) == 1
    assert errs[0]["stage"] and errs[0]["reason"]
    # 수집은 다음 테마로 넘어간다
    assert len(fake.detail_calls("200")) == 1


@pytest.mark.unit
def test_page_ceiling_stops_endless_new_cursor_chain(tags_env, monkeypatch):
    # 상한 값은 설정 상수 한 곳에서 읽는다 — 시험에 숫자를 옮겨 적지 않는다
    monkeypatch.setattr(config, "THEME_DETAIL_MAX_PAGES", 4)
    fake = FakeNaver()
    fake.add_list_page(_list_body([_sector("178", "가테마", 1, 0, 0)], has_next=False))
    pages = []
    for i in range(10):
        pages.append(fake.detail_spec([f"10000{i}"], has_next=True, cursor=f"C{i}"))
    fake.add_detail_pages("178", pages)

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        status = _collect_sync()

    assert status["state"] == "done"
    assert len(fake.detail_calls("178")) == config.THEME_DETAIL_MAX_PAGES
    stored = stock_tags.read_tags()
    errs = [e for e in stored["errors"] if e.get("theme_id") == 178]
    assert len(errs) == 1
    # 앞 쪽에서 받은 연결은 남는다
    assert len([lnk for lnk in stored["links"] if lnk["theme_id"] == 178]) == config.THEME_DETAIL_MAX_PAGES


@pytest.mark.unit
def test_missing_cursor_on_next_page_stops_theme(tags_env):
    fake = FakeNaver()
    fake.add_list_page(_list_body([_sector("178", "가테마", 1, 0, 0)], has_next=False))
    fake.add_detail_pages("178", [
        fake.detail_spec(["111111"], has_next=True, cursor="C1"),
        # 2쪽: hasNext=True인데 cursor가 없다
        fake.detail_spec(["222222"], has_next=True, cursor=None),
    ])

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        status = _collect_sync()

    assert status["state"] == "done"
    # cursor 없는 쪽을 받은 시점에서 멈춘다 — cursor 없이 다시 요청하지 않는다
    assert len(fake.detail_calls("178")) == 2
    stored = stock_tags.read_tags()
    errs = [e for e in stored["errors"] if e.get("theme_id") == 178]
    assert len(errs) == 1
    got = {lnk["stock_code"] for lnk in stored["links"] if lnk["theme_id"] == 178}
    assert got == {"111111", "222222"}  # 이미 받은 연결은 남는다


# ---------------------------------------------------------------------------
# AC-TTG-004 — 일부 테마 실패 (REQ-TTG-004) [대조]
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_partial_theme_failures_keep_done_state(tags_env):
    fake = FakeNaver()
    fake.add_list_page(_list_body(
        [
            _sector("178", "다실패", 1, 0, 0),
            _sector("200", "나드리프트", 1, 0, 0),
            _sector("301", "가성공", 1, 0, 0),
        ],
        has_next=False,
    ))
    fake.add_detail_pages("178", [fake.detail_spec(["111111"], has_next=False)])
    fake.add_detail_pages("200", [fake.detail_spec(["222222"], has_next=False, is_success=False)])
    fake.add_detail_pages("301", [fake.detail_spec(["333333"], has_next=False)])

    def always_5xx(url, params=None, headers=None, timeout=None):
        # 178은 두 번 모두 5xx — crawler의 1회 재시도까지 실패해 예외로 돌아온다
        raise requests.HTTPError("5xx: 503")

    def fake_get(url, params=None, headers=None, timeout=None):
        code = str((params or {}).get("sectorCode"))
        if code == "178":
            return always_5xx(url, params, headers, timeout)
        return fake(url, params, headers, timeout)

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake_get
    ):
        status = _collect_sync()

    # 첫 실패에서 멈추지 않는다 — state == done
    assert status["state"] == "done"
    assert status["error_count"] == 2
    stored = stock_tags.read_tags()
    assert stored is not None
    # 성공한 테마의 연결은 모두 저장된다
    codes = {lnk["theme_id"]: lnk["stock_code"] for lnk in stored["links"]}
    assert codes[301] == "333333"
    # 실패한 두 테마마다 theme_id·stage·reason을 가진 오류 항목이 하나씩 있다
    errs = {e["theme_id"]: e for e in stored["errors"]}
    assert set(errs) == {178, 200}
    for tid in (178, 200):
        assert errs[tid]["stage"]
        assert errs[tid]["reason"]


# ---------------------------------------------------------------------------
# AC-TTG-005 — 실패한 수집은 이전 결과를 지우지 않는다 (REQ-TTG-005) [대조]
# ---------------------------------------------------------------------------


def _previous_file(path: pathlib.Path) -> bytes:
    prev = {
        "completed_at": "2026-12-01T09:00:00+09:00",
        "themes_read": 2,
        "link_count": 2,
        "errors": [],
        "links": [
            {"stock_code": "111111", "theme_id": 178, "theme_name": "예전테마", "members": 5},
            {"stock_code": "222222", "theme_id": 200, "theme_name": "예전테마2", "members": 6},
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(prev, ensure_ascii=False), encoding="utf-8")
    return path.read_bytes()


@pytest.mark.unit
def test_list_failure_preserves_previous_file(tags_env):
    path = tags_env / "tags" / "naver_theme_stock_tags.json"
    before = _previous_file(path)
    fake = FakeNaver()
    fake.add_list_page(_list_body([_sector("178", "가", 1, 0, 0)], has_next=True, cursor="LC1"))
    fake.add_list_page({}, raise_exc=requests.ConnectionError("boom"))

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        status = _collect_sync()

    assert status["state"] == "failed"
    assert status["failure_reason"]
    assert path.read_bytes() == before  # 바이트 단위로 이전과 같다


@pytest.mark.unit
def test_zero_links_preserves_previous_file(tags_env):
    path = tags_env / "tags" / "naver_theme_stock_tags.json"
    before = _previous_file(path)
    fake = FakeNaver()
    fake.add_list_page(_list_body([_sector("178", "가", 1, 0, 0)], has_next=False))
    fake.add_detail_pages("178", [fake.detail_spec(["111111"], has_next=False, is_success=False)])

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        status = _collect_sync()

    assert status["state"] == "failed"
    assert status["failure_reason"]
    assert path.read_bytes() == before


@pytest.mark.unit
def test_list_page_ceiling_is_a_failure(tags_env, monkeypatch):
    monkeypatch.setattr(config, "LIST_MAX_PAGES", 2)
    path = tags_env / "tags" / "naver_theme_stock_tags.json"
    before = _previous_file(path)
    fake = FakeNaver()
    fake.add_list_page(_list_body([_sector("178", "가", 1, 0, 0)], has_next=True, cursor="LC1"))
    fake.add_list_page(_list_body([_sector("200", "나", 1, 0, 0)], has_next=True, cursor="LC2"))
    # 상세 대역도 갖춘다 — 상한을 정상 종료로 보는 되돌린 코드는 수집이 완료(done)되므로,
    # 이 시험은 '상한 → 실패' 조건 자체만으로 판별된다(lessons #9)
    fake.add_detail_pages("178", [fake.detail_spec(["111111"], has_next=False)])
    fake.add_detail_pages("200", [fake.detail_spec(["222222"], has_next=False)])

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        status = _collect_sync()

    # 상한 도달을 정상 종료로 보지 않는다 — 수집 실패, 이전 결과 보존
    assert status["state"] == "failed"
    assert status["failure_reason"]
    assert path.read_bytes() == before


# ---------------------------------------------------------------------------
# AC-TTG-008 — 한 단위 파일 저장·재시작 뒤 유지·운영 DB 읽기 전용 (REQ-TTG-008·009) [대조]
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_saved_file_is_complete_and_survives_reload(tags_env):
    fake = FakeNaver()
    fake.add_list_page(_list_body([_sector("178", "가테마", 2, 1, 1)], has_next=False))
    fake.add_detail_pages("178", [fake.detail_spec(["111111", "005930"], has_next=False)])

    connect_calls: list[str] = []
    orig_connect = sqlite3.connect

    def spy_connect(*args, **kwargs):
        # 연결 모드를 기록한다 — 쓰기 모드 연결이 있으면 (라)에서 적발된다
        connect_calls.append(str(args[0]) if args else "")
        return orig_connect(*args, **kwargs)

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        with mock.patch("sqlite3.connect", side_effect=spy_connect):
            status = _collect_sync()

    assert status["state"] == "done"
    # (가) 읽은 결과가 완료 시각·읽은 테마 수·연결 수·오류 항목·연결을 모두 담는다
    stored = stock_tags.read_tags()
    assert stored is not None
    for key in ("completed_at", "themes_read", "link_count", "errors", "links"):
        assert key in stored
    assert stored["completed_at"]
    assert stored["themes_read"] == 1
    assert stored["link_count"] == len(stored["links"]) == 2
    # (라) 대역이 쓰기 모드 연결을 한 번도 기록하지 않는다(이 수집·저장은 DB를 열지 않는다)
    assert connect_calls == []

    # (다) 저장 모듈을 새로 불러온 뒤(재시작 흉내) 읽는다
    import importlib

    reloaded = importlib.reload(stock_tags)
    again = reloaded.read_tags()
    assert again == stored


@pytest.mark.unit
def test_half_written_file_never_replaces_previous(tags_env, monkeypatch):
    path = tags_env / "tags" / "naver_theme_stock_tags.json"
    before = _previous_file(path)
    fake = FakeNaver()
    fake.add_list_page(_list_body([_sector("178", "가테마", 2, 1, 1)], has_next=False))
    fake.add_detail_pages("178", [fake.detail_spec(["111111"], has_next=False)])

    real_dump = json.dump

    def half_dump(obj, fp, *args, **kwargs):
        # 쓰기 대역: 내용의 앞 절반만 쓴 뒤 예외를 던진다
        fp.write('{"completed_at": "2026-12-02T00:00:00+09:00", "links": [{"stock')
        fp.flush()
        raise RuntimeError("disk full mid-write")

    monkeypatch.setattr(stock_tags.json, "dump", half_dump)
    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        status = _collect_sync()

    # (나) 저장 파일이 쓰기 전과 바이트 단위로 같다 — 반쯤 쓴 내용이 보이지 않는다
    assert path.read_bytes() == before
    assert status["state"] == "failed"
    # 같은 폴더에 남은 임시 파일이 없다
    leftovers = [p.name for p in path.parent.iterdir() if p.name != path.name]
    assert leftovers == []


# ---------------------------------------------------------------------------
# AC-TTG-006 — 매너 간격·단일 실행·요청 처리 비차단 (REQ-TTG-006) [대조]
# ---------------------------------------------------------------------------


@pytest.fixture
def slow_sleep(monkeypatch):
    """간격 판정용 — 작은 양수로 바꾸고 판정 전에 > 0을 단언한다(§A AC-TTG-006)."""
    monkeypatch.setattr(config, "REQUEST_SLEEP_SECONDS", 0.05)
    assert config.REQUEST_SLEEP_SECONDS > 0
    monkeypatch.setattr(config, "RETRY_BACKOFF_SECONDS", 0)
    return config.REQUEST_SLEEP_SECONDS


@pytest.mark.unit
def test_concurrent_requests_keep_process_wide_interval(tags_env, slow_sleep):
    import backend.services.naver_theme_v2.crawler as crawler

    fake = FakeNaver()
    for tid in ("101", "102"):
        fake.add_detail_pages(tid, [fake.detail_spec(["111111"], has_next=False)])

    def worker(tid: str) -> None:
        for _ in range(5):
            crawler.fetch_theme_detail(theme_id=int(tid))

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        threads = [threading.Thread(target=worker, args=(t,)) for t in ("101", "102")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

    assert len(fake.calls) == 10
    times = sorted(c["time"] for c in fake.calls)
    gaps = [b - a for a, b in zip(times, times[1:])]
    shortest = min(gaps)
    assert shortest >= slow_sleep, f"최단 간격 {shortest:.4f}s < {slow_sleep}s"


@pytest.mark.unit
def test_second_start_does_not_start_second_collection(tags_env, slow_sleep):
    fake = FakeNaver()
    for tid in ("201", "202", "203"):
        fake.add_detail_pages(tid, [fake.detail_spec(["111111"], has_next=False)])
    fake.add_list_page(_list_body(
        [_sector("201", "가", 1, 0, 0), _sector("202", "나", 1, 0, 0), _sector("203", "다", 1, 0, 0)],
        has_next=False,
    ))

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        first = stock_tags.start_collection()
        second = stock_tags.start_collection()
        thread = stock_tags.current_thread()
        if thread is not None:
            thread.join(timeout=30)

    assert first["state"] == "running"
    assert second["state"] == "running"
    # 네이버 요청 총수는 수집 한 번 분량(목록 1 + 상세 3)
    assert len(fake.calls) == 4
    status = stock_tags.get_status()
    assert status["state"] == "done"


@pytest.mark.unit
def test_snapshot_quick_returns_while_collection_running(tags_env, slow_sleep):
    """(다) 수집이 도는 중에 quick 스냅샷을 불러도 수집 끝까지 기다리지 않는다."""
    import backend.services.naver_theme_v2.service as service

    fake = FakeNaver()
    sectors = [_sector(f"{300 + i}", f"테마{i}", 1, 0, 0) for i in range(40)]
    fake.add_list_page(_list_body(sectors, has_next=False))
    for i in range(40):
        fake.add_detail_pages(f"{300 + i}", [fake.detail_spec(["111111"], has_next=False)])

    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        started = stock_tags.start_collection()
        assert started["state"] == "running"
        # 수집(41요청 × 0.05s ≈ 2s)이 도는 중에 quick 모드 스냅샷을 부른다
        t0 = time.monotonic()
        service.collect_and_analyze_v2(skip_details=True)
        snapshot_elapsed = time.monotonic() - t0
        # 스냅샷이 돌아온 직후 수집 상태가 여전히 running이다 — 수집 끝까지 기다리지 않았다
        assert stock_tags.get_status()["state"] == "running"
        thread = stock_tags.current_thread()
        if thread is not None:
            thread.join(timeout=60)
        assert stock_tags.get_status()["state"] == "done"
        assert snapshot_elapsed < 41 * slow_sleep  # 스냅샷이 수집 분량을 기다리지 않았다

        # 스냅샷 쪽 요청들도 간격 조건을 지킨다
        times = sorted(c["time"] for c in fake.calls)
        gaps = [b - a for a, b in zip(times, times[1:])]
        assert min(gaps) >= slow_sleep


# ---------------------------------------------------------------------------
# 시작·상태·읽기 보조 동작
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_initial_state_is_idle_and_read_returns_none(tags_env):
    assert stock_tags.get_status()["state"] == "idle"
    assert stock_tags.read_tags() is None


@pytest.mark.unit
def test_status_carries_section_3_0_fields(tags_env):
    fake = FakeNaver()
    fake.add_list_page(_list_body([_sector("178", "가", 1, 0, 0)], has_next=False))
    fake.add_detail_pages("178", [fake.detail_spec(["111111"], has_next=False)])
    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        _collect_sync()
    status = stock_tags.get_status()
    for key in ("state", "started_at", "finished_at", "themes_read", "link_count", "error_count", "failure_reason"):
        assert key in status
    assert status["state"] == "done"
    assert status["themes_read"] == 1
    assert status["link_count"] == 1
    assert status["error_count"] == 0
    assert status["failure_reason"] is None
    assert status["finished_at"]


@pytest.mark.unit
def test_failed_state_carries_failure_reason(tags_env):
    fake = FakeNaver()
    fake.add_list_page({}, raise_exc=requests.ConnectionError("boom"))
    with mock.patch(
        "backend.services.naver_theme_v2.crawler.requests.Session.get", side_effect=fake
    ):
        _collect_sync()
    status = stock_tags.get_status()
    assert status["state"] == "failed"
    assert status["failure_reason"]
    assert status["finished_at"] is None
