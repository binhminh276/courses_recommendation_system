"""Script tạo file generate_triplets.ipynb"""
import json

cells = []

def md_cell(source):
    cells.append({
        "cell_type": "markdown",
        "metadata": {},
        "source": [source]
    })

def code_cell(source_lines):
    cells.append({
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source_lines
    })

# =========================================================
# HEADER
# =========================================================
md_cell("""# Sinh Triplet Dataset voi Soft Similarity Score (0-1)

## Muc tieu
Nhan cac file candidates tu ban (positive + hard_negative) va sinh ra bo Triplet:
```
(anchor, positive, negative, sim_anchor_positive, sim_anchor_negative, negative_type, entity_type)
```
voi similarity score lien tuc 0-1 de phu hop voi CoSENT/STS-style training.

## Thang diem
| Quan he | Score |
|---------|-------|
| SKILL cung cluster (thay the duoc) | 0.75-0.95 (theo context_similarity) |
| SKILL cung he sinh thai, khac domain | 0.65 |
| SKILL bo sung nhau trong JD (hard_neg, lift cao) | 0.10-0.35 |
| SKILL/LEVEL hoan toan khac | 0.0 |
| LEVEL cung gia tri | 1.0 |
| LEVEL khac rank_distance=1 (hard) | 0.3 |
| LEVEL khac rank_distance>=4 (easy) | 0.0 |
""")

# =========================================================
# CELL 0: Import
# =========================================================
code_cell([
    "# CELL 0: Import thu vien\n",
    "import pandas as pd\n",
    "import numpy as np\n",
    "import random\n",
    "from pathlib import Path\n",
    "\n",
    "random.seed(42)\n",
    "np.random.seed(42)\n",
    "\n",
    "BASE_DIR = Path('.')\n",
    "SKILL_DIR = BASE_DIR / 'SKILL'\n",
    "LEVEL_DIR = BASE_DIR / 'LEVEL'\n",
    "\n",
    "print('Thu vien san sang.')\n",
])

# =========================================================
# PART A
# =========================================================
md_cell("---\n# PHAN A - SKILL TRIPLET")

