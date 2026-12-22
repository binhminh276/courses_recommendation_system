import os
import re
import json
import time
from pathlib import Path

import pandas as pd

from crawler_utils import (
    load_existing_records as _load_records_from_csv,
    random_delay,
    save_records_to_csv,
    setup_driver,
)



OUTPUT_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "cybrary"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_CSV = OUTPUT_DIR / "Cybrary_Raw.csv"
OUTPUT_CSV_PARTIAL = OUTPUT_DIR / "Cybrary_Raw_partial.csv"

from bs4 import BeautifulSoup


def load_existing_records():
    for path in [OUTPUT_CSV, OUTPUT_CSV_PARTIAL]:
        if path.exists():
            try:
                df = pd.read_csv(path)
                return df.to_dict("records"), set(df["URL"].dropna().tolist())
            except Exception:
                pass
    return [], set()

def extract_stat_bar(page_text: str) -> dict:
    result = {"duration": None, "level": None, "enrollees": None}

    idx = page_text.find("Time")
    if idx != -1:
        before = page_text[max(0, idx - 20): idx]
        match = re.search(r"(?:(\d+)\s*)?H\s*(\d+)\s*M\s*$", before)
        if match:
            hours, minutes = match.group(1), match.group(2)
            result["duration"] = f"{hours}h {minutes}m" if hours else f"{minutes}m"
        else:
            match = re.search(r"(\d+)\s*Min\w*\s*$", before, re.IGNORECASE)
            if match:
                result["duration"] = f"{match.group(1)}m"

        after_time = page_text[idx + len("Time"): idx + len("Time") + 30]
        level_match = re.search(r"\b(Beginner|Intermediate|Advanced|Expert)\b", after_time, re.IGNORECASE)
        if level_match:
            result["level"] = level_match.group(1).title()

    enroll_idx = page_text.find("Enrollees")
    if enroll_idx != -1:
        before_enroll = page_text[max(0, enroll_idx - 20): enroll_idx]
        match = re.search(r"[\d,]+\s*$", before_enroll)
        if match:
            try:
                clean_enr = match.group(0).strip().replace(",", "")
                result["enrollees"] = int(clean_enr) if clean_enr else 0
            except (ValueError, TypeError):
                result["enrollees"] = 0

    return result

def find_course_ld_json(soup: BeautifulSoup) -> dict | None:
    for tag in soup.find_all("script", type="application/ld+json"):
        if not tag.string:
            continue
        try:
            data = json.loads(tag.string)
        except json.JSONDecodeError:
            continue

        candidates = data if isinstance(data, list) else [data]
        for item in candidates:
            if isinstance(item, dict) and item.get("@type") == "Course":
                return item
    return None

def extract_skills_from_ld_json(course_data: dict) -> str | None:
    skills = []
    for field in ["about", "teaches", "competencyRequired"]:
        value = course_data.get(field)
        if not value:
            continue
        items = value if isinstance(value, list) else [value]
        for item in items:
            if isinstance(item, dict) and "name" in item:
                skills.append(item["name"])
            elif isinstance(item, str):
                skills.append(item)
    return ", ".join(sorted(set(skills))) if skills else None





def get_all_cybrary_slugs(driver):
    slugs = []

    sitemap_urls = [
        "https://www.cybrary.it/sitemap.xml",
        "https://www.cybrary.it/server-sitemap.xml"
    ]

    for url in sitemap_urls:
        try:
            driver.get(url)
            time.sleep(3)
            page_source = driver.page_source

            slug_matches = re.findall(r'https://www\.cybrary\.it/course/([a-zA-Z0-9\-_]+)', page_source)

            for slug in slug_matches:
                clean_slug = slug.strip()
                if clean_slug and clean_slug not in slugs:
                    slugs.append(clean_slug)
        except Exception as e:
            print(f"    [Cảnh báo] Không thể đọc {url}: {e}")

    print(f" -> Đã tìm thấy TỔNG CỘNG {len(slugs)} khóa học trên toàn nền tảng.")
    return slugs

def scrape_cybrary_course(driver, slug):
    course_url = f"https://www.cybrary.it/course/{slug}"
    try:
        driver.get(course_url)
        time.sleep(6)

        soup = BeautifulSoup(driver.page_source, "html.parser")
        if soup.title and "404" in soup.title.text:
            return None

        details = {
            "Title": slug.replace("-", " ").title(),
            "Description": None,
            "Language": "English",
            "Average_Rating": None,
            "Review_Count": None,
            "Level": None,
            "Output_Skills": None,
            "Total_Duration": None,
            "Enrollment_Count": None,
            "Has_Certificate": None,
            "Is_Free_Audit": False
        }

        page_text = soup.get_text(separator=" ")
        course_data = find_course_ld_json(soup)

        if course_data:
            details["Title"] = course_data.get("name", details["Title"])
            details["Description"] = course_data.get("description")
            details["Language"] = course_data.get("inLanguage", "English")

            rating = course_data.get("aggregateRating")
            if isinstance(rating, dict):
                try:
                    details["Average_Rating"] = float(rating.get("ratingValue"))
                except (ValueError, TypeError):
                    pass
                try:
                    rev = rating.get("ratingCount") or rating.get("reviewCount")
                    details["Review_Count"] = int(str(rev).replace(",", "").strip()) if rev else 0
                except (ValueError, TypeError):
                    pass

            details["Output_Skills"] = extract_skills_from_ld_json(course_data)
            has_credential = course_data.get("hasCredential") or course_data.get("educationalCredentialAwarded")
            details["Has_Certificate"] = bool(has_credential)
        else:
            desc_tag = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", property="og:description")
            if desc_tag:
                details["Description"] = desc_tag.get("content", "").strip()

        stats = extract_stat_bar(page_text)
        details["Total_Duration"] = stats["duration"]
        details["Level"] = stats["level"]
        details["Enrollment_Count"] = stats["enrollees"]



        return details
    except Exception as e:
        print(f" -> Lỗi bóc tách khóa học: {e}")
        return None



def run_scraper():
    print("Khởi tạo Trình duyệt Cybrary Crawler... Bắt đầu chiến lược Sitemap Crawler.")
    driver = setup_driver()
    all_courses, seen_urls = load_existing_records()
    print(f"Đã có sẵn {len(all_courses)} record từ trước.")

    try:

        all_slugs = get_all_cybrary_slugs(driver)

        if not all_slugs:
            print("\nThất bại: Không tìm thấy khóa học nào từ Sitemap.")
            return

        print("\nBắt đầu cào chi tiết từng khóa học...")
        for i, slug in enumerate(all_slugs, 1):
            url = f"https://www.cybrary.it/course/{slug}"
            if url in seen_urls:
                continue

            print(f"[{i}/{len(all_slugs)}] Đang cào: {slug}")

            details = scrape_cybrary_course(driver, slug)

            if details:
                record = {
                    "Field": "Chưa phân loại",
                    "Source": "Cybrary",
                    "URL": url
                }
                record.update(details)
                all_courses.append(record)
                seen_urls.add(url)


                if len(all_courses) % 5 == 0:
                    pd.DataFrame(all_courses).to_csv(OUTPUT_CSV_PARTIAL, index=False, encoding="utf-8-sig")

    finally:
        try:
            driver.quit()
        except Exception:
            pass

    if all_courses:
        df = pd.DataFrame(all_courses)
        df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
        print(f"\nThành công! Đã vét sạch nền tảng và lưu {len(df)} khóa học.")
    else:
        print("\nThất bại: Không thu thập được dữ liệu chi tiết nào.")

    os._exit(0)

if __name__ == "__main__":
    run_scraper()
