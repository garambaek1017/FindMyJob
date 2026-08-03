import re
from datetime import date, timedelta


def deadline_date(value, reference_date=None):
    """공고 마감일 문자열을 날짜로 변환합니다. 상시/미표기는 None입니다."""
    text = (value or "").strip()
    today = reference_date or date.today()
    if not text or any(word in text for word in ("채용시", "상시")):
        return None
    if "오늘" in text:
        return today
    if "내일" in text:
        return today + timedelta(days=1)

    d_day = re.search(r"D\s*-\s*(\d+)", text, re.I)
    if d_day:
        return today + timedelta(days=int(d_day.group(1)))

    full_date = re.search(r"(?<!\d)(\d{4})[-./](\d{1,2})[-./](\d{1,2})(?!\d)", text)
    if full_date:
        try:
            return date(*map(int, full_date.groups()))
        except ValueError:
            return None

    short_date = re.search(r"(?<!\d)(\d{1,2})[./](\d{1,2})(?!\d)", text)
    if not short_date:
        return None
    try:
        candidate = date(today.year, int(short_date.group(1)), int(short_date.group(2)))
        # 연도가 생략된 연말의 다음 해 초 마감일만 다음 해로 해석합니다.
        if candidate < today and (today - candidate).days > 180:
            candidate = date(today.year + 1, candidate.month, candidate.day)
        return candidate
    except ValueError:
        return None


def deadline_sort_value(value, reference_date=None):
    parsed = deadline_date(value, reference_date)
    return parsed.isoformat() if parsed else None


def is_expired_deadline(value, reference_date=None):
    today = reference_date or date.today()
    parsed = deadline_date(value, today)
    return parsed is not None and parsed < today