# CELL A1: SKILL_CATEGORY mapping
code_cell([
    "# CELL A1: Dinh nghia SKILL_CATEGORY mapping\n",
    "# (tu tao vi chua co SKILL_DICTIONARY chinh thuc)\n",
    "# TODO: Cap nhat them skill vao dung category neu thieu\n",
    "\n",
    "SKILL_CATEGORY = {\n",
    "    # CLOUD\n",
    "    'aws': 'cloud', 'gcp': 'cloud', 'azure': 'cloud',\n",
    "    'ec2': 'cloud', 's3': 'cloud', 'lambda': 'cloud',\n",
    "    'cloudwatch': 'cloud', 'iam': 'cloud', 'eks': 'cloud',\n",
    "    'aks': 'cloud', 'gke': 'cloud', 'cloud run': 'cloud',\n",
    "    'elasticache': 'cloud', 'fargate': 'cloud', 'sqs': 'cloud',\n",
    "    'sns': 'cloud', 'kinesis': 'cloud', 'dynamodb': 'cloud',\n",
    "    'athena': 'cloud', 'glue': 'cloud', 'emr': 'cloud',\n",
    "    'redshift': 'cloud', 'bigquery': 'cloud',\n",
    "    'arm templates': 'cloud', 'bicep': 'cloud', 'lambdas': 'cloud',\n",
    "    # DATABASE\n",
    "    'mongodb': 'database', 'postgresql': 'database',\n",
    "    'mysql': 'database', 'redis': 'database',\n",
    "    'elasticsearch': 'database', 'cassandra': 'database',\n",
    "    'neo4j': 'database', 'oracle': 'database',\n",
    "    'sql server': 'database', 'sqlite': 'database',\n",
    "    'cockroachdb': 'database', 'mariadb': 'database',\n",
    "    'influxdb': 'database', 'firestore': 'database',\n",
    "    'firebase': 'database', 'supabase': 'database',\n",
    "    'data lakes': 'database', 'data warehouses': 'database',\n",
    "    # BACKEND\n",
    "    'nodejs': 'backend', 'node.js': 'backend',\n",
    "    'django': 'backend', 'fastapi': 'backend',\n",
    "    'flask': 'backend', 'spring': 'backend',\n",
    "    'spring boot': 'backend', 'express': 'backend',\n",
    "    'nestjs': 'backend', 'laravel': 'backend',\n",
    "    'rails': 'backend', 'asp.net': 'backend',\n",
    "    '.net': 'backend', 'net core': 'backend',\n",
    "    'entity framework': 'backend', 'actix': 'backend',\n",
    "    'grpc': 'backend', 'graphql': 'backend',\n",
    "    'rest apis': 'backend', 'rest api': 'backend',\n",
    "    'rabbitmq': 'backend', 'kafka': 'backend', 'celery': 'backend',\n",
    "    # FRONTEND\n",
    "    'react': 'frontend', 'reactjs': 'frontend',\n",
    "    'vue': 'frontend', 'angular': 'frontend',\n",
    "    'svelte': 'frontend', 'nextjs': 'frontend',\n",
    "    'html': 'frontend', 'css': 'frontend',\n",
    "    'scss': 'frontend', 'tailwind': 'frontend',\n",
    "    'bootstrap': 'frontend', 'redux': 'frontend',\n",
    "    'ui': 'frontend', 'user interface': 'frontend',\n",
    "    # LANGUAGE\n",
    "    'python': 'language', 'java': 'language',\n",
    "    'go': 'language', 'golang': 'language',\n",
    "    'rust': 'language', 'javascript': 'language',\n",
    "    'typescript': 'language', 'c#': 'language',\n",
    "    'ruby': 'language', 'php': 'language',\n",
    "    'swift': 'language', 'kotlin': 'language',\n",
    "    'scala': 'language', 'dart': 'language',\n",
    "    'shell': 'language', 'bash': 'language',\n",
    "    # DEVOPS\n",
    "    'docker': 'devops', 'kubernetes': 'devops',\n",
    "    'terraform': 'devops', 'ansible': 'devops',\n",
    "    'jenkins': 'devops', 'github actions': 'devops',\n",
    "    'gitlab ci': 'devops', 'circleci': 'devops',\n",
    "    'prometheus': 'devops', 'grafana': 'devops',\n",
    "    'kibana': 'devops', 'logstash': 'devops',\n",
    "    'nginx': 'devops', 'helm': 'devops',\n",
    "    'argocd': 'devops', 'linux': 'devops',\n",
    "    # SECURITY\n",
    "    'oauth2': 'security', 'jwt': 'security',\n",
    "    'saml': 'security', 'openid': 'security',\n",
    "    # DATA / ML\n",
    "    'tensorflow': 'ml', 'pytorch': 'ml',\n",
    "    'scikit-learn': 'ml', 'keras': 'ml',\n",
    "    'pandas': 'ml', 'numpy': 'ml',\n",
    "    'spark': 'data', 'hadoop': 'data',\n",
    "    'airflow': 'data', 'dbt': 'data',\n",
    "    'data pipeline': 'data', 'etl': 'data',\n",
    "    # MOBILE\n",
    "    'flutter': 'mobile', 'react native': 'mobile',\n",
    "    'android': 'mobile', 'ios': 'mobile',\n",
    "    # TOOLS\n",
    "    'git': 'tool', 'github': 'tool', 'jira': 'tool',\n",
    "    'confluence': 'tool', 'postman': 'tool',\n",
    "    'swagger': 'tool', 'agile': 'tool',\n",
    "    'scrum': 'tool', 'json': 'tool',\n",
    "}\n",
    "\n",
    "ACRONYM_MAP = {\n",
    "    'ui': 'user interface',\n",
    "    'js': 'javascript',\n",
    "    'ts': 'typescript',\n",
    "    'k8s': 'kubernetes',\n",
    "}\n",
    "\n",
    "def normalize_skill(s):\n",
    "    s = str(s).strip().lower()\n",
    "    return ACRONYM_MAP.get(s, s)\n",
    "\n",
    "def get_category(skill):\n",
    "    return SKILL_CATEGORY.get(normalize_skill(skill), 'unknown')\n",
    "\n",
    "print(f'Category mapping san sang. Tong so skill da map: {len(SKILL_CATEGORY)}')\n",
])

