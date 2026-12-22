# Courses Recommendation System

Hệ thống đối chiếu CV với mô tả công việc (JD) ngành CNTT, xác định kỹ năng còn thiếu hoặc chỉ khớp một phần và gợi ý **3 khóa học phù hợp nhất cho từng kỹ năng**.

## Thành viên thực hiện

- **Nguyễn Thanh Bình Minh** (Nhóm trưởng) - *Phụ trách dữ liệu CV, đồ thị tri thức, mô hình Embedding, Hybrid Matcher và bộ dữ liệu Benchmark.*
- **Nguyễn Phúc An** - *Phụ trách thu thập và tiền xử lý dữ liệu khóa học, gán nhãn BIO, sinh Triplet, chia tập Benchmark và tối ưu ngưỡng bằng Grid Search và Random Search.*
- **Trần Quang Duy** - *Phụ trách dữ liệu tuyển dụng (JD), xây dựng Master Skill Registry và huấn luyện mô hình NER.*

## Kiến trúc công nghệ (Tech Stack)

- **Thu thập dữ liệu** – Python, Selenium, Requests và Beautiful Soup để thu thập thông tin khóa học từ năm nền tảng.
- **Tiền xử lý** – pandas, NumPy, biểu thức chính quy và từ điển kỹ năng để chuẩn hóa văn bản, gán nhãn BIO và sinh Triplet.
- **Nhận diện thực thể (NER)** – XLM-RoBERTa và Hugging Face Transformers để trích xuất kỹ năng và cấp độ.
- **Biểu diễn ngữ nghĩa (Embedding)** – Sentence Transformers và hàm mất mát Multiple Negatives Ranking Loss để học biểu diễn vector từ các bộ ba.
- **Đồ thị tri thức** – Disjoint Set Union để gom các tên gọi đồng nghĩa, Label Propagation để phân cụm kỹ năng, Kùzu và Cypher để lưu trữ và truy vấn đồ thị.
- **So khớp lai (Hybrid Matcher)** – Kết hợp độ tương đồng cosine với các quan hệ giữa kỹ năng trên đồ thị.
- **Tối ưu ngưỡng** – Grid Search và Random Search với Nested Cross-Validation gồm 5 phần ở vòng ngoài và 3 phần ở vòng trong.

## Luồng xử lý

**CV và JD → Trích xuất kỹ năng và cấp độ → So khớp kỹ năng → Xếp hạng khóa học**

1. **NER** dùng XLM-RoBERTa để nhận diện kỹ năng và cấp độ trong cả hai văn bản.
2. **Hybrid Matcher** kết hợp độ tương đồng giữa các vector Embedding với quan hệ trong đồ thị Kùzu để phân loại từng yêu cầu thành *Trùng khớp*, *Khớp một phần* hoặc *Thiếu hụt*.
3. **Mô-đun gợi ý** tìm khóa học cho từng kỹ năng cần bổ sung, sau đó xếp hạng theo nội dung và cấp độ mà công việc yêu cầu.

## Cấu trúc dự án

| Thư mục | Nội dung |
|---|---|
| [crawl/](crawl/) | Thu thập khóa học từ AWS Skill Builder, Coursera, Cybrary, DataCamp và Udemy bằng Selenium, Requests và Beautiful Soup |
| [preprocessing/](preprocessing/) | Chuẩn hóa dữ liệu với pandas, gán nhãn BIO, sinh Triplet và xây dựng Master Skill Registry |
| [notebook/](notebook/) | Huấn luyện XLM-RoBERTa, xây dựng đồ thị Kùzu, tối ưu Hybrid Matcher và đánh giá gợi ý |

## Hướng dẫn cài đặt và chạy

Các lệnh dưới đây bắt đầu từ thư mục gốc của dự án. Repository lưu mã nguồn và kết quả chạy trong notebook. Dữ liệu huấn luyện, trọng số mô hình và cơ sở dữ liệu Kùzu cần được chuẩn bị riêng.

### 1. Cài đặt môi trường

Cài Python và Google Chrome để chạy các crawler dùng Selenium. Tạo môi trường ảo bằng lệnh sau.

```bash
python -m venv .venv
```

Kích hoạt môi trường bằng `.\.venv\Scripts\Activate.ps1` trên Windows PowerShell hoặc `source .venv/bin/activate` trên Linux và macOS. Sau đó cài thư viện cho các script chạy cục bộ.

```bash
python -m pip install -r requirements.txt
```

### 2. Thu thập và tiền xử lý khóa học

Ví dụ với Coursera, chạy lần lượt hai lệnh sau.

```bash
python crawl/courses/crawl_coursera.py
python preprocessing/courses/preprocess_coursera.py
```

Crawler ghi dữ liệu vào `data/raw/coursera/Coursera_Raw.csv`. Script tiền xử lý đọc tệp này và tạo `data/processed/courses/Coursera_Preprocessed.csv`.

Để xử lý bốn nguồn còn lại, thay `coursera` trong tên hai script bằng `aws`, `cybrary`, `datacamp` hoặc `udemy`. Khi đã có đủ năm tệp, chạy lệnh hợp nhất.

