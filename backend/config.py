from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "jobs.db"

KEYWORDS = [
    "게임 개발 서버 프로그래머",
    "백엔드 프로그래머",
    "인공지능 프로그래머",
    "C#",
    "node.js",
]

# 실제 사이트 검색창에 넣을 짧은 검색어입니다. KEYWORDS는 화면 표시와
# 최종 분류에 사용하고, SEARCH_QUERIES는 검색 누락을 줄이는 데 사용합니다.
SEARCH_QUERIES = ["게임 서버 프로그래머", "백엔드 개발자", "AI 개발자", "머신러닝", "C#", "Node.js"]

LOCATIONS = ["서울", "경기"]
DEFAULT_LOCATIONS = ["서울"]
USER_AGENT = "PersonalJobDashboard/1.0 (+local personal-use crawler)"
REQUEST_DELAY_SECONDS = 0.8
REQUEST_TIMEOUT_SECONDS = 25
JOBKOREA_MAX_PAGES = 20
SARAMIN_MAX_PAGES = 20
GAMEJOB_MAX_PAGES = 50
REMEMBER_MAX_PAGES = 20
