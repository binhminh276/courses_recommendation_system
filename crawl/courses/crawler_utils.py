import json
import logging
import random
import re
import time
from pathlib import Path

import pandas as pd
import requests
import undetected_chromedriver as uc

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("crawler_utils")

def setup_driver(
    page_load_timeout: int = 45,
    lang: str = "en-US",
    disable_images: bool = True,
    extra_args: list | None = None,
) -> uc.Chrome:
    options = uc.ChromeOptions()
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument(f"--lang={lang}")
    options.page_load_strategy = "eager"

    if disable_images:
        options.add_argument("--blink-settings=imagesEnabled=false")
        options.add_experimental_option(
            "prefs",
            {
                "profile.managed_default_content_settings.images": 2,
                "profile.default_content_setting_values.notifications": 2,
            },
        )

    if extra_args:
        for arg in extra_args:
            options.add_argument(arg)

    driver = uc.Chrome(options=options, use_subprocess=True)
    driver.set_page_load_timeout(page_load_timeout)
    logger.info("WebDriver khoi tao thanh cong (timeout=%ds).", page_load_timeout)
    return driver

def load_state(state_file: Path, categories: dict) -> dict:
    default_state: dict = {
        "seen_urls": set(),
        "completed_queries": set(),
        "field_counts": {field: 0 for field in categories.keys()},
    }

    if not state_file.exists():
        return default_state

    try:
        with open(state_file, "r", encoding="utf-8") as f:
            content = f.read().strip()
        if not content:
            return default_state

        data = json.loads(content)
        data["seen_urls"] = set(data.get("seen_urls", []))
        data["completed_queries"] = set(
            tuple(x) for x in data.get("completed_queries", [])
        )

        for field in categories:
            data["field_counts"].setdefault(field, 0)

        logger.info(
            "Nap state thanh cong: %d URL da thay, %d query da hoan thanh.",
            len(data["seen_urls"]),
            len(data["completed_queries"]),
        )
        return data

    except Exception as exc:
        logger.warning("[CANH BAO] File state bi hong (%s) - khoi tao lai state moi.", exc)
        return default_state

def save_state(state: dict, state_file: Path) -> None:
    temp_file = state_file.with_suffix(".tmp")
    payload = {
        "seen_urls": list(state["seen_urls"]),
        "completed_queries": [list(x) for x in state["completed_queries"]],
        "field_counts": state["field_counts"],
    }
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    temp_file.replace(state_file)

def load_existing_records(output_csv: Path) -> list:
    if output_csv.exists():
        try:
            df = pd.read_csv(output_csv)
            logger.info("Doc %d record tu '%s'.", len(df), output_csv.name)
            return df.to_dict("records")
        except Exception as exc:
            logger.warning("Khong doc duoc '%s' (%s) - bat dau lai.", output_csv.name, exc)
    return []

def save_records_to_csv(records: list, output_csv: Path) -> None:
    pd.DataFrame(records).to_csv(output_csv, index=False, encoding="utf-8-sig")

def build_session_from_driver(
    driver,
    referer: str,
    origin: str,
    accept: str = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    pool_connections: int = 10,
    pool_maxsize: int = 10,
    max_retries: int = 1,
) -> requests.Session:
    session = requests.Session()
    adapter = requests.adapters.HTTPAdapter(
        pool_connections=pool_connections,
        pool_maxsize=pool_maxsize,
        max_retries=max_retries,
    )
    session.mount("https://", adapter)
    session.mount("http://", adapter)

    user_agent: str = driver.execute_script("return navigator.userAgent;")
    session.headers.update(
        {
            "User-Agent": user_agent,
            "Accept": accept,
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": referer,
            "Origin": origin,
        }
    )

    for cookie in driver.get_cookies():
        session.cookies.set(
            cookie["name"],
            cookie["value"],
            domain=cookie.get("domain", ""),
        )

    logger.info("HTTP session duoc xay dung voi UA: %s...", user_agent[:60])
    return session

def extract_number_near_text(html_text: str, pattern: str) -> str | None:
    match = re.search(pattern, html_text, re.IGNORECASE)
    return match.group(1) if match else None

def random_delay(min_s: float = 3.0, max_s: float = 7.0) -> None:
    delay = random.uniform(min_s, max_s)
    logger.debug("Delay %.1fs ...", delay)
    time.sleep(delay)
