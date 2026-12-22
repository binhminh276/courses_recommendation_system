import pandas as pd
import numpy as np
import re
from pathlib import Path
from skill_filters import clean_skill_field

BASE_DIR = Path(__file__).parent
RAW_DIR = BASE_DIR.parent.parent / "data" / "raw" / "cybrary"
OUT_DIR = BASE_DIR.parent.parent / "data" / "processed" / "courses"

RE_HOUR = re.compile(r'(\d+)\s*h', re.IGNORECASE)
RE_MIN = re.compile(r'(\d+)\s*m', re.IGNORECASE)

DOMAIN_REGEX_CYBRARY = {
    "HTTT": [re.compile(p, re.I) for p in [r"\bnetwork", r"\bcloud\b", r"\blinux\b", r"\bwindows\b", r"\bactive directory\b", r"\bhardware\b", r"\bserver\b", r"\binfrastructure\b", r"\baws\b", r"\bazure\b", r"\bcomptia a\+\b"]],
    "KTDL": [re.compile(p, re.I) for p in [r"\bdata privacy\b", r"\bdata engineering\b", r"\bdata science\b", r"\bsql\b"]],
    "CNPM": [re.compile(p, re.I) for p in [r"\bsoftware development\b", r"\bsecure coding\b", r"\bweb development\b", r"\bdevops\b"]],
    "TTNT": [re.compile(p, re.I) for p in [r"\bmachine learning\b", r"\bartificial intelligence\b", r"\bdeep learning\b", r"\bai\b"]],
    "ATTT": [re.compile(p, re.I) for p in [r"\bsecurity\b", r"\bcyber", r"\bpenetration\b", r"\bhack", r"\bsoc\b", r"\bmalware\b", r"\bcryptography\b", r"\bcve", r"\bthreat", r"\bvulnerability\b", r"\bincident\b", r"\bowasp\b", r"\bcissp\b"]],
}

def classify_cybrary_course(row):
    text = f"{str(row.get('Title', ''))} {str(row.get('Description', ''))} {str(row.get('Output_Skills', ''))}".lower()
    scores = {"HTTT": 0, "KTDL": 0, "CNPM": 0, "TTNT": 0, "ATTT": 0}
    for field, patterns in DOMAIN_REGEX_CYBRARY.items():
        for pat in patterns:
            scores[field] += len(pat.findall(text))
    scores["ATTT"] += 0.5
    return max(scores, key=scores.get)

def parse_cyb_duration_fast(durations):
    results = []
    for val in durations:
        if pd.isna(val) or str(val).strip() == "":
            results.append(np.nan)
            continue
        s = str(val).strip()
        h_m = RE_HOUR.search(s)
        m_m = RE_MIN.search(s)
        hours = float(h_m.group(1)) if h_m else 0.0
        minutes = float(m_m.group(1)) if m_m else 0.0
        if h_m or m_m:
            results.append(round(hours + (minutes / 60.0), 2))
        else:
            results.append(np.nan)
    return results

def preprocess_cybrary(
    input_path: str = str(RAW_DIR / "Cybrary_Raw.csv"),
    output_path: str = str(OUT_DIR / "Cybrary_Preprocessed.csv"),
):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(input_path)

    if "Field" not in df.columns:
        df["Field"] = df.apply(classify_cybrary_course, axis=1)
    else:
        unclassified = df["Field"].isna() | df["Field"].astype(str).str.strip().str.lower().isin(["chưa phân loại", "chua phan loai", "none", "nan", ""])
        if unclassified.any():
            df.loc[unclassified, "Field"] = df[unclassified].apply(classify_cybrary_course, axis=1)

    df['Duration_Hours'] = parse_cyb_duration_fast(df['Total_Duration'])
    df['Duration_Hours'] = df['Duration_Hours'].fillna(df['Duration_Hours'].median())

    df['Average_Rating'] = 4.50
    df['Review_Count'] = 0
    df['is_rating_imputed'] = True
    df['Enrollment_Count'] = df['Enrollment_Count'].fillna(0).astype(int)

    df['Level_Standardized'] = df['Level'].fillna('Intermediate').astype(str).str.strip().str.capitalize()
    df['Language'] = 'English'
    df['Has_Certificate'] = df['Has_Certificate'].fillna(False).astype(bool)

    df['Description'] = df['Description'].fillna(df['Title'])

    df['Skills'] = df['Output_Skills'].apply(clean_skill_field)

    skills_suffix = np.where(df['Skills'] != "", ". Skills: " + df['Skills'], "")
    df['Text_For_NLP'] = df['Title'].astype(str) + ". " + df['Description'].astype(str) + skills_suffix

    selected_cols = [
        'Field', 'Source', 'URL', 'Title', 'Description', 'Language',
        'Level_Standardized', 'Duration_Hours', 'Average_Rating', 'Review_Count',
        'Enrollment_Count', 'Skills', 'Has_Certificate', 'Is_Free_Audit',
        'is_rating_imputed', 'Text_For_NLP'
    ]

    df_clean = df[selected_cols]
    df_clean.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"Tiền xử lý Cybrary hoàn tất! Đã lưu {len(df_clean)} bản ghi vào: {output_path}")
    return df_clean

if __name__ == "__main__":
    preprocess_cybrary()
