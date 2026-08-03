import json

from db import init_db, upsert_jobs

SAMPLE = [
    {"source": "게임잡", "source_id": "sample-1", "title": "게임 서버 프로그래머 (C#)", "company": "샘플 게임즈", "location": "서울 강남구", "experience": "경력 무관", "deadline": "상시채용", "url": "https://www.gamejob.co.kr/", "matched_keywords": json.dumps(["게임 개발 서버 프로그래머", "C#"], ensure_ascii=False)},
    {"source": "잡코리아", "source_id": "sample-2", "title": "Node.js 백엔드 개발자", "company": "샘플 테크", "location": "서울 마포구", "experience": "경력 무관", "deadline": "채용시", "url": "https://www.jobkorea.co.kr/", "matched_keywords": json.dumps(["백엔드 프로그래머", "node.js"], ensure_ascii=False)},
    {"source": "사람인", "source_id": "sample-3", "title": "AI 플랫폼 백엔드 엔지니어", "company": "샘플 AI", "location": "서울 서초구", "experience": "경력 무관", "deadline": "D-14", "url": "https://www.saramin.co.kr/", "matched_keywords": json.dumps(["인공지능 프로그래머", "백엔드 프로그래머"], ensure_ascii=False)},
]

if __name__ == "__main__":
    init_db()
    print(f"샘플 공고 {upsert_jobs(SAMPLE)}건을 저장했습니다.")

