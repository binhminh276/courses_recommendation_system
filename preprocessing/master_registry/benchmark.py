class RegistryBenchmark:
    def __init__(self, initial_raw_count: int, collision_count: int, final_registry: dict):
        self.initial_raw_count = initial_raw_count
        self.collision_count = collision_count
        self.final_registry = final_registry

    def print_report(self):
        final_nodes = len(self.final_registry)
        
        dedup_ratio = 1 - (final_nodes / self.initial_raw_count) if self.initial_raw_count > 0 else 0
        dedup_status = "ĐẠT" if dedup_ratio >= 0.60 else "CHƯA ĐẠT"
        
        alias_counts = [len(data['aliases']) for data in self.final_registry.values()]
        alias_density = sum(alias_counts) / final_nodes if final_nodes > 0 else 0
        density_status = "ĐẠT" if 3 <= alias_density <= 15 else "CHƯA ĐẠT"
        
        collision_rate = self.collision_count / self.initial_raw_count if self.initial_raw_count > 0 else 0
        collision_status = "ĐẠT" if collision_rate == 0.0 else "CHƯA ĐẠT"

        print("\n" + "="*60)
        print("          BÁO CÁO BENCHMARK GIAI ĐOẠN 2")
        print("="*60)
        print(f"Tổng kỹ năng thô đầu vào : {self.initial_raw_count:,}")
        print(f"Số canonical nodes chuẩn : {final_nodes:,}")
        print("-" * 60)
        print(f"Tỷ lệ khử trùng lặp      : {dedup_ratio:.2%} -> [{dedup_status}] (Mục tiêu >= 60%)")
        print(f"Mật độ Alias trung bình  : {alias_density:.2f}  -> [{density_status}] (Mục tiêu 3 - 15)")
        print(f"Tỷ lệ đụng độ ID (MD5)   : {collision_rate:.4%} -> [{collision_status}] (Mục tiêu 0.0%)")
        print("="*60 + "\n")