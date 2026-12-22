import pandas as pd
import numpy as np
import re
from pathlib import Path
from skill_filters import clean_skill_field

BASE_DIR = Path(__file__).parent
RAW_DIR = BASE_DIR.parent.parent / "data" / "raw" / "datacamp"
OUT_DIR = BASE_DIR.parent.parent / "data" / "processed" / "courses"

RE_NUM = re.compile(r'(\d+(?:\.\d+)?)')

BLACKLIST_TAGS = {'theory', 'essentials'}
UPPERCASE_MAP = {
    'sql': 'SQL', 'r': 'R', 'aws': 'AWS', 'gcp': 'GCP', 'nlp': 'NLP',
    'bi': 'BI', 'api': 'API', 'etl': 'ETL', 'llm': 'LLM', 'ai': 'AI'
}

DOMAIN_REGEX_DATACAMP = {
    "HTTT": [re.compile(p, re.I) for p in [r"\bnetwork", r"\bcloud\b", r"\blinux\b", r"\bwindows\b", r"\bactive directory\b", r"\bhardware\b", r"\bserver\b", r"\binfrastructure\b", r"\baws\b", r"\bazure\b", r"\bcomptia\b", r"\bdatabase administration\b", r"\bsnowflake\b", r"\bdatabricks\b", r"\bdatabase design\b"]],
    "KTDL": [re.compile(p, re.I) for p in [r"\bdata privacy\b", r"\bdata engineering\b", r"\bdata science\b", r"\bdata analysis\b", r"\bdata analytics\b", r"\bsql\b", r"\bpython\b", r"\br\b", r"\btableau\b", r"\bpower bi\b", r"\bexcel\b", r"\bspreadsheet\b", r"\bspark\b", r"\bpandas\b", r"\bdata visualization\b", r"\bstatistics\b"]],
    "CNPM": [re.compile(p, re.I) for p in [r"\bsoftware development\b", r"\bsecure coding\b", r"\bweb development\b", r"\bdevops\b", r"\bprogramming\b", r"\bsoftware engineering\b", r"\bgit\b", r"\bgithub\b", r"\bjava\b"]],
    "TTNT": [re.compile(p, re.I) for p in [r"\bmachine learning\b", r"\bartificial intelligence\b", r"\bdeep learning\b", r"\bai\b", r"\bnatural language processing\b", r"\bnlp\b", r"\bchatgpt\b", r"\bllm\b", r"\bgenerative\b", r"\bopenai\b", r"\bpytorch\b", r"\btensorflow\b", r"\brag\b"]],
    "ATTT": [re.compile(p, re.I) for p in [r"\bsecurity\b", r"\bcyber", r"\bpenetration\b", r"\bhack", r"\bsoc\b", r"\bmalware\b", r"\bcryptography\b", r"\bcve\b", r"\bthreat", r"\bvulnerability\b", r"\bincident\b", r"\bowasp\b", r"\bcissp\b"]],
}

def classify_datacamp_course(row):
    text = f"{str(row.get('Title', ''))} {str(row.get('Description', ''))} {str(row.get('Output_Skills', ''))}".lower()
    scores = {"HTTT": 0, "KTDL": 0, "CNPM": 0, "TTNT": 0, "ATTT": 0}
    for field, patterns in DOMAIN_REGEX_DATACAMP.items():
        for pat in patterns:
            cnt = len(pat.findall(text))
            scores[field] += cnt * 2 if field in ["TTNT", "HTTT"] else cnt
    scores["KTDL"] += 0.5
    return max(scores, key=scores.get)

def parse_dc_duration_fast(durations):
    results = []
    for val in durations:
        if pd.isna(val):
            results.append(np.nan)
            continue
        m = RE_NUM.search(str(val))
        results.append(float(m.group(1)) if m else np.nan)
    return results

def normalize_dc_token(t):
    low = t.strip().lower()
    if low in UPPERCASE_MAP:
        return UPPERCASE_MAP[low]
    elif low == 'python':
        return 'Python'
    return t.title() if t.islower() else t

def prefilter_dc_blacklist(val):
    if pd.isna(val) or str(val).strip() == "":
        return ""
    tokens = [s.strip() for s in str(val).split(',') if s.strip()]
    kept = [normalize_dc_token(t) for t in tokens if t.lower() not in BLACKLIST_TAGS]
    return ", ".join(kept)

def preprocess_datacamp(
    input_path: str = str(RAW_DIR / "DataCamp_Raw.csv"),
    output_path: str = str(OUT_DIR / "DataCamp_Preprocessed.csv"),
):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(input_path)

    if "Field" not in df.columns:
        df["Field"] = df.apply(classify_datacamp_course, axis=1)
    else:
        unclassified = df["Field"].isna() | df["Field"].astype(str).str.strip().str.lower().isin(["chưa phân loại", "chua phan loai", "none", "nan", ""])
        if unclassified.any():
            df.loc[unclassified, "Field"] = df[unclassified].apply(classify_datacamp_course, axis=1)

    df['Duration_Hours'] = parse_dc_duration_fast(df['Total_Duration'])
    df['Duration_Hours'] = df['Duration_Hours'].fillna(4.0)

    df['is_rating_imputed'] = df['Average_Rating'].isnull()
    mean_rating = round(df['Average_Rating'].mean(), 2)
    df['Average_Rating'] = df['Average_Rating'].fillna(mean_rating)
    df['Review_Count'] = df['Review_Count'].fillna(0).astype(int)
    df['Enrollment_Count'] = 0

    df['Description'] = df['Description'].fillna(df['Title'])

    df['Skills'] = (
        df['Output_Skills']
        .apply(prefilter_dc_blacklist)
        .apply(clean_skill_field)
    )

    df['Level_Standardized'] = df['Level'].astype(str).str.strip().str.capitalize()

    skills_suffix = np.where(df['Skills'] != "", ". Skills: " + df['Skills'], "")
    df['Text_For_NLP'] = df['Title'].astype(str) + ". " + df['Description'].astype(str) + skills_suffix

    selected_cols = [
        'Field', 'Source', 'URL', 'Title', 'Description', 'Language',
        'Level_Standardized', 'Duration_Hours', 'Average_Rating', 'Review_Count',
        'Enrollment_Count', 'Skills', 'Has_Certificate', 'Is_Free_Audit',
        'is_rating_imputed', 'Text_For_NLP'
    ]
    df_clean = df[selected_cols]

    df_clean.to_csv(output_path, index=False, encoding='utf-8-sig')
    print(f"Xử lý hoàn tất! Đã lưu {len(df_clean)} bản ghi sạch vào: {output_path}")
    return df_clean

if __name__ == '__main__':
    preprocess_datacamp()
