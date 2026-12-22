import os
import sys
import yaml
import argparse
import pandas as pd
from pathlib import Path

def get_project_root() -> Path:
    """Tự động tìm thư mục gốc dự án (chứa Crawl, Embedding, Master_Registry, hoặc .git)."""
    if "PROJECT_ROOT" in os.environ:
        return Path(os.environ["PROJECT_ROOT"]).resolve()

    current_path = Path(__file__).resolve().parent
    for parent in [current_path] + list(current_path.parents):
        if (parent / "Crawl").exists() or (parent / "Embedding").exists() or (parent / "Master_Registry").exists() or (parent / ".git").exists():
            return parent
    return current_path

def resolve_path(kaggle_paths, default_relative: str, project_root: Path) -> Path:
    """Giải quyết đường dẫn: ưu tiên Kaggle nếu chạy trên Kaggle, ngược lại ghép với project_root."""
    if Path("/kaggle").exists():
        if isinstance(kaggle_paths, list):
            for kp in kaggle_paths:
                if Path(kp).exists():
                    return Path(kp)
        return Path("/kaggle/working") / Path(default_relative).name

    return (project_root / default_relative).resolve()

def load_config(config_file="config.yaml"):
    """Nạp file cấu hình từ project root hoặc thư mục Master_Registry."""
    project_root = get_project_root()
    script_dir = Path(__file__).resolve().parent

    candidates = [
        Path(config_file),
        script_dir / config_file,
        project_root / config_file,
        project_root / "Master_Registry" / config_file,
    ]

    config_path = None
    for c in candidates:
        if c.exists():
            config_path = c
            break

    if not config_path:
        raise FileNotFoundError(f"[ERROR] Không tìm thấy file cấu hình {config_file}")

    with open(config_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    rel = cfg.get("relative_paths", {})
    kaggle = cfg.get("kaggle_search_paths", {})

    cfg["resolved_paths"] = {
        "courses_data": resolve_path(kaggle.get("courses", []), rel.get("courses_data", "Crawl/processing/processed/All_Courses_Merged.csv"), project_root),
        "train_triplet": resolve_path(kaggle.get("triplets", []), rel.get("train_triplet", "Embedding/triplet_final.csv"), project_root),
        "master_registry": (project_root / rel.get("master_registry", "Master_Registry/master_skills_registry.csv")).resolve(),
    }
    return cfg

def load_courses_data(csv_path: Path) -> pd.DataFrame:
    """Nạp dữ liệu khóa học, tự nhận diện cột kỹ năng, loại bỏ bản ghi rác."""
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"[ERROR] Không tìm thấy dataset khóa học tại: {csv_path}")

    df = pd.read_csv(csv_path, encoding="utf-8-sig", low_memory=False)
    df.columns = [c.replace('\\_', '_').strip() for c in df.columns]

    skill_col = None
    for cand in ['Clean_Skills', 'Skills', 'skills', 'clean_skills']:
        if cand in df.columns:
            skill_col = cand
            break

    if not skill_col:
        raise ValueError(f"[ERROR] Dataset không chứa cột kỹ năng hợp lệ. Các cột hiện có: {list(df.columns)}")

    if skill_col != 'Clean_Skills':
        df['Clean_Skills'] = df[skill_col]

    df = df.dropna(subset=['Clean_Skills']).copy()
    df = df[df['Clean_Skills'].astype(str).str.strip() != '']

    print(f"[OK] Nạp thành công {len(df):,} khóa học hợp lệ từ {csv_path.name}")
    return df
