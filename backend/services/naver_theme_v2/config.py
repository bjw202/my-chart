"""V2 모바일 endpoint 상수. URL 변경 시 이 파일만 수정 (REQ-NT2-NF-005)."""

import pathlib

NAVER_MOBILE_BASE_URL = "https://m.stock.naver.com"
NAVER_MOBILE_FRONT_API_PREFIX = "/front-api"
LIST_ENDPOINT_PATH = "/stock/sectors/all"
DETAIL_ENDPOINT_PATH = "/domestic/sector/item/list"

# 라이브 PoC 검증 헤더 (research.md §1.3)
MOBILE_USER_AGENT = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)
DEFAULT_REFERER = "https://m.stock.naver.com/domestic/home/theme/daily"
ACCEPT_HEADER = "application/json"

# 매너 호출 정책 (REQ-NT2-NF-001)
REQUEST_SLEEP_SECONDS = 0.7
REQUEST_TIMEOUT_SECONDS = 10
RETRY_BACKOFF_SECONDS = 1.0  # 5xx retry 전 sleep

# 페이지네이션 (research.md §1.2 — 서버 검증 max=50)
LIST_PAGE_SIZE = 50
DETAIL_PAGE_SIZE = 50
LIST_MAX_PAGES = 10  # 264/50≈6 + safety margin

# 종목→테마 태그 수집 (SPEC-THEME-TAGS-001 REQ-TTG-003·008)
# 테마당 상세 쪽 수 상한 — cursor 사슬이 끝나지 않을 때 끊는다(REQ-TTG-003)
THEME_DETAIL_MAX_PAGES = 5
# 태그 저장 파일 위치 — 이 상수 한 곳에서만 정한다(REQ-TTG-008).
# __file__ 기준으로 정해 서버 기동 작업 디렉터리와 무관하게 같은 위치를 가리킨다.
STOCK_TAGS_PATH = pathlib.Path(__file__).resolve().parents[3] / "Output" / "naver_theme_stock_tags.json"

# 응답 시간 목표 (REQ-NT2-NF-004)
SNAPSHOT_TIMEOUT_BUDGET = 30
QUICK_TIMEOUT_BUDGET = 10

# metadata['data_source'] 값
DATA_SOURCE = "naver_mobile_v2"
