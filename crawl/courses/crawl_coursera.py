import concurrent.futures
import math
import os
import time
from pathlib import Path

from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import json
import re
import requests

from crawler_utils import (
    build_session_from_driver,
    load_existing_records,
    load_state,
    save_records_to_csv,
    save_state,
    setup_driver,
    extract_number_near_text,
)


CATEGORIES = {
    "CNPM": [
        "software engineering", "design patterns", "web development", "mobile app", "devops", "microservices", "agile",
        "object oriented programming", "c#", "java", "react", "angular", "node.js", "spring boot",
        "microservices architecture", "docker", "kubernetes", "ci cd pipelines", "software testing",
        "selenium webdriver", "system design", "flutter", "swift ios development", "unit testing",
        "rest api design", "graphql", "golang", "clean architecture",
    ],
    "TTNT": [
        "machine learning", "deep learning", "computer vision", "natural language processing", "reinforcement learning",
        "generative ai", "machine learning python", "deep learning tensorflow", "pytorch", "computer vision opencv",
        "natural language processing nlp", "large language models llm", "prompt engineering", "mlops",
        "transformers huggingface", "ai agents", "time series forecasting", "recommender systems",
    ],
    "HTTT": [
        "database management", "information systems", "cloud computing", "system administration", "enterprise architecture",
        "business intelligence", "sql server", "postgresql", "mongodb", "aws solutions architect", "azure fundamentals",
        "google cloud gcp", "sap erp", "linux administration", "active directory", "itil",
        "data warehousing", "network administration", "windows server", "virtualization vmware",
        "erp systems", "it service management",
    ],
    "ATTT": [
        "cybersecurity", "network security", "cryptography", "incident response", "malware analysis",
        "vulnerability assessment", "ethical hacking", "penetration testing", "comptia security+", "wireshark",
        "owasp", "soc analyst", "kali linux", "siem", "digital forensics", "iso 27001",
        "zero trust security", "cloud security", "grc governance risk compliance",
    ],
    "KTDL": [
        "data engineering", "data analytics", "data science", "big data", "apache spark", "data visualization",
        "sql for data analysis", "python for data science", "data visualization tableau", "power bi dashboard",
        "snowflake", "etl pipelines", "dbt", "pandas numpy", "apache airflow", "data lake",
        "data governance", "excel data analysis", "r programming", "data warehouse design",
    ],
}

TARGET_PER_FIELD = 1800
MAX_CAP_PER_QUERY = 80
NUM_WORKERS = 16

SKILLS_HEADING_VARIANTS = ["Skills you", "Kỹ năng bạn sẽ đạt được", "Kỹ năng bạn sẽ học"]
TOOLS_HEADING_VARIANTS = ["Tools you", "Các công cụ bạn sẽ học", "Công cụ bạn sẽ học"]

LEVEL_MAP_VI_TO_EN = {
    "sơ cấp": "Beginner",
    "trung cấp": "Intermediate",
    "nâng cao": "Advanced",
    "hỗn hợp": "Mixed",
}

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "coursera"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_CSV = OUTPUT_DIR / "Coursera_Raw.csv"
STATE_FILE = OUTPUT_DIR / "crawl_state.json"





def _build_coursera_session(driver):
    return build_session_from_driver(
        driver,
        referer="https://www.coursera.org/",
        origin="https://www.coursera.org",
        pool_connections=25,
        pool_maxsize=25,
    )


def get_coursera_slugs_by_pages(driver, query: str, limit: int = 80, seen_urls: set = None) -> list:
    collected_courses = []
    MAX_PAGES_TO_SCAN = 18
    empty_streak = 0

    try:
        for page in range(1, MAX_PAGES_TO_SCAN + 1):
            url = f"https://www.coursera.org/search?query={query.replace(' ', '+')}&page={page}"
            driver.get(url)

            try:
                WebDriverWait(driver, 2.2).until(
                    EC.presence_of_element_located((
                        By.CSS_SELECTOR,
                        "a[href*='/learn/'], a[href*='/specializations/'], a[href*='/professional-certificates/']"
                    ))
                )
            except Exception:
                pass

            soup = BeautifulSoup(driver.page_source, "html.parser")
            all_page_links = []

            for link in soup.find_all("a", href=True):
                href = link["href"]
                matched_prefix = None
                for prefix in ["/learn/", "/specializations/", "/professional-certificates/"]:
                    if prefix in href:
                        matched_prefix = prefix
                        break

                if matched_prefix:
                    slug = href.split(matched_prefix)[1].split("?")[0].split("/")[0]
                    course_url = f"https://www.coursera.org{matched_prefix}{slug}"
                    item = (matched_prefix, slug, course_url)
                    if slug and item not in all_page_links:
                        all_page_links.append(item)

            if not all_page_links:
                empty_streak += 1
                if empty_streak >= 2:
                    break
                continue
            else:
                empty_streak = 0

            for prefix, slug, course_url in all_page_links:
                item_data = (prefix, slug)
                if item_data not in collected_courses:
                    if seen_urls is None or course_url not in seen_urls:
                        collected_courses.append(item_data)

                if len(collected_courses) >= limit:
                    break

            if len(collected_courses) >= limit:
                break

            time.sleep(0.15)

        return collected_courses[:limit]

    except Exception as e:
        return collected_courses[:limit]



