import re
import unicodedata
from typing import Tuple

TECH_PROTECTION_MAP = {
    "c#": "__c_sharp__",
    "c++": "__c_plus_plus__",
    ".net": "__dot_net__",
    "asp.net": "__asp_dot_net__",
    "node.js": "__node_dot_js__",
    "react.js": "__react_dot_js__",
    "vue.js": "__vue_dot_js__",
    "ci/cd": "__ci_slash_cd__",
    "tcp/ip": "__tcp_slash_ip__",
    "next.js": "__next_dot_js__",
    "nest.js": "__nest_dot_js__",
}

REVERSE_PROTECTION_MAP = {v: k for k, v in TECH_PROTECTION_MAP.items()}

# Điểm 1: List nhận diện Cấp độ (LEVEL)
LEVEL_KEYWORDS = {
    "intern", "internship", "fresher", "junior", "mid", "middle",
    "senior", "lead", "leader", "principal", "expert", "director", "manager",
    "entry", "entry-level", "entry level", "trainee", "associate",
    "thuc tap", "thuc tap sinh", "moi ra truong", "moi tot nghiep",
    "chuyen vien", "truong nhom"
}

VI_PREFIXES = [
    r"^lập trình\s+", r"^ngôn ngữ lập trình\s+", r"^ngôn ngữ\s+",
    r"^kỹ năng\s+", r"^công cụ\s+", r"^phần mềm\s+", r"^hệ quản trị\s+",
    r"^kiến thức về\s+", r"^nền tảng\s+", r"^framework\s+", r"^thực hành\s+",
]

VI_SUFFIXES = [
    r"\s+cơ bản$", r"\s+nâng cao$", r"\s+chuyên sâu$", r"\s+chuyên nghiệp$",
    r"\s+nhập môn$", r"\s+toàn tập$", r"\s+từ con số 0$",
    r"\s+cho người mới( bắt đầu)?$",
]

EN_SUFFIXES = [
    r"\s+programming$", r"\s+development$", r"\s+developer$",
    r"\s+software$", r"\s+framework$", r"\s+technology$",
    r"\s+tools?$", r"\s+skills?$", r"\s+essentials?$", r"\s+basics?$",
    r"\s+course$", r"\s+training$",
]

def remove_accents(text: str) -> str:
    text = unicodedata.normalize('NFD', str(text))
    text = re.sub(r'[\u0300-\u036f]', '', text)
    return text.replace('đ', 'd').replace('Đ', 'D')

def extract_context(raw_skill: str, canonical_key: str) -> str:
    """
    Điểm 4 (Context Keywords cho từ ngắn):
    Nếu len(canonical_key) <= 2 (như C, R, Go), đối chiếu lại chuỗi raw_skill gốc ban đầu,
    cắt lấy 1-2 từ đứng trước và sau nó để ghép thành chuỗi context_keywords.
    """
    if not raw_skill or not canonical_key or len(canonical_key) > 2:
        return ""

    raw_clean = remove_accents(str(raw_skill).lower())
    tokens = re.findall(r'[\w\+\#\.]+', raw_clean)
    if not tokens:
        return ""

    target = canonical_key.lower()
    target_idx = -1
    for idx, tok in enumerate(tokens):
        if tok == target:
            target_idx = idx
            break

    if target_idx == -1:
        for idx, tok in enumerate(tokens):
            if target in tok:
                target_idx = idx
                break

    if target_idx == -1:
        context_tokens = [tok for tok in tokens if tok != target][:4]
        return " ".join(context_tokens).strip()

    start_idx = max(0, target_idx - 2)
    end_idx = min(len(tokens), target_idx + 3)

    surrounding_tokens = [
        tokens[i] for i in range(start_idx, end_idx) if i != target_idx
    ]

    return " ".join(surrounding_tokens).strip()

def clean_to_canonical_key(raw_skill: str) -> Tuple[str, str]:
    """
    Quy tắc chuẩn hóa Tầng 1 (Bilingual Rule Filter).
    Điểm 1 (Tách SKILL và LEVEL):
    Hàm trả về Tuple (canonical_key, entity_type) thay vì chỉ trả chuỗi.
    """
    if not raw_skill or not isinstance(raw_skill, str):
        return "", "SKILL"

    raw_lower = raw_skill.strip().lower()
    raw_no_accents = remove_accents(raw_lower)

    # 1. Bảo vệ ký hiệu công nghệ đặc thù
    s = raw_lower
    for tech, placeholder in TECH_PROTECTION_MAP.items():
        pattern = r'\b' + re.escape(tech) + r'\b' if not tech.startswith('.') else re.escape(tech)
        s = re.sub(pattern, placeholder, s)

    # 2. Xóa ngoặc giải thích
    s = re.sub(r'\s*\([^)]*\)', '', s)

    # 3. Cắt gọt số phiên bản (ví dụ v3.x, 3.10)
    s = re.sub(r'\b(v?\d+(\.\d+)*x?)\b', '', s)

    # 4. Khử tiền tố tiếng Việt
    for prefix in VI_PREFIXES:
        s = re.sub(prefix, '', s, flags=re.IGNORECASE)

    # 5. Khử hậu tố tiếng Việt
    for suffix in VI_SUFFIXES:
        s = re.sub(suffix, '', s, flags=re.IGNORECASE)

    # 6. Khử hậu tố tiếng Anh
    for suffix in EN_SUFFIXES:
        s = re.sub(suffix, '', s, flags=re.IGNORECASE)

    # 7. Khử dấu tiếng Việt
    s = remove_accents(s)

    # 8. Khôi phục ký hiệu công nghệ
    for placeholder, original in REVERSE_PROTECTION_MAP.items():
        s = s.replace(placeholder, original)

    # 9. Dọn dẹp ký tự rác và khoảng trắng
    s = re.sub(r'[^\w\s\+\#\.\/\-]', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()

    # Nhận diện entity_type (Điểm 1: SKILL vs LEVEL)
    entity_type = "SKILL"
    if s in LEVEL_KEYWORDS or raw_no_accents in LEVEL_KEYWORDS:
        entity_type = "LEVEL"
    else:
        for l_kw in LEVEL_KEYWORDS:
            if s == l_kw:
                entity_type = "LEVEL"
                break

    return s, entity_type
