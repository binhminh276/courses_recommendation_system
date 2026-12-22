import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
PROC_DIR = DATA_DIR / "processed" / "courses"
COURSE_SPLITS = (
    DATA_DIR / "ner_datasets" / "Courses_Train_NER.csv",
    DATA_DIR / "ner_datasets" / "Courses_Test_NER.csv",
)
RECOMMENDATION_CSV = DATA_DIR / "processed" / "courses" / "official_course_for_recommendation.csv"

STANDARD_COLUMNS = [
    "Course_ID",
    "Platform",
    "Title",
    "Field",
    "Description",
    "Skills",
    "Level",
    "Duration_Hours",
    "Average_Rating",
    "Review_Count",
    "Enrollment_Count",
    "Instructor",
    "Organization",
    "Language",
    "Has_Certificate",
    "Certificate_Type",
    "Is_Free_Audit",
    "Price",
    "URL",
    "is_rating_imputed",
    "Text_For_NLP",
]

COLUMN_ALIASES = {
    "Source": "Platform",
    "Level_Standardized": "Level",
}

FILE_MAP = {
    "Coursera": str(PROC_DIR / "Coursera_Preprocessed.csv"),
    "Udemy":    str(PROC_DIR / "Udemy_Preprocessed.csv"),
    "Cybrary":  str(PROC_DIR / "Cybrary_Preprocessed.csv"),
    "AWS":      str(PROC_DIR / "AWS_Preprocessed.csv"),
    "DataCamp": str(PROC_DIR / "DataCamp_Preprocessed.csv"),
}

def merge_datasets(file_map, output_file="All_Courses_Merged.csv"):
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    dfs = []
    print("=" * 60)
    print("BẮT ĐẦU QUÁ TRÌNH HỢP NHẤT 5 NỀN TẢNG DỮ LIỆU KHÓA HỌC")
    print("=" * 60)

    for platform_name, file_path in file_map.items():
        if not os.path.exists(file_path):
            print(f"[CẢNH BÁO] Không tìm thấy file: {file_path}. Vui lòng kiểm tra lại đường dẫn!")
            continue

        df = pd.read_csv(file_path)
        raw_count = len(df)

        for old_col, new_col in COLUMN_ALIASES.items():
            if old_col in df.columns and new_col not in df.columns:
                df[new_col] = df[old_col]

        if "Platform" not in df.columns or df["Platform"].isnull().all():
            df["Platform"] = platform_name

        if "Certificate_Type" not in df.columns and "Has_Certificate" in df.columns:
            df["Certificate_Type"] = df["Has_Certificate"].apply(
                lambda x: "Certificate of Completion" if bool(x) is True else "None"
            )

        if "Course_ID" not in df.columns or df["Course_ID"].isnull().all():
            df["Course_ID"] = [f"{platform_name.upper()[:3]}_{i+1:05d}" for i in range(len(df))]

        for c in STANDARD_COLUMNS:
            if c not in df.columns:
                df[c] = None

        df = df[STANDARD_COLUMNS]
        print(f"-> Đã nạp {platform_name:10}: {raw_count:>6,} dòng | Khớp đủ {len(df.columns)} cột chuẩn")
        dfs.append(df)

    if not dfs:
        print("[LỖI] Không có dữ liệu nào được nạp thành công.")
        return None

    merged_df = pd.concat(dfs, ignore_index=True)

    total_before = len(merged_df)
    merged_df.drop_duplicates(subset=["Platform", "Title"], inplace=True)
    total_after = len(merged_df)

    if total_before != total_after:
        print(f"\n[INFO] Đã loại bỏ {total_before - total_after} bản ghi trùng lặp (cùng Platform & Title).")

    merged_df.to_csv(output_file, index=False, encoding="utf-8-sig")

    print("\n" + "=" * 60)
    print("HỢP NHẤT DỮ LIỆU THÀNH CÔNG!")
    print(f"- Tên file đầu ra : {output_file}")
    print(f"- Tổng số khóa học: {len(merged_df):,} dòng")
    print(f"- Cấu trúc cột    : {len(merged_df.columns)} cột")
    print("=" * 60)

    print("\nThống kê số lượng bản ghi theo nền tảng:")
    print(merged_df["Platform"].value_counts().to_string())

    return merged_df


def export_recommendation_courses(merged_courses, split_paths, output_path):
    train, test = [
        pd.read_csv(path, dtype=str, keep_default_na=False) for path in split_paths
    ]
    if not train.columns.equals(test.columns) or not {"URL", "Level"}.issubset(train.columns):
        raise ValueError("Tập khóa học Train/Test phải cùng lược đồ và có cột URL, Level.")
    courses = pd.concat([train, test], ignore_index=True)

    urls = courses["URL"].str.strip()
    source_urls = merged_courses["URL"].fillna("").str.strip()
    if (urls.eq("").any() or urls.duplicated().any()
            or source_urls.eq("").any() or source_urls.duplicated().any()):
        raise ValueError("URL để tra cấp độ phải có giá trị và duy nhất trong mỗi bảng.")

    missing_level = courses["Level"].str.strip().eq("")
    level_by_url = pd.Series(merged_courses["Level"].to_numpy(), index=source_urls)
    levels = urls[missing_level].map(level_by_url)
    unresolved = levels.fillna("").str.strip().eq("")
    if unresolved.any():
        raise ValueError(f"Không tìm được Level cho {unresolved.sum():,} URL khóa học.")
    courses.loc[missing_level, "Level"] = levels

    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Keep the previous catalog if validation or writing fails.
    with NamedTemporaryFile(dir=output_path.parent, suffix=".tmp", delete=False) as temp:
        temp_path = Path(temp.name)
    try:
        courses.to_csv(temp_path, index=False, encoding="utf-8-sig", lineterminator="\r\n")
        temp_path.replace(output_path)
    finally:
        temp_path.unlink(missing_ok=True)
    print(f"-> Đã xuất {len(courses):,} khóa học gợi ý, điền Level cho {missing_level.sum():,} dòng.")


if __name__ == "__main__":
    output_file = str(PROC_DIR / "All_Courses_Merged.csv")
    merged_data = merge_datasets(FILE_MAP, output_file=output_file)
    if merged_data is not None and all(path.is_file() for path in COURSE_SPLITS):
        export_recommendation_courses(merged_data, COURSE_SPLITS, RECOMMENDATION_CSV)
    elif merged_data is not None:
        print("[INFO] Chưa đủ hai tập khóa học Train/Test. Bỏ qua xuất danh mục gợi ý.")
