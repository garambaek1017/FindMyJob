from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from collectors import collect_all
from config import DEFAULT_LOCATIONS, LOCATIONS, SEARCH_QUERIES
from db import (
    init_db,
    list_jobs,
    prune_source_jobs,
    stats,
    update_application_status,
    update_favorite,
    upsert_jobs,
)

app = FastAPI(title="내 채용공고 모아보기")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class CollectRequest(BaseModel):
    keywords: list[str]
    locations: list[str] = Field(default_factory=lambda: DEFAULT_LOCATIONS.copy())


class FavoriteRequest(BaseModel):
    favorite: bool


class ApplicationRequest(BaseModel):
    status: str


@app.on_event("startup")
def startup():
    init_db()


@app.get("/api/config")
def config():
    return {
        "keywords": SEARCH_QUERIES,
        "locations": LOCATIONS,
        "default_locations": DEFAULT_LOCATIONS,
        "experience": "경력 무관",
    }


@app.get("/api/jobs")
def jobs(
    q: str = "",
    source: str = "",
    location: str = "",
    ai_beginner: bool = False,
    sort: str = "recent",
    favorites_only: bool = False,
    limit: int = Query(200, ge=1, le=500),
):
    if sort not in {"recent", "deadline"}:
        raise HTTPException(status_code=400, detail="지원하지 않는 정렬 방식입니다.")
    if location and location not in LOCATIONS:
        raise HTTPException(status_code=400, detail="지원하지 않는 지역입니다.")
    return {
        "items": list_jobs(q, source, limit, ai_beginner, sort, favorites_only, location),
        "stats": stats(),
    }


@app.patch("/api/jobs/{job_id}/favorite")
def favorite_job(job_id: int, payload: FavoriteRequest):
    job = update_favorite(job_id, payload.favorite)
    if not job:
        raise HTTPException(status_code=404, detail="공고를 찾을 수 없습니다.")
    return job


@app.patch("/api/jobs/{job_id}/application")
def application_job(job_id: int, payload: ApplicationRequest):
    if payload.status not in {"not_applied", "applied"}:
        raise HTTPException(status_code=400, detail="지원 상태가 올바르지 않습니다.")
    job = update_application_status(job_id, payload.status)
    if not job:
        raise HTTPException(status_code=404, detail="공고를 찾을 수 없습니다.")
    return job


@app.post("/api/collect")
def collect(payload: CollectRequest):
    keywords = list(dict.fromkeys(keyword.strip() for keyword in payload.keywords if keyword.strip()))
    locations = list(dict.fromkeys(location.strip() for location in payload.locations if location.strip()))
    if not keywords:
        raise HTTPException(status_code=400, detail="키워드를 하나 이상 입력해 주세요.")
    if len(keywords) > 10:
        raise HTTPException(status_code=400, detail="키워드는 최대 10개까지 입력할 수 있습니다.")
    if any(len(keyword) > 80 for keyword in keywords):
        raise HTTPException(status_code=400, detail="키워드는 각각 80자 이하여야 합니다.")
    if not locations:
        raise HTTPException(status_code=400, detail="지역을 하나 이상 선택해 주세요.")
    if any(location not in LOCATIONS for location in locations):
        raise HTTPException(status_code=400, detail="지원하지 않는 지역이 포함되어 있습니다.")

    jobs, report = collect_all(keywords, locations)
    changed = upsert_jobs(jobs)
    removed = 0
    for item in report:
        if item["requests"] > 0 and not item["errors"]:
            active_ids = [job["source_id"] for job in jobs if job["source"] == item["source"]]
            removed += prune_source_jobs(item["source"], active_ids)
    return {
        "keywords": keywords,
        "locations": locations,
        "collected": len(jobs),
        "saved": changed,
        "removed": removed,
        "report": report,
    }


@app.get("/api/health")
def health():
    return {"ok": True}