```bash
python preprocessing/courses/merge_courses.py
```

Kết quả chính là `data/processed/courses/All_Courses_Merged.csv`. Nếu thư mục `data/ner_datasets/` có cả `Courses_Train_NER.csv` và `Courses_Test_NER.csv`, script còn tra cứu cấp độ theo URL và xuất `official_course_for_recommendation.csv`.

### 3. Gán nhãn BIO

Script đọc năm tệp khóa học đã tiền xử lý và dùng bộ lọc kỹ năng trong `preprocessing/courses/`. Chọn lệnh phù hợp với môi trường đang dùng.

**Windows PowerShell**

```powershell
$env:PYTHONPATH = (Resolve-Path .\preprocessing\courses).Path
python preprocessing/bio/label_courses.py
```

**Linux và macOS**

```bash
PYTHONPATH=preprocessing/courses python preprocessing/bio/label_courses.py
```

Kết quả được lưu tại `data/labeled/course_labeled.csv`. Mỗi dòng chứa mã văn bản, loại văn bản, số thứ tự câu, token và nhãn BIO.

### 4. Sinh Triplet và xây dựng Master Skill Registry

Chuẩn bị bốn tệp đầu vào cho bước sinh Triplet theo cấu trúc sau.

```text
data/processed/triplets/
├── SKILL/
│   ├── positive_candidates.csv
│   ├── hard_negative_candidates.csv
│   └── skill_clusters.csv
└── LEVEL/
    └── triplet_level.csv
```

Script sinh Triplet đọc dữ liệu từ thư mục làm việc hiện tại. Chạy các lệnh sau để tạo `triplet_final.csv` đúng vị trí mà [cấu hình Registry](preprocessing/master_registry/config.yaml) sử dụng.

```bash
cd data/processed/triplets
python ../../../preprocessing/triplet/generate_triplets.py
cd ../../..
python preprocessing/master_registry/run_registry_builder.py
```

Bước cuối dùng dữ liệu khóa học và các cặp đồng nghĩa để tạo danh mục kỹ năng tại `data/processed/master_registry/master_skills_registry.csv`.

### 5. Huấn luyện và thực nghiệm trên Kaggle

Mở notebook tương ứng trên Kaggle, dùng **Add Input** để gắn dữ liệu và kiểm tra đường dẫn `/kaggle/input/` trước khi chạy các ô lệnh.

| Công việc | Đầu vào cần chuẩn bị |
|---|---|
| Huấn luyện NER | Tập tổng hợp `Final_NER_Training_Data_v4.csv`. Tệp BIO khóa học ở bước 3 chỉ là một nguồn dữ liệu. |
| Huấn luyện Embedding | Hai tập đã chia riêng `train_triplet.csv` và `test_triplet.csv`. |
| Xây dựng đồ thị | `Courses_Train_NER.csv` và `train_triplet.csv`. |
| Tối ưu và kiểm thử Hybrid | Mô hình Embedding, đồ thị Kùzu và [Benchmark gồm năm tỷ lệ chia](https://www.kaggle.com/datasets/anphuc320/hybrid-benchmark-val-test-5-ratios). |
| Đánh giá gợi ý | Các cặp CV–JD, danh mục khóa học, mô hình NER, Embedding và đồ thị Kùzu. |

<details>
<summary>Tra cứu 10 notebook theo công việc</summary>

| Công việc | Notebook |
|---|---|
| NER | [Gán nhãn CV](notebook/cv-labelling.ipynb) · [Huấn luyện](notebook/training-ner-nlp.ipynb) · [Chạy ví dụ](notebook/demo-model-1.ipynb) |
| Embedding và đồ thị | [Huấn luyện Embedding](notebook/training-embedding-model.ipynb) · [Master Registry](notebook/master-skill-registry-entity-resolution.ipynb) · [Xây dựng đồ thị Kùzu](notebook/create-master-skill-registry-entity-resolution.ipynb) |
| So khớp kỹ năng | [Benchmark và Ablation](notebook/create-benchmark-dataset-and-ablation-study.ipynb) · [Tối ưu ngưỡng](notebook/hybrid-combined-grid-random-nestedcv.ipynb) · [Kiểm thử Hybrid](notebook/hybrid-embedding.ipynb) |
| Gợi ý khóa học | [Đánh giá trên các cặp CV–JD](notebook/test-recommender.ipynb) |

</details>

## Kết quả so khớp kỹ năng

Nhóm chọn **Random Search với tỷ lệ 80/20**, dùng 959 cặp kỹ năng để chọn ngưỡng và 241 cặp để kiểm thử.

| Cấu hình | Accuracy | Macro F1 | Tỷ lệ nhận nhầm bẫy từ vựng |
|---|---:|---:|---:|
| Pure Embedding | 66,80% | 0,5619 | **7,50%** |
| Hybrid mặc định | 80,91% | 0,8035 | 17,50% |
| Hybrid sau tối ưu | **85,06%** | **0,8475** | 12,50% |