# CELL A2: Load SKILL data
code_cell([
    "# CELL A2: Load du lieu SKILL\n",
    "pos_df = pd.read_csv(SKILL_DIR / 'positive_candidates.csv')\n",
    "neg_df = pd.read_csv(SKILL_DIR / 'hard_negative_candidates.csv')\n",
    "cluster_df = pd.read_csv(SKILL_DIR / 'skill_clusters.csv')\n",
    "\n",
    "for df in [pos_df, neg_df, cluster_df]:\n",
    "    if 'skill_1' in df.columns:\n",
    "        df['skill_1'] = df['skill_1'].apply(normalize_skill)\n",
    "    if 'skill_2' in df.columns:\n",
    "        df['skill_2'] = df['skill_2'].apply(normalize_skill)\n",
    "    if 'skill' in df.columns:\n",
    "        df['skill'] = df['skill'].apply(normalize_skill)\n",
    "\n",
    "skill_to_cluster = dict(zip(cluster_df['skill'], cluster_df['cluster_id']))\n",
    "all_skills = list(skill_to_cluster.keys())\n",
    "\n",
    "print(f'Positive candidates: {len(pos_df)} cap')\n",
    "print(f'Hard negative candidates: {len(neg_df)} cap')\n",
    "print(f'Skills trong cluster: {len(skill_to_cluster)}')\n",
    "pos_df.head()\n",
])

# CELL A3: Similarity score for Positive
code_cell([
    "# CELL A3: Tinh similarity score cho Positive\n",
    "# Cung category + scale theo context_similarity -> 0.75 den 0.95\n",
    "# Khac category (cross-domain bong ma) -> 0.65\n",
    "\n",
    "pos_df['cat_1'] = pos_df['skill_1'].apply(get_category)\n",
    "pos_df['cat_2'] = pos_df['skill_2'].apply(get_category)\n",
    "pos_df['same_category'] = pos_df['cat_1'] == pos_df['cat_2']\n",
    "\n",
    "def compute_skill_similarity(row):\n",
    "    cs = row.get('context_similarity', 0.8)\n",
    "    if row['same_category'] and row['cat_1'] != 'unknown':\n",
    "        # Cung category -> thuc su co the thay the nhau\n",
    "        # Scale context_similarity [0.66, 1.0] -> [0.75, 0.95]\n",
    "        return round(0.75 + max(0, cs - 0.66) * (0.95 - 0.75) / (1.0 - 0.66), 3)\n",
    "    else:\n",
    "        return 0.65  # cross-domain: cung he sinh thai nhung khac domain\n",
    "\n",
    "pos_df['similarity_score'] = pos_df.apply(compute_skill_similarity, axis=1)\n",
    "\n",
    "cross_domain = pos_df[~pos_df['same_category'] | (pos_df['cat_1'] == 'unknown')]\n",
    "same_domain = pos_df[pos_df['same_category'] & (pos_df['cat_1'] != 'unknown')]\n",
    "\n",
    "print(f'Positive cung category (thuc su thay the): {len(same_domain)}')\n",
    "print(f'Positive cross-domain (bong ma, score 0.65): {len(cross_domain)}')\n",
    "print()\n",
    "print('Vi du cross-domain positives:')\n",
    "cross_domain[['skill_1', 'skill_2', 'cat_1', 'cat_2', 'similarity_score']].head(10)\n",
])

# CELL A4: Hard Negative score
code_cell([
    "# CELL A4: Score cho Hard Negative\n",
    "# lift cao -> 2 skill bo tro nhau chat -> score cao trong [0.10, 0.35]\n",
    "\n",
    "max_lift = neg_df['lift'].max()\n",
    "min_lift = neg_df['lift'].min()\n",
    "\n",
    "def compute_hard_neg_score(lift):\n",
    "    if max_lift == min_lift:\n",
    "        return 0.25\n",
    "    normalized = (lift - min_lift) / (max_lift - min_lift)\n",
    "    return round(0.10 + normalized * 0.25, 3)\n",
    "\n",
    "neg_df['similarity_score'] = neg_df['lift'].apply(compute_hard_neg_score)\n",
    "\n",
    "print(f'Hard negative score range: {neg_df[\"similarity_score\"].min():.3f} -> {neg_df[\"similarity_score\"].max():.3f}')\n",
    "neg_df[['skill_1', 'skill_2', 'lift', 'similarity_score']].head(10)\n",
])

