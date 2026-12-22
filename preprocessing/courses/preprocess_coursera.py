import pandas as pd
import numpy as np
import re
from pathlib import Path
from skill_filters import clean_skill_field

BASE_DIR = Path(__file__).parent
RAW_DIR  = BASE_DIR.parent.parent / "data" / "raw" / "coursera"
OUT_DIR  = BASE_DIR.parent.parent / "data" / "processed" / "courses"

RE_MONTH = re.compile(r'(\d+)\s*month', re.IGNORECASE)
RE_HOUR  = re.compile(r'(\d+(?:\.\d+)?)\s*hour', re.IGNORECASE)

LEVEL_BEGINNER_KW = ('intro', 'basic', 'fundamental', 'beginner', 'start')
LEVEL_ADVANCED_KW = ('advanced', 'expert', 'master', 'deep dive', 'specialized')

def parse_coursera_duration_fast(durations):
    results = []
    for val in durations:
        if pd.isna(val):
            results.append(3.0)
            continue
        s = str(val).strip()
        m_month = RE_MONTH.search(s)
        if m_month:
            results.append(float(m_month.group(1)) * 40.0)
            continue
        m_hour = RE_HOUR.search(s)
        if m_hour:
            results.append(float(m_hour.group(1)))
            continue
        results.append(3.0)
    return results

def infer_coursera_level_fast(levels, titles, descriptions):
    results = []
    for lvl, title, desc in zip(levels, titles, descriptions):
        if pd.notna(lvl) and str(lvl).strip() != "":
            results.append(str(lvl).strip().capitalize())
            continue
        text = f"{title} {desc}".lower()
        if any(w in text for w in LEVEL_BEGINNER_KW):
            results.append('Beginner')
        elif any(w in text for w in LEVEL_ADVANCED_KW):
            results.append('Advanced')
        else:
            results.append('Intermediate')
    return results

def preprocess_coursera(
    input_path: str  = str(RAW_DIR / "Coursera_Raw.csv"),
    output_path: str = str(OUT_DIR / "Coursera_Preprocessed.csv"),
):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(input_path)

    df['Duration_Hours'] = parse_coursera_duration_fast(df['Total_Duration'])

    df['is_rating_imputed'] = df['Average_Rating'].isnull()
    mean_rating = round(df['Average_Rating'].mean(), 2)
    df['Average_Rating'] = df['Average_Rating'].fillna(mean_rating)

    df['Description'] = df['Description'].fillna(df['Title'])

    df['Level_Standardized'] = infer_coursera_level_fast(df['Level'], df['Title'], df['Description'])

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

    df_clean.to_csv(output_path, index=False, encoding='utf-8-sig')
    print(f"Xử lý hoàn tất! Đã lưu {len(df_clean)} bản ghi vào: {output_path}")
    return df_clean

if __name__ == '__main__':
    preprocess_coursera()