def extract_text_after_heading(soup: BeautifulSoup, heading_variants, tags=("span", "li", "a")) -> str | None:
    if isinstance(heading_variants, str):
        heading_variants = [heading_variants]

    candidates = soup.find_all(
        lambda tag: tag.name in ["h1", "h2", "h3", "h4", "div", "span"]
        and any(variant in tag.get_text() for variant in heading_variants)
    )
    if not candidates:
        return None

    heading = min(candidates, key=lambda t: len(t.get_text()))
    matched_text = next(v for v in heading_variants if v in heading.get_text())
    stop_words = ["hiển thị", "show all", "show more", "view all", "thêm", "less", "xem trước", "thể loại", "miễn phí"]

    for levels_up in range(1, 6):
        container = heading
        for _ in range(levels_up):
            container = container.find_parent()
            if container is None:
                break
        if container is None:
            continue

        chip_texts = []
        for el in container.find_all(tags):
            txt = el.get_text(strip=True)
            if txt and txt != matched_text and 2 < len(txt) < 40:
                if not any(sw in txt.lower() for sw in stop_words):
                    chip_texts.append(txt)

        unique_chips = sorted(list(set(chip_texts)))
        if unique_chips and len(unique_chips) <= 40:
            return ", ".join(unique_chips)

    return None


def fetch_single_course(session: requests.Session, prefix: str, slug: str, field: str) -> dict | None:
    course_url = f"https://www.coursera.org{prefix}{slug}"

    try:
        res = session.get(course_url, timeout=7)
        if res.status_code != 200:
            return None

        soup = BeautifulSoup(res.text, "html.parser")
        page_text = soup.get_text(separator=" ")

        details = {
            "Field": field,
            "Source": "Coursera",
            "URL": course_url,
            "Title": slug.replace("-", " ").title(),
            "Description": None,
            "Language": "English",
            "Average_Rating": None,
            "Review_Count": 0,
            "Level": None,
            "Output_Skills": None,
            "Total_Duration": None,
            "Enrollment_Count": 0,
            "Has_Certificate": True,
            "Is_Free_Audit": True
        }


        title_tag = soup.find("title")
        if title_tag:
            details["Title"] = title_tag.text.split(" | ")[0].strip()


        desc_tag = soup.find("meta", attrs={"name": "description"})
        if desc_tag:
            details["Description"] = desc_tag.get("content", "").strip()


        for tag in soup.find_all('script', type='application/ld+json'):
            try:
                ld_data = json.loads(tag.string)
                if isinstance(ld_data, list):
                    ld_data = ld_data[0]

                if ld_data.get('@type') in ['Course', 'Specialization']:
                    aggregate = ld_data.get('aggregateRating', {})
                    if aggregate:
                        details["Average_Rating"] = aggregate.get('ratingValue')
                        rev_count = aggregate.get('reviewCount')
                        if rev_count is not None:
                            try:
                                details["Review_Count"] = int(str(rev_count).replace(",", "").replace(".", "").strip())
                            except (ValueError, TypeError):
                                pass
            except Exception:
                continue


        skills_part = extract_text_after_heading(soup, SKILLS_HEADING_VARIANTS)
        tools_part = extract_text_after_heading(soup, TOOLS_HEADING_VARIANTS)
        combined = [p for p in [skills_part, tools_part] if p]
        if combined:
            all_items = []
            for part in combined:
                all_items.extend([x.strip() for x in part.split(",")])
            details["Output_Skills"] = ", ".join(sorted(set(all_items)))


        level_match = re.search(r"\b(Beginner|Intermediate|Advanced|Mixed)\b\s*level", page_text, re.IGNORECASE)
        if level_match:
            details["Level"] = level_match.group(1).title()
        else:
            for vi_term, en_term in LEVEL_MAP_VI_TO_EN.items():
                if vi_term in page_text.lower():
                    details["Level"] = en_term
                    break


        duration = extract_number_near_text(page_text, r"([\d]+)\s*(hours|giờ|months|tháng)")
        if duration:
            details["Total_Duration"] = f"{duration} hours" if "hour" in page_text.lower() or "giờ" in page_text.lower() else f"{duration} months"


        enroll = extract_number_near_text(page_text, r"([\d,\.]+)\s*(already enrolled|đã đăng ký)")
        if enroll:
            try:
                clean_enr = enroll.replace(",", "").replace(".", "").strip()
                details["Enrollment_Count"] = int(clean_enr) if clean_enr else 0
            except (ValueError, TypeError):
                details["Enrollment_Count"] = 0


        if not details["Review_Count"]:
            review_match = re.search(r'([\d,\.]+)\s*(reviews|đánh giá)', page_text, re.IGNORECASE)
            if review_match:
                try:
                    clean_rev = review_match.group(1).replace(",", "").replace(".", "").strip()
                    details["Review_Count"] = int(clean_rev) if clean_rev else 0
                except (ValueError, TypeError):
                    details["Review_Count"] = 0

        return details

    except Exception:
        return None

