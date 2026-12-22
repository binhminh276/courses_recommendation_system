import math
import os
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from crawler_utils import (
    build_session_from_driver,
    load_existing_records,
    load_state,
    random_delay,
    save_records_to_csv,
    save_state,
    setup_driver,
)

CATEGORIES = {
    "CNPM": [
        "software engineering", "design patterns", "web development", "mobile app", "devops",
        "microservices", "agile", "object oriented programming", "react js", "node js",
        "spring boot java", "docker kubernetes", "flutter development", "unit testing",
        "rest api", "system design interview", "clean code",
    ],
    "TTNT": [
        "machine learning", "deep learning", "computer vision", "natural language processing",
        "reinforcement learning", "generative ai", "pytorch", "tensorflow keras",
        "prompt engineering", "large language models", "mlops", "ai agents",
    ],
    "HTTT": [
        "database management", "information systems", "cloud computing", "system administration",
        "enterprise architecture", "business intelligence", "sql", "postgresql",
        "aws certified solutions architect", "azure administrator", "linux administration",
        "network administration", "itil foundation",
    ],
    "ATTT": [
        "cybersecurity", "network security", "cryptography", "incident response",
        "malware analysis", "vulnerability assessment", "ethical hacking",
        "penetration testing", "comptia security+", "soc analyst", "kali linux",
    ],
    "KTDL": [
        "data engineering", "data analytics", "data science", "big data", "apache spark",
        "data visualization", "python for data science", "excel data analysis",
        "power bi", "tableau", "sql for data analysis", "r programming",
    ],
}

FIELD_TARGETS = {
    "CNPM": 1200,
    "TTNT": 1000,
    "HTTT": 1000,
    "ATTT": 1000,
    "KTDL": 1000,
}

MAX_CAP_PER_QUERY = 100

MAX_SEARCH_PAGES = 6
API_REQUEST_DELAY = 0.25

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "udemy"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_CSV = OUTPUT_DIR / "Udemy_Raw.csv"
STATE_FILE = OUTPUT_DIR / "crawl_state.json"

def _build_udemy_api_session(driver) -> requests.Session:
    return build_session_from_driver(
        driver,
        referer="https://www.udemy.com/",
        origin="https://www.udemy.com",
        accept="application/json, text/plain, */*",
        pool_connections=5,
        pool_maxsize=5,
    )

def get_udemy_slugs(driver, query, limit=100, max_pages=MAX_SEARCH_PAGES):
    slugs = []
    no_growth_streak = 0

    try:
        for page in range(1, max_pages + 1):
            url = f"https://www.udemy.com/courses/search/?q={query.replace(' ', '+')}&p={page}"
            driver.get(url)
            time.sleep(3.2)
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight * 0.5);")
            time.sleep(0.5)

            soup = BeautifulSoup(driver.page_source, "html.parser")
            before_count = len(slugs)
            for link in soup.find_all("a", href=True):
                href = link["href"]
                if href.startswith("/course/") and len(href.split("/")) >= 3:
                    slug = href.split("/")[2]
                    if slug and "search" not in slug and slug not in slugs:
                        slugs.append(slug)

            new_count = len(slugs) - before_count
            no_growth_streak = 0 if new_count > 0 else no_growth_streak + 1

            if len(slugs) >= limit or no_growth_streak >= 2:
                break
            time.sleep(1.0)

        return slugs[:limit]
    except Exception as e:
        print(f" -> Lỗi quét tìm kiếm slug: {e}")
        return None

def fetch_course_details_via_api(session: requests.Session, slug: str) -> dict | None:
    api_url = (
        f"https://www.udemy.com/api-2.0/courses/{slug}/"
        "?fields[course]=title,headline,description,what_you_will_learn_data,"
        "rating,num_reviews,num_subscribers,content_info_short,instructional_level"
    )

    try:
        res = session.get(api_url, timeout=10)
        if res.status_code != 200:
            return None

        data = res.json()

        raw_desc = data.get("description", "") or ""
        clean_desc = BeautifulSoup(raw_desc, "html.parser").get_text(separator=" ", strip=True)

        learn_data = data.get("what_you_will_learn_data", {})
        skills_list = learn_data.get("items", []) if isinstance(learn_data, dict) else []
        clean_skills = ", ".join([s.strip() for s in skills_list if s.strip()]) if skills_list else None

        content_info = data.get("content_info_short") or ""

        level_map = {
            "all": "All Levels",
            "beginner": "Beginner",
            "intermediate": "Intermediate",
            "expert": "Expert"
        }
        raw_level = (data.get("instructional_level") or "").lower()
        level = level_map.get(raw_level, raw_level.title() if raw_level else None)

        details = {
            "Title": data.get("title") or slug.replace("-", " ").title(),
            "Description": clean_desc if clean_desc else data.get("headline"),
            "Language": "English",
            "Average_Rating": round(float(data.get("rating", 0)), 2) if data.get("rating") else None,
            "Review_Count": int(data.get("num_reviews") or 0),
            "Level": level,
            "Output_Skills": clean_skills,
            "Total_Duration": content_info if "hour" in content_info.lower() or "mins" in content_info.lower() else None,
            "Enrollment_Count": int(data.get("num_subscribers") or 0),
            "Has_Certificate": True,
            "Is_Free_Audit": False
        }
        return details

    except Exception:
        return None