# CELL A5: Lookup structures
code_cell([
    "# CELL A5: Xay dung lookup structures\n",
    "\n",
    "def build_lookup(df, col1, col2, score_col):\n",
    "    lookup = {}\n",
    "    for _, row in df.iterrows():\n",
    "        s1, s2, score = row[col1], row[col2], row[score_col]\n",
    "        lookup.setdefault(s1, []).append((s2, score))\n",
    "        lookup.setdefault(s2, []).append((s1, score))\n",
    "    return lookup\n",
    "\n",
    "pos_lookup = build_lookup(pos_df, 'skill_1', 'skill_2', 'similarity_score')\n",
    "neg_lookup = build_lookup(neg_df, 'skill_1', 'skill_2', 'similarity_score')\n",
    "\n",
    "candidate_anchors = set(pos_lookup.keys()) | set(neg_lookup.keys())\n",
    "\n",
    "def get_easy_negatives(anchor, n=3):\n",
    "    anchor_cluster = skill_to_cluster.get(anchor, -1)\n",
    "    candidates = [s for s in all_skills if skill_to_cluster.get(s, -2) != anchor_cluster and s != anchor]\n",
    "    if not candidates:\n",
    "        candidates = [s for s in all_skills if s != anchor]\n",
    "    return random.sample(candidates, min(n, len(candidates)))\n",
    "\n",
    "print(f'So anchor candidates: {len(candidate_anchors)}')\n",
])

# CELL A6: Generate SKILL Triplets
code_cell([
    "# CELL A6: Sinh SKILL Triplet\n",
    "EASY_NEG_SCORE = 0.0\n",
    "EASY_NEG_PER_POS = 2\n",
    "\n",
    "triplet_skill_rows = []\n",
    "\n",
    "for anchor in candidate_anchors:\n",
    "    positives = pos_lookup.get(anchor, [])\n",
    "    hard_negs = sorted(neg_lookup.get(anchor, []), key=lambda x: -x[1])\n",
    "\n",
    "    if not positives:\n",
    "        continue\n",
    "\n",
    "    for pos_skill, pos_score in positives:\n",
    "        used = set()\n",
    "\n",
    "        # Hard negative (uu tien lift cao nhat)\n",
    "        for neg_skill, neg_score in hard_negs:\n",
    "            if neg_skill == pos_skill or neg_skill in used:\n",
    "                continue\n",
    "            triplet_skill_rows.append({\n",
    "                'anchor': anchor,\n",
    "                'positive': pos_skill,\n",
    "                'negative': neg_skill,\n",
    "                'sim_anchor_positive': pos_score,\n",
    "                'sim_anchor_negative': neg_score,\n",
    "                'negative_type': 'hard',\n",
    "                'entity_type': 'SKILL',\n",
    "            })\n",
    "            used.add(neg_skill)\n",
    "            break\n",
    "\n",
    "        # Easy negative\n",
    "        easy_pool = get_easy_negatives(anchor, EASY_NEG_PER_POS + 5)\n",
    "        easy_added = 0\n",
    "        for neg_skill in easy_pool:\n",
    "            if neg_skill == pos_skill or neg_skill in used:\n",
    "                continue\n",
    "            triplet_skill_rows.append({\n",
    "                'anchor': anchor,\n",
    "                'positive': pos_skill,\n",
    "                'negative': neg_skill,\n",
    "                'sim_anchor_positive': pos_score,\n",
    "                'sim_anchor_negative': EASY_NEG_SCORE,\n",
    "                'negative_type': 'easy',\n",
    "                'entity_type': 'SKILL',\n",
    "            })\n",
    "            used.add(neg_skill)\n",
    "            easy_added += 1\n",
    "            if easy_added >= EASY_NEG_PER_POS:\n",
    "                break\n",
    "\n",
    "triplet_skill_df = pd.DataFrame(triplet_skill_rows)\n",
    "\n",
    "print(f'Tong triplet SKILL: {len(triplet_skill_df)}')\n",
    "print(f'  Hard: {len(triplet_skill_df[triplet_skill_df.negative_type==\"hard\"])}')\n",
    "print(f'  Easy: {len(triplet_skill_df[triplet_skill_df.negative_type==\"easy\"])}')\n",
    "triplet_skill_df.head(10)\n",
])

