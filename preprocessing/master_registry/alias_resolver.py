import pandas as pd
from pathlib import Path
from bilingual_normalizer import clean_to_canonical_key, extract_context
from skill_id_generator import SkillIDGenerator

class MasterSkillRegistry:
    def __init__(self, id_generator=None):
        self.id_gen = id_generator or SkillIDGenerator()
        # registry: skill_id -> {
        #   'name': str,
        #   'entity_type': 'SKILL' | 'LEVEL',
        #   'context_keywords': str,
        #   'aliases': set[str]
        # }
        self.registry = {}
        self.alias_lookup = {}   # clean_alias -> skill_id

    def seed_from_triplets(self, triplet_csv_path):
        """
        Nạp các cặp từ đồng nghĩa chuẩn (sim = 1.0) từ tập triplet vào Registry
        để Tầng 2 có thể khử trùng lặp ngay các từ đồng nghĩa và song ngữ đã biết.
        """
        p = Path(triplet_csv_path)
        if not p.exists():
            return
        try:
            df = pd.read_csv(p, encoding="utf-8-sig")
            if 'sim_anchor_positive' in df.columns and 'anchor' in df.columns and 'positive' in df.columns:
                pos_pairs = df[df['sim_anchor_positive'] == 1.0][['anchor', 'positive']].drop_duplicates()
                for _, row in pos_pairs.iterrows():
                    a, type_a = clean_to_canonical_key(str(row['anchor']))
                    pos, type_pos = clean_to_canonical_key(str(row['positive']))
                    raw_a = str(row['anchor']).strip().lower()
                    raw_pos = str(row['positive']).strip().lower()
                    if not a or not pos:
                        continue

                    id_a = self.alias_lookup.get(a)
                    id_p = self.alias_lookup.get(pos)

                    if id_a and id_p:
                        if id_a != id_p:
                            for alias in self.registry[id_p]['aliases']:
                                clean_alias, _ = clean_to_canonical_key(alias)
                                self.alias_lookup[clean_alias] = id_a
                                self.registry[id_a]['aliases'].add(alias.lower())
                            del self.registry[id_p]
                    elif id_a:
                        self.alias_lookup[pos] = id_a
                        self.registry[id_a]['aliases'].add(raw_pos)
                    elif id_p:
                        self.alias_lookup[a] = id_p
                        self.registry[id_p]['aliases'].add(raw_a)
                    else:
                        new_id = self.id_gen.generate_id(a)
                        ctx = extract_context(raw_a, a) if len(a) <= 2 else ""
                        self.registry[new_id] = {
                            'name': a,
                            'entity_type': type_a,
                            'context_keywords': ctx,
                            'aliases': {a.lower(), pos.lower(), raw_a, raw_pos}
                        }
                        self.alias_lookup[a] = new_id
                        self.alias_lookup[pos] = new_id

                print(f"[OK] Đã nạp thành công {len(pos_pairs):,} cặp từ đồng nghĩa chuẩn từ {p.name}")
        except Exception as e:
            print(f"[WARN] Không thể nạp triplet seeding: {e}")

    def load_existing_registry(self, registry_csv_path):
        """Nạp Registry từ lần chạy trước nếu có (kế thừa và chạy lặp)."""
        p = Path(registry_csv_path)
        if not p.exists():
            return
        try:
            df = pd.read_csv(p, encoding="utf-8-sig")
            for _, row in df.iterrows():
                s_id = str(row['id']).strip()
                name = str(row['name']).strip()
                entity_type = str(row.get('entity_type', 'SKILL')).strip()
                ctx = str(row.get('context_keywords', '')).strip()
                if ctx == 'nan':
                    ctx = ''
                aliases_str = str(row.get('aliases', ''))

                alias_set = set([name.lower()])
                if aliases_str and aliases_str != 'nan':
                    for a in aliases_str.split(';'):
                        clean_a = a.strip().lower()
                        if clean_a:
                            alias_set.add(clean_a)

                self.registry[s_id] = {
                    'name': name,
                    'entity_type': entity_type,
                    'context_keywords': ctx,
                    'aliases': alias_set
                }
                for a in alias_set:
                    clean_a, _ = clean_to_canonical_key(a)
                    if clean_a:
                        self.alias_lookup[clean_a] = s_id
            print(f"[OK] Đã nạp {len(self.registry):,} node từ Registry cũ ({p.name})")
        except Exception as e:
            print(f"[WARN] Lỗi khi nạp registry cũ: {e}")

    def resolve_skill(self, raw_skill: str) -> str:
        raw_skill_str = str(raw_skill).strip()
        if not raw_skill_str:
            return None

        # 1. TẦNG 1: Bilingual Normalizer (Điểm 1: Trả về Tuple (canonical_key, entity_type))
        canonical_key, entity_type = clean_to_canonical_key(raw_skill_str)
        if not canonical_key:
            return None

        # Điểm 4: Extract context cho từ ngắn <= 2 ký tự (như C, R, Go)
        context_keywords = ""
        if len(canonical_key) <= 2:
            context_keywords = extract_context(raw_skill_str, canonical_key)

        # 2. TẦNG 2: Alias Exact Match
        if canonical_key in self.alias_lookup:
            s_id = self.alias_lookup[canonical_key]
            # Điểm 2: Ép .lower() cho alias
            self.registry[s_id]['aliases'].add(raw_skill_str.lower())
            # Nếu node chưa có context_keywords mà lần này trích xuất được thì bổ sung
            if context_keywords and not self.registry[s_id].get('context_keywords'):
                self.registry[s_id]['context_keywords'] = context_keywords
            return s_id

        # -------------------------------------------------------------------------
        # [VỊ TRÍ DÀNH CHO QUANG DUY: CẮM TẦNG 3 - SEMANTIC EMBEDDING RESOLUTION]
        # -------------------------------------------------------------------------
        # Duy tích hợp Điểm 4 vào Tầng 3 Embedding:
        # Thay vì chỉ đưa canonical_key vào hàm encode(), ghép chúng lại:
        #   query_text = canonical_key + (" " + context_keywords if context_keywords else "")
        #   v = self.embedding_store.encode(query_text)
        # Việc này giúp Vector của "C" (lập trình c), "R", "Go" không bị nhiễu.
        # Nếu max_cosine_sim >= 0.88:
        #     self.alias_lookup[canonical_key] = best_match_id
        #     self.registry[best_match_id]['aliases'].add(raw_skill_str.lower())
        #     return best_match_id
        # -------------------------------------------------------------------------

        # 3. TẠO NODE MỚI (Deterministic ID MD5 của An)
        new_id = self.id_gen.generate_id(canonical_key)
        self.registry[new_id] = {
            'name': canonical_key,
            'entity_type': entity_type,
            'context_keywords': context_keywords,
            'aliases': {canonical_key.lower(), raw_skill_str.lower()}
        }
        self.alias_lookup[canonical_key] = new_id
        return new_id

    def export_to_dataframe(self) -> pd.DataFrame:
        """
        Điểm 2: Ép .lower() và dùng set() trên mảng alias trước khi xuất CSV để giảm dung lượng.
        Schema xuất ra: id, name, entity_type, context_keywords, aliases.
        """
        rows = []
        for s_id, data in self.registry.items():
            # Điểm 2: Khử trùng lặp alias với set() và ép .lower()
            cleaned_aliases = sorted(list({
                str(a).strip().lower()
                for a in data.get('aliases', set())
                if str(a).strip()
            }))
            aliases_joined = "; ".join(cleaned_aliases)

            rows.append({
                'id': s_id,
                'name': data['name'],
                'entity_type': data.get('entity_type', 'SKILL'),
                'context_keywords': data.get('context_keywords', ''),
                'aliases': aliases_joined
            })
        return pd.DataFrame(rows)
