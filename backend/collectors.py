import json
import re
import time
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import (
    GAMEJOB_MAX_PAGES,
    JOBKOREA_MAX_PAGES,
    DEFAULT_LOCATIONS,
    LOCATIONS,
    REQUEST_DELAY_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    REMEMBER_MAX_PAGES,
    SARAMIN_MAX_PAGES,
    SEARCH_QUERIES,
    USER_AGENT,
)
from deadlines import is_expired_deadline

ALIASES = {
    "게임 개발 서버 프로그래머": [
        "게임 서버", "서버 프로그래머", "게임 백엔드", "server programmer",
        "server developer", "서버 개발자",
    ],
    "백엔드 프로그래머": [
        "백엔드", "backend", "back-end", "서버 개발", "서버개발",
        "웹 서버", "웹서버",
    ],
    "인공지능 프로그래머": [
        "인공지능", "ai developer", "ai engineer", "ai/ML", "머신러닝",
        "machine learning", "딥러닝", "deep learning", "llm",
    ],
    "C#": ["c#", ".net", "닷넷"],
    "node.js": ["node.js", "nodejs", "node js", "nest.js", "nestjs", "nest js"],
}

SARAMIN_LOCATION_CODES = {"서울": "101000", "경기": "102000"}


def _clean(value):
    return re.sub(r"\s+", " ", value or "").strip()


def _session():
    session = requests.Session()
    retry = Retry(
        total=2,
        connect=2,
        read=2,
        backoff_factor=0.8,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "POST"),
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update({
        "User-Agent": USER_AGENT,
        "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.5",
        "Accept": "text/html,application/xhtml+xml",
    })
    return session


