import os
import re
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import pandas as pd

from skill_filters import (
    ENGLISH_STOPWORDS,
    GENERIC_CONTENT_WORDS,
    is_sentence_like,
)

try:
    from rapidfuzz import process, fuzz
    HAS_RAPIDFUZZ = True
except ImportError:
    HAS_RAPIDFUZZ = False

BASE_SKILL_DICT = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "PHP", "Ruby", "Go", "Golang",
    "Swift", "Kotlin", "Scala", "R", "Dart", "Rust", "HTML", "CSS", "SQL", "NoSQL",
    "React", "ReactJS", "React Native", "Vue", "VueJS", "Angular", "Node.js", "NodeJS", "Next.js",
    "NestJS", "Django", "Flask", "FastAPI", "Spring Boot", "Spring", "Laravel", ".NET", "ASP.NET",
    "jQuery", "Bootstrap", "Tailwind", "Flutter", "Android", "iOS", "Xamarin", "SwiftUI",
    "Docker", "Kubernetes", "Jenkins", "CI/CD", "Git", "GitHub", "GitLab", "AWS", "Azure",
    "Google Cloud", "GCP", "Terraform", "Ansible", "Linux", "Unix", "Bash", "Nginx",
    "MySQL", "PostgreSQL", "MongoDB", "Redis", "Elasticsearch", "Oracle", "SQL Server",
    "Cassandra", "DynamoDB", "Firebase", "Machine Learning", "Deep Learning", "Artificial Intelligence",
    "Natural Language Processing", "NLP", "Computer Vision", "TensorFlow", "PyTorch", "Keras",
    "Scikit-learn", "Pandas", "NumPy", "Data Pipeline", "Apache Spark", "Spark", "Kafka", "Hadoop",
    "Airflow", "ETL", "Data Warehouse", "Data Lake", "BigQuery", "Snowflake", "Tableau", "Power BI",
    "Business Analysis", "Business Intelligence", "Data Analysis", "Data Analytics",
    "Penetration Testing", "Pentest", "Cybersecurity", "Security", "Firewall", "SOC", "SIEM",
    "OWASP", "VAPT", "Ethical Hacking", "Agile", "Scrum", "Selenium", "JUnit", "Postman",
    "RESTful API", "GraphQL", "Microservices", "gRPC", "WebSocket", "OOP", "Design Patterns",
    "EC2", "S3", "IAM", "VPC", "EKS", "Lambda", "Redshift", "Athena", "CloudWatch", "CloudFront"
]

LEVEL_WORDS = {
    "beginner", "intermediate", "advanced", "fundamental", "expert",
    "fresher", "junior", "senior", "entry-level", "entry"
}
UNIT_WORDS = {"hours", "hour", "months", "month", "weeks", "week", "years", "year", "tháng", "năm"}
RANGE_CONNECTORS = {"-", "–", "—", "to", "+"}

FUZZY_THRESHOLD = 88

def tokenize_tech_sentence(sentence):
    pattern = r'C\+\+|C\#|\.NET|[A-Za-z0-9]+(?:[\-\./][A-Za-z0-9]+)*|\d+\+?|[^\s\w]'
    return re.findall(pattern, sentence)

def split_course_sentences(text, min_words=3, max_words=100):
    if not isinstance(text, str):
        return []
    text = re.sub(r'[\r\n;•\*\-]+', '. ', text)
    parts = re.split(r'\.\s+', text)
    return [p.strip(' .;,') for p in parts if min_words <= len(p.split()) <= max_words]

def load_master_skill_vocab(job_posting_skills_path: str = None) -> set:
    vocab = {s.lower() for s in BASE_SKILL_DICT}
    if job_posting_skills_path and os.path.exists(job_posting_skills_path):
        df = pd.read_csv(job_posting_skills_path)
        col = 'Extracted_Skills' if 'Extracted_Skills' in df.columns else None
        if col:
            for val in df[col].dropna():
                for s in str(val).split(';'):
                    s = s.strip()
                    if s:
                        vocab.add(s.lower())
        print(f"-> Đã nạp {len(vocab):,} skill từ master vocabulary "
              f"(BASE_SKILL_DICT + job posting).")
    else:
        print(f"-> CHƯA có file job posting skill -> chỉ dùng "
              f"BASE_SKILL_DICT ({len(vocab)} skill) làm whitelist. "
              f"Khuyến nghị bổ sung job_posting_skills_path khi có dữ liệu.")
    return vocab

