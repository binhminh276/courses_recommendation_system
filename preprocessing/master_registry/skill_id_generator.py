import hashlib

class SkillIDGenerator:
    def __init__(self):
        self.id_to_key = {}
        self.collisions = []

    def generate_id(self, canonical_key: str) -> str:
        """
        Sinh ID theo chuan: skill_id = 'sk_' + MD5(canonical_key)[:10]
        """
        canonical_key = str(canonical_key).strip().lower()
        if not canonical_key:
            return "sk_unknown"

        hash_digest = hashlib.md5(canonical_key.encode('utf-8')).hexdigest()[:10]
        skill_id = f"sk_{hash_digest}"

        if skill_id in self.id_to_key:
            existing_key = self.id_to_key[skill_id]
            if existing_key != canonical_key:
                self.collisions.append((canonical_key, existing_key, skill_id))
                print(f"[CẢNH BÁO VA CHẠM] '{canonical_key}' và '{existing_key}' cùng ra {skill_id}")
        else:
            self.id_to_key[skill_id] = canonical_key

        return skill_id

    def get_collision_rate(self) -> float:
        total = len(self.id_to_key) + len(self.collisions)
        if total == 0:
            return 0.0
        return len(self.collisions) / total