def run_scraper():
    print("Khởi tạo Trình duyệt Udemy Crawler...")
    driver = setup_driver(page_load_timeout=45)

    driver.get("https://www.udemy.com/")
    time.sleep(5)

    api_session = _build_udemy_api_session(driver)
    state = load_state(STATE_FILE, CATEGORIES)
    all_courses = load_existing_records(OUTPUT_CSV)

    print(f"Đã có sẵn {len(all_courses)} record từ trước.")
    print(f"Tiến độ hiện tại: {state['field_counts']}")

    try:
        for field, queries in CATEGORIES.items():
            target = FIELD_TARGETS.get(field, 1000)
            pass_num = 1

            while state["field_counts"].get(field, 0) < target:
                before_pass_count = state["field_counts"].get(field, 0)

                print(f"\n=======================================================")
                print(f"[{field}] Lượt chạy {pass_num} (Tiến độ: {before_pass_count}/{target} khóa)")
                print(f"=======================================================")

                for i, query in enumerate(queries):
                    current_count = state["field_counts"].get(field, 0)
                    quota_needed = target - current_count

                    if quota_needed <= 0:
                        break

                    if (field, query) in state["completed_queries"]:
                        print(f"  [BỊ QUA] '{query}' ({field}) đã hoàn thành từ trước.")
                        continue

                    queries_left = len(queries) - i
                    calculated_limit = math.ceil(quota_needed / queries_left)
                    current_limit = min(calculated_limit, MAX_CAP_PER_QUERY)

                    print(f"\n[{field}] (Lượt {pass_num} - {i+1}/{len(queries)}) Đang tìm: '{query}'")
                    print(f"  -> Cần bù: {quota_needed} | Hạn mức cấp: {current_limit} khóa (Trần: {MAX_CAP_PER_QUERY})")

                    slugs = get_udemy_slugs(driver, query, limit=current_limit, max_pages=MAX_SEARCH_PAGES)

                    if slugs is None:
                        print(" -> Trình duyệt bị lỗi, dừng chương trình.")
                        return

                    if not slugs:
                        state["completed_queries"].add((field, query))
                        save_state(state, STATE_FILE)
                        continue

                    query_scraped = 0
                    for slug in slugs:
                        if state["field_counts"].get(field, 0) >= target or query_scraped >= current_limit:
                            break

                        url = f"https://www.udemy.com/course/{slug}/"
                        if url in state["seen_urls"]:
                            continue

                        details = fetch_course_details_via_api(api_session, slug)

                        if details is None:
                            api_session = _build_udemy_api_session(driver)
                            details = fetch_course_details_via_api(api_session, slug)

                        if details:
                            record = {"Field": field, "Source": "Udemy", "URL": url}
                            record.update(details)
                            all_courses.append(record)

                            state["seen_urls"].add(url)
                            state["field_counts"][field] = state["field_counts"].get(field, 0) + 1
                            query_scraped += 1

                        time.sleep(API_REQUEST_DELAY)

                    save_records_to_csv(all_courses, OUTPUT_CSV)
                    state["completed_queries"].add((field, query))
                    save_state(state, STATE_FILE)

                gained_in_pass = state["field_counts"].get(field, 0) - before_pass_count
                if gained_in_pass == 0:
                    print(f"[{field}] Đã vét toàn bộ khóa học hợp lệ trên sàn.")
                    break

                pass_num += 1

    finally:
        try:
            driver.quit()
        except Exception:
            pass

    print(f"\n=== HOÀN TẤT ===")
    print(f"Tổng số record: {len(all_courses)}")
    print("=== TỔNG KẾT THEO CHUYÊN NGÀNH ===")
    for f, count in state["field_counts"].items():
        print(f" - {f}: {count}/{FIELD_TARGETS.get(f, '?')} khóa học")

    os._exit(0)

if __name__ == "__main__":
    run_scraper()