def is_valid_against_vocab(candidate: str, vocab: set,
                            fuzzy_threshold: int = FUZZY_THRESHOLD) -> bool:
    low = candidate.lower()
    if low in vocab:
        return True
    if HAS_RAPIDFUZZ and vocab:
        match, score, _ = process.extractOne(low, vocab, scorer=fuzz.token_sort_ratio)
        return score >= fuzzy_threshold
    return False

def build_clean_skill_index(preprocessed_files, master_vocab: set):
    curated = set(BASE_SKILL_DICT)

    for f in preprocessed_files:
        if not os.path.exists(f):
            continue
        df = pd.read_csv(f)
        if 'Skills' not in df.columns:
            print(f"CẢNH BÁO: {f} không có cột 'Skills' (có thể chưa chạy "
                  f"lại bản preprocessing đã vá) -> bỏ qua file này.")
            continue

        for val in df['Skills'].dropna():
            for s in str(val).split(';'):
                s_clean = re.sub(r'\(.*?\)', '', s).strip()
                if not s_clean:
                    continue
                words = s_clean.split()

                if not (1 <= len(words) <= 4):
                    continue
                if is_sentence_like(s_clean):
                    continue
                if not any(p in s_clean for p in
                           ['.', '!', '?', '|', ':', 'http', 'www', '/', '\\']):
                    if is_valid_against_vocab(s_clean, master_vocab):
                        curated.add(s_clean)

    prefix_dict = defaultdict(list)
    for skill in curated:
        parts = tokenize_tech_sentence(skill)
        if parts:
            first_tok = parts[0].lower()
            if first_tok not in ENGLISH_STOPWORDS and not re.match(r'^[^\w\s]+$', first_tok):
                prefix_dict[first_tok].append(parts)

    for k in prefix_dict:
        prefix_dict[k].sort(key=lambda x: -len(x))

    return prefix_dict

def label_tokens_robust(tokens, prefix_skill_dict):
    n = len(tokens)
    tags = ["O"] * n
    tokens_lower = [t.lower() for t in tokens]

    CASE_SENSITIVE_SKILLS = {"Go", "R", "C", "C++", "C#", "F#"}

    i = 0
    while i < n:
        if re.match(r"^\d+$", tokens[i]):
            j = i
            while j + 1 < n and (re.match(r"^\d+$", tokens[j+1]) or tokens_lower[j+1] in RANGE_CONNECTORS):
                j += 1
            if j + 1 < n and tokens_lower[j+1] in UNIT_WORDS:
                for k in range(i, j + 2):
                    tags[k] = "B-LEVEL" if k == i else "I-LEVEL"
                i = j + 2
                continue

        if tokens_lower[i] in LEVEL_WORDS:
            tags[i] = "B-LEVEL"
            if i + 1 < n and tokens_lower[i+1] in {"guide", "level", "course"}:
                tags[i+1] = "I-LEVEL"
                i += 2
                continue
            i += 1
            continue
        i += 1

    i = 0
    while i < n:
        if tags[i] != "O":
            i += 1
            continue

        tok_str = tokens[i]
        tok_low = tokens_lower[i]

        if re.match(r'^[^\w\s]+$', tok_str) or tok_low in ENGLISH_STOPWORDS:
            i += 1
            continue

        matched = False
        if tok_low in prefix_skill_dict:
            candidates = prefix_skill_dict[tok_low]
            for skill_parts in candidates:
                L = len(skill_parts)
                if i + L > n:
                    continue

                window_norm = [w.lower() for w in tokens[i:i + L]]
                skill_norm = [p.lower() for p in skill_parts]

                if window_norm == skill_norm and all(t == "O" for t in tags[i:i + L]):
                    original_skill_str = " ".join(skill_parts)
                    if original_skill_str in CASE_SENSITIVE_SKILLS:
                        window_original = tokens[i:i + L]
                        if window_original != skill_parts:
                            continue

                    tags[i] = "B-SKILL"
                    for k in range(1, L):
                        if re.match(r'^[^\w\s]+$', tokens[i + k]):
                            tags[i + k] = "O"
                        else:
                            tags[i + k] = "I-SKILL"
                    i += L
                    matched = True
                    break

        if not matched:
            i += 1

    for idx in range(n):
        if re.match(r'^[^\w\s]+$', tokens[idx]):
            if tokens[idx] not in {"C++", "C#"}:
                tags[idx] = "O"

    return list(zip(tokens, tags))

def process_chunk(chunk_data, prefix_dict):
    records = []
    for doc_id, text in chunk_data:
        sentences = split_course_sentences(str(text))
        for sent_id, sent in enumerate(sentences, start=1):
            tokens = tokenize_tech_sentence(sent)
            if not tokens:
                continue
            labeled_pairs = label_tokens_robust(tokens, prefix_dict)
            for tok, tag in labeled_pairs:
                records.append((doc_id, "course", sent_id, tok, tag))
    return records