def _get_soup(session, url, params=None, headers=None):
    response = session.get(url, params=params, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    if not response.encoding or response.encoding.lower() == "iso-8859-1":
        response.encoding = response.apparent_encoding
    time.sleep(REQUEST_DELAY_SECONDS)
    return BeautifulSoup(response.text, "html.parser"), response.url


def _source_id(url, key=None):
    parsed = urlparse(url)
    if key:
        value = parse_qs(parsed.query).get(key)
        if value:
            return value[0]
    match = re.search(r"/(\d+)(?:\?|$)", parsed.path)
    return match.group(1) if match else urlunparse(parsed._replace(query="", fragment=""))


def _canonical_url(url):
    parsed = urlparse(url)
    if "jobkorea.co.kr" in parsed.netloc:
        match = re.search(r"/Recruit/GI_Read/(\d+)", parsed.path, re.I)
        return f"https://www.jobkorea.co.kr/Recruit/GI_Read/{match.group(1)}" if match else url
    if "saramin.co.kr" in parsed.netloc:
        rec_idx = parse_qs(parsed.query).get("rec_idx", [None])[0]
        return f"https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx={rec_idx}" if rec_idx else url
    if "gamejob.co.kr" in parsed.netloc:
        gi_no = parse_qs(parsed.query).get("GI_No", [None])[0]
        return f"https://www.gamejob.co.kr/Recruit/GI_Read/View?GI_No={gi_no}" if gi_no else url
    if "rememberapp.co.kr" in parsed.netloc:
        match = re.search(r"/job/postings?/(\d+)", parsed.path, re.I)
        return f"https://career.rememberapp.co.kr/job/posting/{match.group(1)}" if match else url
    return url


def _normalize_location(value):
    return _clean(value).replace("서울특별시", "서울").replace("경기도", "경기").replace(">", " ")


def _normalize_locations(locations):
    values = DEFAULT_LOCATIONS if locations is None else locations
    return list(dict.fromkeys(value for value in values if value in LOCATIONS))


def _location(text):
    text = _normalize_location(text)
    patterns = [
        r"서울\s+(?:전체|[가-힣]+구(?:\s*,\s*[가-힣]+구)*)",
        r"경기\s+(?:전체|[가-힣]+(?:시|군)(?:\s+[가-힣]+구)?)",
        r"서울전체",
        r"경기전체",
        r"서울",
        r"경기",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return _clean(match.group(0))
    return ""


def _location_allowed(location, locations):
    normalized = _normalize_location(location)
    return any(region in normalized for region in _normalize_locations(locations))


def _experience(text):
    patterns = [
        r"경력\s*무관", r"신입\s*[·/]\s*경력", r"신입",
        r"경력\s*\d+\s*[~－-]\s*\d+년", r"경력\s*\d+년\s*[↑이상]*", r"경력",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return _clean(match.group(0))
    return "미표기"


def _deadline(text):
    text = _clean(text)
    patterns = [
        r"오늘마감", r"내일마감", r"채용시", r"상시채용", r"상시",
        r"D\s*-\s*\d+", r"~?\s*\d{4}[-./]\d{1,2}[-./]\d{1,2}",
        r"~\s*\d{2}/\d{2}(?:\([^)]+\))?", r"\d{2}/\d{2}(?:\([^)]+\))?\s*마감",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return _clean(match.group(0))
    return None


def _normalize_keywords(keywords):
    values = keywords or SEARCH_QUERIES
    return list(dict.fromkeys(_clean(value) for value in values if _clean(value)))[:10]


def _matched_keywords(text, keywords):
    haystack = _clean(text).lower()
    matched = []
    for keyword in _normalize_keywords(keywords):
        terms = ALIASES.get(keyword, [keyword])
        if any(_clean(term).lower() in haystack for term in terms):
            matched.append(keyword)
            continue
        tokens = [token for token in re.split(r"\s+", keyword.lower()) if len(token) > 1]
        if len(tokens) > 1 and all(token in haystack for token in tokens):
            matched.append(keyword)
    return matched


def _job(source, source_id, title, company, location, experience, deadline, url, search_text, keywords, locations=None):
    title = _clean(title)
    company = _clean(company)
    location = _normalize_location(location)
    matched = _matched_keywords(f"{title} {search_text}", keywords)
    if not title or not _location_allowed(location, locations) or not matched or is_expired_deadline(deadline):
        return None
    return {
        "source": source,
        "source_id": str(source_id or _source_id(url)),
        "title": title,
        "company": company,
        "location": location,
        "experience": _clean(experience) or "미표기",
        "deadline": deadline,
        "url": _canonical_url(url),
        "matched_keywords": json.dumps(matched, ensure_ascii=False),
    }


def _collect_jobkorea(keywords=None, locations=None, max_pages=JOBKOREA_MAX_PAGES):
    session = _session()
    jobs, errors, requests_count = [], [], 0
    seen_ids = set()
    base_url = "https://www.jobkorea.co.kr/Search/"
    keywords = _normalize_keywords(keywords)
    for query in keywords:
        query_seen_ids = set()
        for page in range(1, max_pages + 1):
            try:
                soup, _ = _get_soup(session, base_url, {"stext": query, "Page_No": page})
                requests_count += 1
            except requests.RequestException as exc:
                errors.append(f"{query} {page}페이지: {exc}")
                break
            cards = soup.select('[data-sentry-component="CardJob"]')
            page_ids = []
            for card in cards:
                links = [
                    a for a in card.select('a[href*="/Recruit/GI_Read/"]')
                    if _clean(a.get_text(" ", strip=True))
                ]
                if not links:
                    continue
                href = urljoin(base_url, links[0].get("href", ""))
                job_id = _source_id(href)
                page_ids.append(job_id)
                if job_id in seen_ids:
                    continue
                seen_ids.add(job_id)
                title = links[0].get_text(" ", strip=True)
                company = links[1].get_text(" ", strip=True) if len(links) > 1 else ""
                text = card.get_text(" ", strip=True)
                job = _job(
                    "잡코리아", job_id, title, company, _location(text),
                    _experience(text), _deadline(text), href, text.replace(company, ""), keywords, locations,
                )
                if job:
                    jobs.append(job)
            if not cards or (page_ids and all(job_id in query_seen_ids for job_id in page_ids)):
                break
            query_seen_ids.update(page_ids)
    return jobs, {"source": "잡코리아", "found": len(jobs), "requests": requests_count, "errors": errors[:5]}


def _collect_saramin(keywords=None, locations=None, max_pages=SARAMIN_MAX_PAGES):
    session = _session()
    jobs, errors, requests_count = [], [], 0
    seen_ids = set()
    base_url = "https://www.saramin.co.kr/zf_user/search/recruit"
    keywords = _normalize_keywords(keywords)
    locations = _normalize_locations(locations)
    location_codes = ",".join(SARAMIN_LOCATION_CODES[location] for location in locations)
    for query in keywords:
        query_seen_ids = set()
        for page in range(1, max_pages + 1):
            params = {
                "searchword": query,
                "loc_mcd": location_codes,
                "recruitPage": page,
                "recruitPageCount": 40,
            }
            try:
                soup, _ = _get_soup(session, base_url, params)
                requests_count += 1
            except requests.RequestException as exc:
                errors.append(f"{query} {page}페이지: {exc}")
                break
            items = soup.select(".item_recruit")
            page_ids = []
            for item in items:
                title_el = item.select_one('.job_tit a[href*="/zf_user/jobs/relay/view"]')
                if not title_el:
                    continue
                href = urljoin(base_url, title_el.get("href", ""))
                job_id = _source_id(href, "rec_idx")
                page_ids.append(job_id)
                if job_id in seen_ids:
                    continue
                seen_ids.add(job_id)
                company_el = item.select_one(".corp_name a")
                condition = item.select_one(".job_condition")
                text = item.get_text(" ", strip=True)
                condition_text = condition.get_text(" ", strip=True) if condition else text
                area_links = [a.get_text(" ", strip=True) for a in item.select('.job_condition a[href*="area-recruit"]')]
                area = _clean(" ".join(dict.fromkeys(area_links[:2]))) or _location(condition_text)
                deadline_el = item.select_one(".job_date .date")
                job = _job(
                    "사람인", job_id, title_el.get_text(" ", strip=True),
                    company_el.get_text(" ", strip=True) if company_el else "", area,
                    _experience(condition_text),
                    _clean(deadline_el.get_text(" ", strip=True)) if deadline_el else _deadline(text),
                    href, condition_text, keywords, locations,
                )
                if job:
                    jobs.append(job)
            if not items or (page_ids and all(job_id in query_seen_ids for job_id in page_ids)):
                break
            query_seen_ids.update(page_ids)
    return jobs, {"source": "사람인", "found": len(jobs), "requests": requests_count, "errors": errors[:5]}


def _collect_gamejob(keywords=None, locations=None, max_pages=GAMEJOB_MAX_PAGES):
    session = _session()
    jobs, errors, requests_count = [], [], 0
    seen_ids = set()
    keywords = _normalize_keywords(keywords)
    first_url = "https://www.gamejob.co.kr/Recruit/joblist?menucode=searchall"
    for page in range(1, max_pages + 1):
        url = first_url if page == 1 else f"https://www.gamejob.co.kr/recruit/_GI_Job_List?{urlencode({'Page': page})}"
        try:
            headers = None if page == 1 else {
                "Referer": first_url,
                "X-Requested-With": "XMLHttpRequest",
            }
            soup, _ = _get_soup(session, url, headers=headers)
            requests_count += 1
        except requests.RequestException as exc:
            errors.append(f"{page}페이지: {exc}")
            break
        rows = [row for row in soup.select("table tbody tr") if row.select_one('a[href*="GI_Read"]')]
        page_new_ids = 0
        for row in rows:
            title_el = row.select_one('a[href*="GI_Read"]')
            href = urljoin(first_url, title_el.get("href", ""))
            job_id = _source_id(href, "GI_No")
            if job_id in seen_ids:
                continue
            seen_ids.add(job_id)
            page_new_ids += 1
            cells = row.select("td")
            if len(cells) < 2:
                continue
            company_el = cells[0].select_one("a")
            condition_el = cells[1].select_one("p")
            condition_text = condition_el.get_text(" ", strip=True) if condition_el else cells[1].get_text(" ", strip=True)
            deadline_text = cells[2].get_text(" ", strip=True) if len(cells) > 2 else ""
            job = _job(
                "게임잡", job_id, title_el.get_text(" ", strip=True),
                company_el.get_text(" ", strip=True) if company_el else "",
                _location(condition_text), _experience(condition_text), _deadline(deadline_text),
                href, condition_text, keywords, locations,
            )
            if job:
                jobs.append(job)
        if not rows or page_new_ids == 0:
            break
    return jobs, {"source": "게임잡", "found": len(jobs), "requests": requests_count, "errors": errors[:5]}


def _remember_experience(item):
    minimum = item.get("min_experience")
    maximum = item.get("max_experience")
    if minimum is None and maximum is None:
        return "경력 무관"
    if minimum in (None, 0) and maximum == 0:
        return "신입"
    if minimum is not None and maximum is not None:
        return f"경력 {minimum}~{maximum}년"
    if minimum is not None:
        return f"경력 {minimum}년 이상"
    return f"경력 {maximum}년 이하"


def _remember_deadline(item):
    ends_at = item.get("ends_at")
    if not ends_at:
        return "채용시"
    match = re.match(r"(\d{4}-\d{2}-\d{2})", ends_at)
    return match.group(1) if match else ends_at


def _collect_remember(keywords=None, locations=None, max_pages=REMEMBER_MAX_PAGES):
    session = _session()
    session.headers.update({
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Origin": "https://career.rememberapp.co.kr",
        "Referer": "https://career.rememberapp.co.kr/",
    })
    jobs, errors, requests_count = [], [], 0
    seen_ids = set()
    keywords = _normalize_keywords(keywords)
    api_url = "https://career-api.rememberapp.co.kr/job_postings/ads/search"

    for query in keywords:
        for page in range(1, max_pages + 1):
            payload = {
                "search": {"keywords": [query]},
                "page": page,
                "per": 30,
                "seed": 1,
            }
            try:
                response = session.post(api_url, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)
                response.raise_for_status()
                result = response.json()
                requests_count += 1
                time.sleep(REQUEST_DELAY_SECONDS)
            except (requests.RequestException, ValueError) as exc:
                errors.append(f"{query} {page}페이지: {exc}")
                break

            items = result.get("data") or []
            for item in items:
                job_id = str(item.get("id") or "")
                if not job_id or job_id in seen_ids:
                    continue
                seen_ids.add(job_id)
                organization = item.get("organization") or {}
                address = item.get("normalized_address") or {}
                location = " ".join(filter(None, [address.get("level1"), address.get("level2")]))
                categories = " ".join(
                    " ".join(filter(None, [category.get("level1"), category.get("level2")]))
                    for category in item.get("job_categories") or []
                )
                search_text = " ".join(filter(None, [
                    item.get("title"), item.get("job_description"), item.get("qualifications"),
                    item.get("preferred_qualifications"), item.get("job_role"), categories,
                ]))
                detail_url = f"https://career.rememberapp.co.kr/job/posting/{job_id}"
                job = _job(
                    "리멤버", job_id, item.get("title"), organization.get("name"), location,
                    _remember_experience(item), _remember_deadline(item), detail_url,
                    search_text, keywords, locations,
                )
                if job:
                    jobs.append(job)

            meta = result.get("meta") or {}
            total_pages = meta.get("total_pages") or meta.get("total_page") or 1
            if not items or page >= total_pages:
                break

    return jobs, {"source": "리멤버", "found": len(jobs), "requests": requests_count, "errors": errors[:5]}


def collect_all(keywords=None, locations=None):
    keywords = _normalize_keywords(keywords)
    locations = _normalize_locations(locations)
    jobs, report = [], []
    for collector in (_collect_gamejob, _collect_jobkorea, _collect_saramin, _collect_remember):
        source_jobs, source_report = collector(keywords, locations)
        jobs.extend(source_jobs)
        report.append(source_report)

    # 같은 공고가 여러 검색어에서 발견되어도 한 번만 저장합니다.
    unique = {}
    for job in jobs:
        key = (job["source"], job["source_id"])
        if key in unique:
            old = json.loads(unique[key]["matched_keywords"])
            new = json.loads(job["matched_keywords"])
            unique[key]["matched_keywords"] = json.dumps(list(dict.fromkeys(old + new)), ensure_ascii=False)
        else:
            unique[key] = job
    return list(unique.values()), report