# CELL A7: Check & Save SKILL
code_cell([
    "# CELL A7: Kiem tra & Luu SKILL Triplet\n",
    "violations = triplet_skill_df[\n",
    "    triplet_skill_df['sim_anchor_positive'] <= triplet_skill_df['sim_anchor_negative']\n",
    "]\n",
    "print(f'Violations (positive <= negative): {len(violations)}')\n",
    "\n",
    "clean_skill_df = triplet_skill_df[\n",
    "    triplet_skill_df['sim_anchor_positive'] > triplet_skill_df['sim_anchor_negative']\n",
    "].copy()\n",
    "\n",
    "output_path = SKILL_DIR / 'triplet_skill.csv'\n",
    "clean_skill_df.to_csv(output_path, index=False, encoding='utf-8-sig')\n",
    "print(f'Da luu: {output_path} ({len(clean_skill_df)} dong)')\n",
    "clean_skill_df.head()\n",
])

# =========================================================
# PART B
# =========================================================
md_cell("---\n# PHAN B - LEVEL TRIPLET\n\n> **Quan trong**: LEVEL xu ly HOAN TOAN rieng voi SKILL — khong tron chung")

# CELL B1: Load LEVEL data
code_cell([
    "# CELL B1: Load du lieu LEVEL\n",
    "lv_pos_df = pd.read_csv(LEVEL_DIR / 'level_positive_candidates.csv')\n",
    "lv_neg_df = pd.read_csv(LEVEL_DIR / 'level_hard_negative_candidates.csv')\n",
    "prof_pos_df = pd.read_csv(LEVEL_DIR / 'proficiency_positive_candidates.csv')\n",
    "prof_neg_df = pd.read_csv(LEVEL_DIR / 'proficiency_hard_negative_candidates.csv')\n",
    "\n",
    "print(f'level_positive: {len(lv_pos_df)} cap')\n",
    "print(f'level_hard_neg: {len(lv_neg_df)} cap')\n",
    "print(f'prof_positive: {len(prof_pos_df)} cap')\n",
    "print(f'prof_hard_neg: {len(prof_neg_df)} cap')\n",
    "print()\n",
    "print('Reasons trong level_positive:')\n",
    "print(lv_pos_df['reason'].value_counts())\n",
    "print('Reasons trong level_neg:')\n",
    "print(lv_neg_df['reason'].value_counts())\n",
])

# CELL B2: Score for LEVEL
code_cell([
    "# CELL B2: Tinh similarity score cho LEVEL\n",
    "\n",
    "# Positive -> 1.0\n",
    "lv_pos_df['similarity_score'] = 1.0\n",
    "prof_pos_df['similarity_score'] = 1.0\n",
    "\n",
    "# Negative: giam theo rank_distance\n",
    "def level_neg_score(rank_distance):\n",
    "    d = float(rank_distance)\n",
    "    if d <= 0.5:   return 0.30\n",
    "    elif d <= 1.5: return 0.25\n",
    "    elif d <= 2.5: return 0.15\n",
    "    elif d <= 3.5: return 0.05\n",
    "    else:          return 0.00\n",
    "\n",
    "lv_neg_df['similarity_score'] = lv_neg_df['rank_distance'].apply(level_neg_score)\n",
    "prof_neg_df['similarity_score'] = prof_neg_df['rank_distance'].apply(level_neg_score)\n",
    "\n",
    "# Tach duration / title\n",
    "duration_pos = lv_pos_df[lv_pos_df['reason'] == 'same_duration_value'].copy()\n",
    "title_pos = lv_pos_df[lv_pos_df['reason'] == 'same_title_rank'].copy()\n",
    "duration_neg = lv_neg_df[lv_neg_df['reason'] == 'different_duration_value'].copy()\n",
    "title_neg = lv_neg_df[lv_neg_df['reason'] == 'different_title_rank'].copy()\n",
    "\n",
    "# Loc duration qua gan (rank_distance < 0.5 co the overlap thuc te)\n",
    "before = len(duration_neg)\n",
    "duration_neg = duration_neg[duration_neg['rank_distance'] >= 0.5].copy()\n",
    "print(f'Duration neg sau loc rank_distance >= 0.5: {before} -> {len(duration_neg)}')\n",
    "print(f'title_pos: {len(title_pos)}, title_neg: {len(title_neg)}')\n",
    "print(f'duration_pos: {len(duration_pos)}, duration_neg: {len(duration_neg)}')\n",
])