def audit_labeled_output(df_output: pd.DataFrame, top_n: int = 50):
    tagged = df_output[df_output['tag'].isin(['B-SKILL', 'I-SKILL'])]
    ratio = len(tagged) / len(df_output) * 100 if len(df_output) else 0
    print(f"\n[AUDIT] Tỉ lệ token bị gắn SKILL trên tổng: {ratio:.2f}%")
    if ratio > 20:
        print("[AUDIT] CẢNH BÁO: tỉ lệ >20% -> khả năng cao vẫn còn over-tagging, "
              "nên soát thủ công trước khi dùng để train.")
    freq = tagged['token'].str.lower().value_counts()
    print(f"\n[AUDIT] Top {top_n} token bị gắn SKILL nhiều nhất (soát thủ công):")
    print(freq.head(top_n))

if __name__ == "__main__":
    start_total = time.time()
    SCRIPT_DIR  = Path(os.path.abspath(__file__)).parent
    PROC_DIR    = SCRIPT_DIR.parent.parent / "data" / "processed" / "courses"
    LABEL_DIR   = SCRIPT_DIR.parent.parent / "data" / "labeled"
    LABEL_DIR.mkdir(parents=True, exist_ok=True)

    target_files = [
        str(PROC_DIR / "AWS_Preprocessed.csv"),
        str(PROC_DIR / "Coursera_Preprocessed.csv"),
        str(PROC_DIR / "DataCamp_Preprocessed.csv"),
        str(PROC_DIR / "Cybrary_Preprocessed.csv"),
        str(PROC_DIR / "Udemy_Preprocessed.csv"),
    ]

    JOB_POSTING_SKILLS_PATH = str(PROC_DIR / "Job_Posting_Skills.csv")

    print("1. Đang nạp master skill vocabulary (whitelist)...")
    master_vocab = load_master_skill_vocab(JOB_POSTING_SKILLS_PATH)

    print("2. Đang xây dựng bộ chỉ mục kỹ năng sạch (whitelist-based)...")
    prefix_dict = build_clean_skill_index(target_files, master_vocab)
    total_indexed = sum(len(v) for v in prefix_dict.values())
    print(f"-> Đã chỉ mục {total_indexed:,} kỹ năng chuẩn.")

    print("3. Đang đọc và chuẩn bị dữ liệu...")
    items_to_process = []
    for file_path in target_files:
        if not os.path.exists(file_path):
            continue
        df = pd.read_csv(file_path)
        src = df['Source'].iloc[0] if 'Source' in df.columns else "course"
        src_clean = re.sub(r'\s+', '_', str(src).strip().lower())

        for row in df.itertuples(index=True, name="Row"):
            doc_id = f"CRS_{src_clean}_{row.Index:05d}"
            nlp_text = getattr(row, 'Text_For_NLP', None)
            if not nlp_text or str(nlp_text) == 'nan':
                title = getattr(row, 'Title', '')
                desc  = getattr(row, 'Description', '')
                nlp_text = f"{title}. {desc}"
            items_to_process.append((doc_id, nlp_text))

    print(f"-> Tổng số khóa học cần gán nhãn: {len(items_to_process):,}")

    num_workers = max(1, os.cpu_count() - 1)
    chunk_size  = max(1, (len(items_to_process) + num_workers - 1) // num_workers)
    chunks = [items_to_process[i:i + chunk_size] for i in range(0, len(items_to_process), chunk_size)]

    print(f"4. Bắt đầu gán nhãn song song với {num_workers} tiến trình...")
    all_records = []
    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        futures = [executor.submit(process_chunk, chunk, prefix_dict) for chunk in chunks]
        for f in futures:
            all_records.extend(f.result())

    print("5. Đang xuất file kết quả chuẩn 5 cột...")
    df_output  = pd.DataFrame(all_records, columns=["doc_id", "doc_type", "sentence_id", "token", "tag"])
    output_path = str(LABEL_DIR / "course_labeled.csv")
    df_output.to_csv(output_path, index=False, encoding="utf-8-sig")

    audit_labeled_output(df_output)

    elapsed = time.time() - start_total
    print("\n" + "=" * 50)
    print(f"HOÀN THÀNH TOÀN BỘ TIẾN TRÌNH TRONG: {elapsed:.2f} giây ({elapsed/60:.2f} phút)")
    print(f"- File xuất: {output_path}")
    print(f"- Tổng số token: {len(df_output):,}")
    print("\nPhân bổ hệ thống nhãn:")
    print(df_output['tag'].value_counts())
    print("=" * 50)
