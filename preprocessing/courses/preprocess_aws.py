import pandas as pd
import numpy as np
import re
from pathlib import Path
from skill_filters import clean_skill_field

BASE_DIR = Path(__file__).parent
RAW_DIR  = BASE_DIR.parent.parent / "data" / "raw" / "aws"
OUT_DIR  = BASE_DIR.parent.parent / "data" / "processed" / "courses"

RE_HOUR = re.compile(r'(\d+(?:\.\d+)?)\s*hour', re.IGNORECASE)
RE_MIN  = re.compile(r'(\d+(?:\.\d+)?)\s*minute', re.IGNORECASE)

JUNK_AWS_TOKENS = {
    'amazon web', 'aws software', 'aws tools', 'aws services',
    'amazon elastic', 'cloud', 'aws skill', 'aws well', 'database',
    'aws digital'
}

def restore_aws_titles_fast(titles, descriptions, urls):
    results = []
    for t, desc, u in zip(titles, descriptions, urls):
        if pd.notna(t) and str(t).strip() != "":
            results.append(str(t).strip())
            continue
        desc_str = str(desc).strip()
        first_sent = desc_str.split('.')[0].strip()
        if "is a role-based learning experience" in first_sent:
            results.append(first_sent.replace(" is a role-based learning experience", ""))
            continue
        url_str = str(u).rstrip('/')
        slug = url_str.split('/')[-1]
        results.append(f"AWS Hands-on Lab ({slug})")
    return results

def parse_aws_duration_fast(durations):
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

def prefilter_aws_junk(val):
    if pd.isna(val) or str(val).strip() == "":
        return ""
    tokens = [t.strip() for t in str(val).split(',') if t.strip()]
    kept = [t for t in tokens if t.lower() not in JUNK_AWS_TOKENS]
    return ", ".join(kept)

def preprocess_aws(
    input_path: str  = str(RAW_DIR / "AWS_Raw.csv"),
    output_path: str = str(OUT_DIR / "AWS_Preprocessed.csv"),
):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(input_path)

    df['Title'] = restore_aws_titles_fast(df['Title'], df['Description'], df['URL'])
    df['Description'] = df['Description'].fillna(df['Title'])

    df['Duration_Hours'] = parse_aws_duration_fast(df['Total_Duration'])
    df['Duration_Hours'] = df['Duration_Hours'].fillna(df['Duration_Hours'].median())

    df['Level_Standardized'] = df['Level'].replace({
        'Fundamental': 'Beginner',
        'Intermediate': 'Intermediate',
        'Advanced': 'Advanced'
    }).fillna('Beginner')

    df['is_rating_imputed'] = df['Average_Rating'].isnull()
    mean_rating = round(df['Average_Rating'].mean(), 2)
    df['Average_Rating'] = df['Average_Rating'].fillna(mean_rating)

    df['Skills'] = (
        df['Output_Skills']
        .apply(prefilter_aws_junk)
        .apply(clean_skill_field)
    )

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
    print(f"Tiền xử lý AWS hoàn tất! Đã lưu {len(df_clean)} bản ghi vào: {output_path}")
    return df_clean

if __name__ == '__main__':
    preprocess_aws()