# CELL B3: Generate LEVEL Triplets
code_cell([
    "# CELL B3: Ham sinh Level Triplet\n",
    "\n",
    "def build_level_lookup(df, col1='level_1', col2='level_2'):\n",
    "    lookup = {}\n",
    "    for _, row in df.iterrows():\n",
    "        l1 = str(row[col1]).strip()\n",
    "        l2 = str(row[col2]).strip()\n",
    "        score = row['similarity_score']\n",
    "        lookup.setdefault(l1, []).append((l2, score))\n",
    "        lookup.setdefault(l2, []).append((l1, score))\n",
    "    return lookup\n",
    "\n",
    "def sinh_level_triplet(pos_df, neg_df, entity_type_label, max_hard=2, max_easy=2):\n",
    "    pos_lu = build_level_lookup(pos_df)\n",
    "    neg_lu = build_level_lookup(neg_df) if neg_df is not None and len(neg_df) > 0 else {}\n",
    "    rows = []\n",
    "\n",
    "    for anchor in set(pos_lu.keys()):\n",
    "        positives = pos_lu.get(anchor, [])\n",
    "        all_negs = sorted(neg_lu.get(anchor, []), key=lambda x: -x[1])\n",
    "        hard_negs = [(s, sc) for s, sc in all_negs if sc > 0.0]\n",
    "        easy_negs = [(s, 0.0) for s, sc in all_negs if sc == 0.0]\n",
    "\n",
    "        for pos_level, pos_score in positives:\n",
    "            used = set()\n",
    "            hard_added = 0\n",
    "            for neg_level, neg_score in hard_negs:\n",
    "                if neg_level == pos_level or neg_level in used:\n",
    "                    continue\n",
    "                rows.append({\n",
    "                    'anchor': anchor,\n",
    "                    'positive': pos_level,\n",
    "                    'negative': neg_level,\n",
    "                    'sim_anchor_positive': pos_score,\n",
    "                    'sim_anchor_negative': neg_score,\n",
    "                    'negative_type': 'hard',\n",
    "                    'entity_type': entity_type_label,\n",
    "                })\n",
    "                used.add(neg_level)\n",
    "                hard_added += 1\n",
    "                if hard_added >= max_hard:\n",
    "                    break\n",
    "\n",
    "            easy_added = 0\n",
    "            for neg_level, _ in easy_negs:\n",
    "                if neg_level == pos_level or neg_level in used:\n",
    "                    continue\n",
    "                rows.append({\n",
    "                    'anchor': anchor,\n",
    "                    'positive': pos_level,\n",
    "                    'negative': neg_level,\n",
    "                    'sim_anchor_positive': pos_score,\n",
    "                    'sim_anchor_negative': 0.0,\n",
    "                    'negative_type': 'easy',\n",
    "                    'entity_type': entity_type_label,\n",
    "                })\n",
    "                used.add(neg_level)\n",
    "                easy_added += 1\n",
    "                if easy_added >= max_easy:\n",
    "                    break\n",
    "\n",
    "    return pd.DataFrame(rows)\n",
    "\n",
    "# Sinh triplet cho tung nhom\n",
    "triplet_duration = sinh_level_triplet(duration_pos, duration_neg, 'LEVEL_duration')\n",
    "triplet_title = sinh_level_triplet(title_pos, title_neg, 'LEVEL_title')\n",
    "triplet_proficiency = sinh_level_triplet(prof_pos_df, prof_neg_df, 'LEVEL_proficiency')\n",
    "\n",
    "print(f'Triplet LEVEL_duration: {len(triplet_duration)}')\n",
    "print(f'Triplet LEVEL_title: {len(triplet_title)}')\n",
    "print(f'Triplet LEVEL_proficiency: {len(triplet_proficiency)}')\n",
])

