import os
import argparse
import pandas as pd
from pathlib import Path
from data_loader import load_config, load_courses_data
from skill_id_generator import SkillIDGenerator
from alias_resolver import MasterSkillRegistry

def main():
    parser = argparse.ArgumentParser(description="Build Master Skill Registry (Giai đoạn 2)")
    parser.add_argument("--config", type=str, default="config.yaml", help="Path to config.yaml")
    parser.add_argument("--courses-data", type=str, default=None, help="Override path to courses CSV")
    parser.add_argument("--output-registry", type=str, default=None, help="Override output registry CSV")
    args = parser.parse_args()

    print("=" * 70)
    print("GIAI ĐOẠN 2: XÂY DỰNG MASTER SKILL REGISTRY (TẦNG 1 & TẦNG 2)")
    print("=" * 70)

    cfg = load_config(args.config)
    paths = cfg["resolved_paths"]

    courses_path = Path(args.courses_data) if args.courses_data else paths["courses_data"]
    triplet_path = paths["train_triplet"]
    output_registry = Path(args.output_registry) if args.output_registry else paths["master_registry"]

    print(f"[*] Input Courses : {courses_path}")
    print(f"[*] Triplet Source: {triplet_path}")
    print(f"[*] Output Registry: {output_registry}")

    # 1. Nạp dữ liệu khóa học
    df = load_courses_data(courses_path)

    # 2. Khởi tạo Registry & Generator
    id_gen = SkillIDGenerator()
    registry = MasterSkillRegistry(id_generator=id_gen)

    # 3. Nạp danh mục từ đồng nghĩa chuẩn từ Triplet Dataset
    if triplet_path.exists():
        registry.seed_from_triplets(triplet_path)

    # 4. Nếu có Registry cũ từ trước, nạp để đảm bảo tính kế thừa
    if output_registry.exists():
        registry.load_existing_registry(output_registry)

    # 5. Duyệt kỹ năng và phân giải thực thể (Tầng 1 Rule + Tầng 2 Alias)
    total_raw_skills = 0
    unique_raw_skills = set()

    print("\n[ĐANG XỬ LÝ] Phân giải kỹ năng qua Tầng 1 (Rule Filter) và Tầng 2 (Alias Match)...")
    for _, row in df.iterrows():
        raw_skills_list = str(row['Clean_Skills']).split(';')
        for s in raw_skills_list:
            s_clean = s.strip()
            if s_clean:
                total_raw_skills += 1
                unique_raw_skills.add(s_clean.lower())
                registry.resolve_skill(s_clean)

    # 6. Xuất duy nhất 1 file: Master Skill Registry
    registry_df = registry.export_to_dataframe()
    output_registry.parent.mkdir(parents=True, exist_ok=True)
    registry_df.to_csv(output_registry, index=False, encoding='utf-8-sig')
    print(f"\n[OK] Đã lưu Master Registry: {output_registry} ({len(registry_df):,} nodes)")

    # 7. Báo cáo thống kê
    v_raw = len(unique_raw_skills)
    v_canonical = len(registry_df)
    dedup_ratio = (1.0 - (v_canonical / v_raw)) * 100.0 if v_raw > 0 else 0.0
    collision_rate = id_gen.get_collision_rate() * 100.0
    total_aliases = sum(len(str(a).split(';')) for a in registry_df['aliases'])
    alias_density = total_aliases / v_canonical if v_canonical > 0 else 0.0

    print("\n" + "=" * 70)
    print("THỐNG KÊ SƠ BỘ GIAI ĐOẠN 2 (TẦNG 1 + TẦNG 2)")
    print("=" * 70)
    print(f"1. Tổng kỹ năng thô duy nhất (|V_raw|)          : {v_raw:,}")
    print(f"2. Quy mô Danh mục sau khử trùng (|V_canonical|)   : {v_canonical:,}")
    print(f"3. Tỷ lệ Khử trùng lặp (Deduplication Ratio)       : {dedup_ratio:.2f}%")
    print(f"4. Tỷ lệ Va chạm định danh (Collision Rate)        : {collision_rate:.4f}% (Mục tiêu: 0.0%)")
    print(f"5. Mật độ Bí danh (Alias Density)                  : {alias_density:.2f} alias/node")
    print("=" * 70)
    print("* LƯU Ý: Phần Tầng 3 (Semantic Cosine >= 0.88) và Giai đoạn 3 (xuất Staging/GraphDB) là của Duy.")

if __name__ == '__main__':
    main()
