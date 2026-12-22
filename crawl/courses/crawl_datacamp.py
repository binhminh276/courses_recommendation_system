import os
import re
import time
import json
from pathlib import Path

from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import pandas as pd
from crawler_utils import (
    extract_number_near_text,
    save_records_to_csv,
    save_state,
    load_state,
    setup_driver,
)


OUTPUT_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "datacamp"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_CSV = OUTPUT_DIR / "DataCamp_Raw.csv"
OUTPUT_CSV_PARTIAL = OUTPUT_DIR / "DataCamp_Raw_partial.csv"
STATE_FILE = OUTPUT_DIR / "crawl_state.json"


DATACAMP_CATEGORIES = {"DataCamp": []}

MAX_PAGES = 30


def load_existing_records():
    for path in [OUTPUT_CSV, OUTPUT_CSV_PARTIAL]:
        if path.exists():
            try:
                df = pd.read_csv(path)
                return df.to_dict("records"), set(df["URL"].dropna().tolist())
            except Exception:
                pass
    return [], set()


def wait_and_scroll(driver, wait_time=5):
    time.sleep(wait_time)
    for i in range(1, 6):
        driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight * ({i} / 5));")
        time.sleep(1)



def get_all_datacamp_slugs_via_pagination(driver):
    print(" -> Đang quét danh mục tổng ...")
    master_slugs = set()

    for page in range(1, MAX_PAGES + 1):
        url = f"https://www.datacamp.com/courses-all?page={page}"
        print(f"    + Đang quét Trang {page}...")

        try:
            driver.get(url)
            wait_and_scroll(driver, wait_time=4)

            soup = BeautifulSoup(driver.page_source, "html.parser")


            page_slugs = []
            for link in soup.find_all("a", href=True):
                href = link["href"]
                if "/courses/" in href:
                    slug = href.split("/courses/")[1].split("?")[0].strip("/")
                    if slug and slug not in page_slugs:
                        page_slugs.append(slug)
                        master_slugs.add(slug)


            if not page_slugs:
                print(f"    [!] Trang {page} trống. Kết thúc quét danh sách.")
                break

        except Exception as e:
            print(f" -> Lỗi quét trang {page}: {e}")
            break

    print(f" -> Tìm thấy TỔNG CỘNG {len(master_slugs)} khóa học duy nhất.")
    return list(master_slugs)

def scrape_datacamp_course(driver, slug):
    course_url = f"https://www.datacamp.com/courses/{slug}"
    try:
        driver.get(course_url)
        wait_and_scroll(driver, wait_time=4)

        soup = BeautifulSoup(driver.page_source, "html.parser")
        page_text = soup.get_text(separator=" ")

        if "404" in soup.title.text if soup.title else False:
            return None

        details = {
            "Title": slug.replace("-", " ").title(),
            "Description": None,
            "Language": "English",
            "Average_Rating": None,
            "Review_Count": None,
            "Level": "Beginner",
            "Output_Skills": None,
            "Total_Duration": None,
            "Enrollment_Count": None,
            "Has_Certificate": True,
            "Is_Free_Audit": False
        }

        title_tag = soup.find("title")
        h1_tag = soup.find("h1")
        if title_tag and "DataCamp" in title_tag.text:
            details["Title"] = title_tag.text.split(" | ")[0].strip()
        elif h1_tag:
            details["Title"] = h1_tag.text.strip()

        desc_tag = soup.find("meta", attrs={"name": "description"})
        if desc_tag:
            details["Description"] = desc_tag.get("content", "").strip()

        clean_skills = []
        for tag in soup.find_all('script', type='application/ld+json'):
            try:
                ld_data = json.loads(tag.string)
                if isinstance(ld_data, list):
                    ld_data = ld_data[0]
                if ld_data.get('@type') == 'Course':

                    agg_rating = ld_data.get('aggregateRating')
                    if isinstance(agg_rating, dict):
                        try:
                            details["Average_Rating"] = float(agg_rating.get("ratingValue"))
                        except (ValueError, TypeError):
                            pass
                        try:
                            rev = agg_rating.get("ratingCount") or agg_rating.get("reviewCount")
                            details["Review_Count"] = int(str(rev).replace(",", "").strip()) if rev else 0
                        except (ValueError, TypeError):
                            pass

                    about_data = ld_data.get('about', [])
                    if isinstance(about_data, list):
                        for item in about_data:
                            if isinstance(item, dict) and 'name' in item:
                                clean_skills.append(item['name'])
                            elif isinstance(item, str):
                                clean_skills.append(item)
            except Exception:
                continue

        if not clean_skills:
            for img in soup.find_all("img", alt=True):
                alt_text = img["alt"].strip()
                if "logo" in alt_text.lower() and len(alt_text) < 30:
                    tech_name = alt_text.lower().replace("logo", "").title().strip()
                    if tech_name not in clean_skills:
                        clean_skills.append(tech_name)

        if not clean_skills:
            for a_tag in soup.find_all("a", href=True):
                if "/technologies/" in a_tag["href"] or "/topics/" in a_tag["href"]:
                    tech = a_tag.get_text(strip=True)
                    if tech and len(tech) < 30 and tech not in clean_skills:
                        clean_skills.append(tech)

        if clean_skills:
            details["Output_Skills"] = ", ".join(sorted(list(set(clean_skills))))

        duration = extract_number_near_text(page_text, r"([\d\.]+)\s*(hours|giờ)")
        if duration:
            details["Total_Duration"] = f"{duration} hours"

        level_match = re.search(r"\b(Intermediate|Advanced)\b", page_text, re.IGNORECASE)
        if level_match:
            details["Level"] = level_match.group(1).title()

        return details
    except Exception as e:
        print(f" -> Lỗi {slug}: {e}")
        return None


def run_scraper():
    print('Khoi tao DataCamp Crawler')
    driver = setup_driver(page_load_timeout=45)
    all_courses, seen_urls = load_existing_records()
    state = load_state(STATE_FILE, DATACAMP_CATEGORIES)
    seen_urls = seen_urls | state['seen_urls']
    print(f'Da co san {len(all_courses)} record tu truoc.')
    try:
        print('\n[GIAI DOAN 1] Thu thap link...')
        all_slugs = get_all_datacamp_slugs_via_pagination(driver)
        if not all_slugs:
            print('\nThat bai: Khong co khoa hoc.')
            return
        print(f'\n[GIAI DOAN 2] Cao {len(all_slugs)} khoa hoc...')
        for i, slug in enumerate(all_slugs, 1):
            url = f'https://www.datacamp.com/courses/{slug}'
            if url in seen_urls:
                continue
            print(f'[{i}/{len(all_slugs)}] Dang cao: {slug}')
            details = scrape_datacamp_course(driver, slug)
            if details:
                record = {'Field': 'Chua phan loai', 'Source': 'DataCamp', 'URL': url}
                record.update(details)
                all_courses.append(record)
                seen_urls.add(url)
                state['seen_urls'].add(url)
                if len(all_courses) % 10 == 0:
                    save_records_to_csv(all_courses, OUTPUT_CSV_PARTIAL)
                    save_state(state, STATE_FILE)
    finally:
        try:
            driver.quit()
        except Exception:
            pass
    if all_courses:
        save_records_to_csv(all_courses, OUTPUT_CSV)
        save_state(state, STATE_FILE)
        print(f'\nThanh cong! Luu {len(all_courses)} khoa hoc.')
    else:
        print('\nThat bai: Khong thu thap duoc du lieu.')
    os._exit(0)

if __name__ == '__main__':
    run_scraper()