# CELL B4: Check & Save LEVEL
code_cell([
    "# CELL B4: Gop, kiem tra & Luu LEVEL Triplet\n",
    "triplet_level_df = pd.concat(\n",
    "    [triplet_duration, triplet_title, triplet_proficiency],\n",
    "    ignore_index=True\n",
    ")\n",
    "\n",
    "violations_lv = triplet_level_df[\n",
    "    triplet_level_df['sim_anchor_positive'] <= triplet_level_df['sim_anchor_negative']\n",
    "]\n",
    "print(f'Violations LEVEL: {len(violations_lv)}')\n",
    "\n",
    "triplet_level_df = triplet_level_df[\n",
    "    triplet_level_df['sim_anchor_positive'] > triplet_level_df['sim_anchor_negative']\n",
    "].copy()\n",
    "\n",
    "print(f'Tong LEVEL Triplet: {len(triplet_level_df)}')\n",
    "print(triplet_level_df['entity_type'].value_counts())\n",
    "\n",
    "output_path_lv = LEVEL_DIR / 'triplet_level.csv'\n",
    "triplet_level_df.to_csv(output_path_lv, index=False, encoding='utf-8-sig')\n",
    "print(f'Da luu: {output_path_lv}')\n",
    "triplet_level_df.head(10)\n",
])

# =========================================================
# PART C
# =========================================================
md_cell("---\n# PHAN C - MERGE & OUTPUT CUOI CUNG")

# CELL C1: Merge
code_cell([
    "# CELL C1: Merge SKILL + LEVEL -> triplet_final.csv\n",
    "triplet_final_df = pd.concat(\n",
    "    [clean_skill_df, triplet_level_df],\n",
    "    ignore_index=True\n",
    ")\n",
    "\n",
    "expected_cols = [\n",
    "    'anchor', 'positive', 'negative',\n",
    "    'sim_anchor_positive', 'sim_anchor_negative',\n",
    "    'negative_type', 'entity_type'\n",
    "]\n",
    "triplet_final_df = triplet_final_df[expected_cols]\n",
    "triplet_final_df = triplet_final_df.sample(frac=1, random_state=42).reset_index(drop=True)\n",
    "\n",
    "print('=== TONG KET TRIPLET FINAL ===')\n",
    "print(f'Tong so triplet: {len(triplet_final_df)}')\n",
    "print(triplet_final_df['entity_type'].value_counts())\n",
    "print(triplet_final_df['negative_type'].value_counts())\n",
    "\n",
    "final_output = BASE_DIR / 'triplet_final.csv'\n",
    "triplet_final_df.to_csv(final_output, index=False, encoding='utf-8-sig')\n",
    "print(f'Da luu: {final_output}')\n",
    "triplet_final_df.head(15)\n",
])

# CELL C2: Sample check
code_cell([
    "# CELL C2: Sample ngau nhien 30 dong de kiem tra thu cong\n",
    "# (theo khuyen nghi cua tai lieu ban giao)\n",
    "sample = triplet_final_df.sample(30, random_state=99)\n",
    "pd.set_option('display.max_colwidth', 30)\n",
    "print('=== SAMPLE 30 DONG NGAU NHIEN ===')\n",
    "display(sample.reset_index(drop=True))\n",
    "print('HOAN TAT - Giao file triplet_final.csv cho team train model!')\n",
])

# =========================================================
# Write notebook
# =========================================================
notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        },
        "language_info": {
            "name": "python",
            "version": "3.9.0"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 5
}

with open('generate_triplets.ipynb', 'w', encoding='utf-8') as f:
    json.dump(notebook, f, ensure_ascii=False, indent=1)

print('Notebook generate_triplets.ipynb tao thanh cong!')
