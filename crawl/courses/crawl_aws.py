import os
import re
import time
from pathlib import Path

from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from crawler_utils import (
    extract_number_near_text,
    load_existing_records,
    load_state,
    random_delay,
    save_records_to_csv,
    save_state,
    setup_driver,
)

CATEGORIES = {
    "HTTT": [
        "databases", "storage", "cloud practitioner", "cloud computing", "serverless",
        "system administration", "networking", "amazon vpc", "amazon rds", "amazon s3",
    ],
    "KTDL": [
        "data analytics", "data engineering", "big data", "amazon emr", "redshift",
        "amazon athena", "data lake", "amazon kinesis", "aws glue",
    ],
    "TTNT": [
        "machine learning", "generative ai", "amazon sagemaker", "amazon bedrock",
        "amazon q", "computer vision",
    ],
    "CNPM": ["devops", "microservices", "containers"],
}

FIELD_TARGETS = {
    "HTTT": 1000,
    "KTDL": 1000,
    "TTNT": 400,
    "CNPM": 200,
}

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "aws"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_CSV = OUTPUT_DIR / "AWS_Raw.csv"
STATE_FILE = OUTPUT_DIR / "crawl_state.json"

NEXT_HEADINGS_AFTER_DESCRIPTION = ["Objectives", "AWS Services", "Overview", "Intended Audience"]

def _setup_aws_driver():
    return setup_driver(page_load_timeout=60, disable_images=False)

def get_aws_slugs(driver, query, limit=50):
    MAX_PAGES = 20
    slugs = []

    encoded_query = query.replace(" ", "+")

    js_extract_links_fn = (
        "function extractLinks() {\n"
        "    let links = new Set();\n"
        "    document.querySelectorAll('*').forEach(el => {\n"
        "        if (el.tagName === 'A' && el.href) {\n"
        "            if (el.href.includes('skillbuilder.aws/learn/')) {\n"
        "                links.add(new URL(el.href).pathname);\n"
        "            }\n"
        "        }\n"
        "        if (el.shadowRoot) {\n"
        "            el.shadowRoot.querySelectorAll('a').forEach(a => {\n"
        "                if (a.href && a.href.includes('skillbuilder.aws/learn/')) {\n"
        "                    links.add(new URL(a.href).pathname);\n"
        "                }\n"
        "            });\n"
        "        }\n"
        "    });\n"
        "    return Array.from(links);\n"
        "}\n"
        "return extractLinks();"
    )

    no_growth_streak = 0
    MAX_NO_GROWTH = 2

    for page in range(1, MAX_PAGES + 1):
        page_url = f"https://skillbuilder.aws/search?searchText={encoded_query}&page={page}"
        print(f" -> Đang quét trang {page}: {query}")

        try:
            driver.get(page_url)

            time.sleep(6 if page == 1 else 3.5)

            driver.execute_script("window.scrollTo(0, document.body.scrollHeight * 0.5);")
            time.sleep(0.5)
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(0.5)

            page_paths = driver.execute_script(js_extract_links_fn)

            if page == 1 and not page_paths:
                time.sleep(3)
                page_paths = driver.execute_script(js_extract_links_fn)

            before_count = len(slugs)

            for path in page_paths:
                clean_path = path.split("?")[0].strip()
                if clean_path and "/learn/" in clean_path and clean_path not in slugs:
                    slugs.append(clean_path)

            new_count = len(slugs) - before_count
            print(f"    + Trang {page}: +{new_count} slug mới (tổng: {len(slugs)})")

            if new_count == 0:
                no_growth_streak += 1
                if no_growth_streak >= MAX_NO_GROWTH:
                    print(f"    [!] {MAX_NO_GROWTH} trang liên tiếp không có khóa mới. Dừng phân trang.")
                    break
            else:
                no_growth_streak = 0

            if len(slugs) >= limit:
                break

        except Exception as e:
            print(f" -> Lỗi quét trang {page}: {e}")
            break

    print(f" -> Thu được {len(slugs[:limit])} slug cho từ khóa '{query}'.")
    return slugs[:limit]

