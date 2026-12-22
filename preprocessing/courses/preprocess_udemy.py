import pandas as pd
import numpy as np
import re
from pathlib import Path
from skill_filters import clean_skill_field

BASE_DIR = Path(__file__).parent
RAW_DIR  = BASE_DIR.parent.parent / "data" / "raw" / "udemy"
OUT_DIR  = BASE_DIR.parent.parent / "data" / "processed" / "courses"

RE_HOUR = re.compile(r'(\d+(?:\.\d+)?)\s*hour', re.IGNORECASE)
RE_MIN  = re.compile(r'(\d+(?:\.\d+)?)\s*min', re.IGNORECASE)

ADV_KEYWORDS   = ('master', 'advanced', 'deep dive', 'architect', 'expert')
INTER_KEYWORDS = ('intermediate', 'professional')

def parse_udemy_duration_fast(durations):
    results = []
    for val in durations:
        if pd.isna(val) or str(val).strip() == "":
            results.append(np.nan)
            continue
        s = str(val).strip()
        m_hour = RE_HOUR.search(s)
        m_min  = RE_MIN.search(s)
        total = 0.0
        if m_hour:
            total += float(m_hour.group(1))
        if m_min:
            total += float(m_min.group(1)) / 60.0
        results.append(round(total, 2) if (m_hour or m_min) else np.nan)
    return results

def map_udemy_levels_fast(levels, titles, descriptions):
    results = []
    for lvl, title, desc in zip(levels, titles, descriptions):
        val = str(lvl).strip()
        if 'Intermediate' in val:
            results.append('Intermediate')
            continue
        if 'Expert' in val:
            results.append('Advanced')
            continue
        if 'Beginner' in val:
            results.append('Beginner')
            continue

        text = f"{title} {desc}".lower()
        if any(k in text for k in ADV_KEYWORDS):
            results.append('Advanced')
        elif any(k in text for k in INTER_KEYWORDS):
            results.append('Intermediate')
        else:
            results.append('Beginner')
    return results

def preprocess_udemy(
    input_path: str  = str(RAW_DIR / "Udemy_Raw.csv"),
    output_path: str = str(OUT_DIR / "Udemy_Preprocessed.csv"),
):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(input_path)

    df['Duration_Hours'] = parse_udemy_duration_fast(df['Total_Duration'])
    df['Duration_Hours'] = df['Duration_Hours'].fillna(df['Duration_Hours'].median())

    df['is_rating_imputed'] = df['Average_Rating'].isnull()
    mean_rating = round(df['Average_Rating'].mean(), 2)
    df['Average_Rating'] = df['Average_Rating'].fillna(mean_rating)

    df['Description'] = df['Description'].fillna(df['Title'])

    df['Level_Standardized'] = map_udemy_levels_fast(df['Level'], df['Title'], df['Description'])

    df['Skills'] = df['Output_Skills'].apply(clean_skill_field)

    skills_suffix = np.where(df['Skills'] != "", ". Objectives/Skills: " + df['Skills'], "")
    df['Text_For_NLP'] = df['Title'].astype(str) + ". " + df['Description'].astype(str) + skills_suffix

    selected_cols = [
        'Field', 'Source', 'URL', 'Title', 'Description', 'Language',
        'Level_Standardized', 'Duration_Hours', 'Average_Rating', 'Review_Count',
        'Enrollment_Count', 'Skills', 'Has_Certificate', 'Is_Free_Audit',
        'is_rating_imputed', 'Text_For_NLP'
    ]

    df_clean = df[selected_cols]
    df_clean.to_csv(output_path, index=False, encoding='utf-8-sig')
    print(f"Tiền xử lý Udemy hoàn tất! Đã lưu {len(df_clean)} bản ghi vào: {output_path}")
    return df_clean

if __name__ == '__main__':
    preprocess_udemy()
