# plan-audit iter-3 N3-1: D3b=(i)(스크린 필터를 stock_meta 새 열로 옮김)이
# backend/tests/test_minervini_template.py 의 회귀 테스트 픽스처와 맞물리는지 본다.
# 코드는 바꾸지 않는다. 프로세스 안에서만 _build_where 를 감싸 "필터 열 = chg_1w_t5" 를 흉내 낸다.
# 픽스처 DB 는 임시 디렉터리에 만들어진다(운영 DB 무접촉).
import sqlite3, sys, tempfile
from pathlib import Path

sys.path.insert(0, "/Users/byunjungwon/orca/workspaces/my_chart/t37")
from backend.schemas.screen import ScreenRequest  # noqa: E402
import backend.services.screen_service as ss  # noqa: E402
from backend.tests.test_minervini_template import _create_full_meta_db  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    db = _create_full_meta_db(Path(tmp))
    cols = [r[1] for r in sqlite3.connect(db).execute("PRAGMA table_info(stock_meta)")]
    print("fixture stock_meta has chg_1w:", "chg_1w" in cols, "| has chg_1w_t5:", "chg_1w_t5" in cols)

    req = ScreenRequest(chg_1w_min=1.0)  # test_existing_chg_filters_unchanged 와 같은 요청
    base = ss.screen_stocks(req, db)
    print("baseline (current code):", sum(len(g.stocks) for g in base.sectors), "items")

    orig = ss._build_where
    def simulated(r):
        where, params = orig(r)
        return where.replace("chg_1w >= ?", "chg_1w_t5 >= ?"), params
    ss._build_where = simulated
    try:
        ss.screen_stocks(req, db)
        print("D3b=(i) simulated: no error")
    except sqlite3.OperationalError as exc:
        print("D3b=(i) simulated: OperationalError", exc)
    finally:
        ss._build_where = orig