def scrape_aws_course(driver, slug_path):
    course_url = f"https://skillbuilder.aws{slug_path}"
    try:
        driver.get(course_url)
        time.sleep(4)

        def click_details_tab():
            driver.execute_script("document.querySelectorAll('button, a, [role=\"tab\"]').forEach(el => { const txt = (el.textContent || '').trim().toLowerCase(); if (txt === 'details') { el.click(); } });")

        def click_show_more():
            driver.execute_script("document.querySelectorAll('button, a, span').forEach(el => { const txt = (el.textContent || '').trim().toLowerCase(); if (txt === 'show more' || txt === 'xem thêm') { el.click(); } });")

        click_details_tab()
        time.sleep(1)
        click_show_more()
        time.sleep(1)
        page_text = driver.execute_script("return document.body.innerText;")

        if "Description" not in page_text:
            time.sleep(3)
            click_details_tab()
            time.sleep(1)
            click_show_more()
            time.sleep(1)
            page_text = driver.execute_script("return document.body.innerText;")

        soup = BeautifulSoup(driver.page_source, "html.parser")

        if soup.title and "404" in soup.title.text:
            return None

        details = {
            "Title": None,
            "Description": None,
            "Language": "English",
            "Average_Rating": None,
            "Review_Count": 0,
            "Level": "Fundamental",
            "Output_Skills": None,
            "Total_Duration": None,
            "Enrollment_Count": 0,
            "Has_Certificate": False,
            "Is_Free_Audit": True
        }

        try:
            url_parts = slug_path.strip("/").split("/")
            if len(url_parts) >= 3:
                details["Title"] = url_parts[2].replace("-", " ").title()
        except Exception:
            pass

        desc_positions = [m.start() for m in re.finditer("Description", page_text)]

        for pos in desc_positions:
            after_heading = page_text[pos + len("Description"):]
            for next_heading in NEXT_HEADINGS_AFTER_DESCRIPTION:
                if next_heading in after_heading:
                    after_heading = after_heading.split(next_heading, 1)[0]
                    break

            cleaned = after_heading.strip()
            cleaned = re.sub(r"\s*Show (more|less)\s*$", "", cleaned, flags=re.IGNORECASE).strip()

            if 20 < len(cleaned) < 2000:
                details["Description"] = " ".join(cleaned.split())
                break

        aws_services = re.findall(r"\b(Amazon [A-Z][a-zA-Z0-9]+|AWS [A-Z][a-zA-Z0-9]+)\b", page_text)
        general_tech = []
        for tech in ["Machine Learning", "Data Engineering", "Data Analytics", "Security", "Database", "Cloud", "Storage"]:
            if re.search(rf"\b{tech}\b", page_text, re.IGNORECASE):
                general_tech.append(tech)

        clean_skills = list(set(aws_services + general_tech))
        if clean_skills:
            details["Output_Skills"] = ", ".join(sorted(clean_skills))

        duration_hrs = extract_number_near_text(page_text, r"([\d\.]+)\s*(hours|hrs|giờ)")
        duration_mins = extract_number_near_text(page_text, r"([\d]+)\s*(minutes|mins|phút|m)")

        if duration_hrs:
            details["Total_Duration"] = f"{duration_hrs} hours"
        elif duration_mins:
            details["Total_Duration"] = f"{duration_mins} minutes"

        level_match = re.search(r"\b(Fundamental|Intermediate|Advanced)\b", page_text, re.IGNORECASE)
        if level_match:
            details["Level"] = level_match.group(1).title()

        rating_match = re.search(r'([\d][\.,][\d])\s*\(([\d,\.]+)\)', page_text)
        if rating_match:
            try:
                details["Average_Rating"] = float(rating_match.group(1).replace(",", "."))
            except (ValueError, TypeError):
                details["Average_Rating"] = None
            try:
                clean_rev = rating_match.group(2).replace(",", "").replace(".", "").strip()
                details["Review_Count"] = int(clean_rev) if clean_rev else 0
            except (ValueError, TypeError):
                details["Review_Count"] = 0

        return details

    except Exception as e:
        print(f" -> Loi boc tach khoa hoc: {e}")
        return None

def run_scraper():
    print("Khởi tạo Trình duyệt AWS Crawler")
    driver = _setup_aws_driver()

    state = load_state(STATE_FILE, CATEGORIES)
    all_courses = load_existing_records(OUTPUT_CSV)

    print(f"Đã có sẵn {len(all_courses)} record từ trước.")
    print(f"Tiến độ theo lĩnh vực: {state['field_counts']} | Quota mục tiêu: {FIELD_TARGETS}")

    try:
        for field, queries in CATEGORIES.items():
            target = FIELD_TARGETS.get(field, 500)

            for query in queries:
                query_key = (field, query)

                if state["field_counts"].get(field, 0) >= target:
                    print(f"[BỊ QUA] '{field}' đã đạt quota {target} - chuyển lĩnh vực khác.")
                    break

                if query_key in state["completed_queries"]:
                    print(f"[BỊ QUA] '{query}' ({field}) đã crawl xong trước đó.")
                    continue

                print(f"\n[{field}] Đang cào: '{query}' (Đã thu thập: {state['field_counts'].get(field, 0)}/{target})")

                slugs = get_aws_slugs(driver, query, limit=50)

                if not slugs:
                    print(" -> Không có kết quả hoặc bị từ chối.")
                    state["completed_queries"].add(query_key)
                    save_state(state, STATE_FILE)
                    random_delay()
                    continue

                for slug_path in slugs:
                    if state["field_counts"].get(field, 0) >= target:
                        break

                    url = f"https://skillbuilder.aws{slug_path}"
                    if url in state["seen_urls"]:
                        continue

                    print(f" -> Đang cào: {slug_path.split('/')[-1]}")
                    details = scrape_aws_course(driver, slug_path)

                    if details:
                        record = {"Field": field, "Source": "AWS Skill Builder", "URL": url}
                        record.update(details)
                        all_courses.append(record)

                        state["seen_urls"].add(url)
                        state["field_counts"][field] = state["field_counts"].get(field, 0) + 1

                save_records_to_csv(all_courses, OUTPUT_CSV)
                state["completed_queries"].add(query_key)
                save_state(state, STATE_FILE)
                random_delay()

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