def run_scraper():
    print("Khởi tạo Coursera Crawler")
    driver = setup_driver(page_load_timeout=18)

    driver.get("https://www.coursera.org/")
    time.sleep(2.5)

    http_session = _build_coursera_session(driver)
    state = load_state(STATE_FILE, CATEGORIES)
    all_courses = load_existing_records(OUTPUT_CSV)

    print(f"Đã có sẵn {len(all_courses)} record từ trước.")
    print(f"Tiến độ hiện tại: {state['field_counts']}")

    try:
        for field, queries in CATEGORIES.items():
            current_field_count = state["field_counts"].get(field, 0)

            if current_field_count >= TARGET_PER_FIELD:
                print(f"\n[{field}] Đã đủ chỉ tiêu ({current_field_count}/{TARGET_PER_FIELD} khóa). Bỏ qua.")
                continue

            print(f"\n=======================================================")
            print(f"[{field}] Bắt đầu cào (Hiện có: {current_field_count}/{TARGET_PER_FIELD} khóa)")
            print(f"=======================================================")

            for i, query in enumerate(queries):
                current_count = state["field_counts"].get(field, 0)
                quota_needed = TARGET_PER_FIELD - current_count

                if quota_needed <= 0:
                    print(f"[{field}] Đã đạt mục tiêu {TARGET_PER_FIELD} khóa.")
                    break

                queries_left = len(queries) - i
                calculated_limit = math.ceil(quota_needed / queries_left)
                current_limit = min(calculated_limit, MAX_CAP_PER_QUERY)

                t0 = time.time()
                print(f"\n[{field}] ({i+1}/{len(queries)}) Tìm: '{query}'")
                print(f"  -> Cần bù: {quota_needed} | Hạn mức: {current_limit} khóa (Trần: {MAX_CAP_PER_QUERY})")


                course_items = get_coursera_slugs_by_pages(
                    driver, query, limit=current_limit, seen_urls=state["seen_urls"]
                )

                if not course_items:
                    print(f"  -> Không có khóa học mới nào cho '{query}'.")
                    state["completed_queries"].add((field, query))
                    save_state(state)
                    continue

                items_to_crawl = []
                for prefix, slug in course_items:
                    url = f"https://www.coursera.org{prefix}{slug}"
                    if url not in state["seen_urls"]:
                        items_to_crawl.append((prefix, slug))
                    if len(items_to_crawl) >= current_limit or (state["field_counts"].get(field, 0) + len(items_to_crawl)) >= TARGET_PER_FIELD:
                        break

                print(f"  -> Thu được {len(items_to_crawl)} slug MỚI")

                new_records = []
                with concurrent.futures.ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
                    future_to_item = {
                        executor.submit(fetch_single_course, http_session, prefix, slug, field): (prefix, slug)
                        for prefix, slug in items_to_crawl
                    }
                    for future in concurrent.futures.as_completed(future_to_item):
                        record = future.result()
                        if record:
                            new_records.append(record)

                if new_records:
                    for rec in new_records:
                        all_courses.append(rec)
                        state["seen_urls"].add(rec["URL"])
                        state["field_counts"][field] = state["field_counts"].get(field, 0) + 1

                    save_records_to_csv(all_courses, OUTPUT_CSV)
                    save_state(state, STATE_FILE)

                state["completed_queries"].add((field, query))
                elapsed = time.time() - t0
                print(f"  -> Hoàn thành '{query}': +{len(new_records)} khóa trong {elapsed:.1f}s.")

            print(f"[{field}] Hoàn thành chuyên ngành với {state['field_counts'].get(field, 0)} khóa học.")

    finally:
        try:
            driver.quit()
        except Exception:
            pass

    print(f"\n=== HOÀN TẤT TOÀN BỘ TIẾN TRÌNH ===")
    print(f"Tổng số record thu thập được: {len(all_courses)}")
    print("=== TỔNG KẾT THEO CHUYÊN NGÀNH ===")
    for f, count in state["field_counts"].items():
        print(f" - {f}: {count}/{TARGET_PER_FIELD} khóa học")

    os._exit(0)

if __name__ == "__main__":
    run_scraper()
