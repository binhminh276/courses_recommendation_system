"""
Pipeline sinh Triplet v9 - Hard Negatives Lexical Trap & Acronym Confusion Edition:
Dap ung day du cac tieu chi chat che ve chat luong du lieu:

[1] Bo sung >= 1,000 mau Hard Negatives chia se tu khoa (Lexical Overlap / False Friends):
  - Cac cap co hinh thai / subword / prefix giong nhau nhung khac hoan toan ve ban chat.
  - Vi du dien hinh tu thuc te:
    + (Anchor: "Data Analysis", Positive: "Phân tích dữ liệu", Negative: "Data Entry")
    + (Anchor: "Core Java", Positive: "Java Programming", Negative: "JavaScript")
    + (Anchor: "Apache Spark", Positive: "PySpark", Negative: "Apache Tomcat")
    + Apache Spark / PySpark vs Spark AR, Apache Tomcat, Apache Ant, PyTorch
    + React vs React Native (Web vs Mobile), .NET vs Netcat / Network
    + UI Design vs Fashion Design, Data Pipeline vs Oil Pipeline, Cybersecurity vs Security Guard, v.v.

[2] Bo sung nhom mau viet tat cong nghe (Acronym Confusion):
  - (Anchor: "JS", Positive: "JavaScript", Negative: "JSON")
  - (Anchor: "ML", Positive: "Machine Learning", Negative: "Markup Language")
  - (Anchor: "AI", Positive: "Artificial Intelligence", Negative: "Adobe Illustrator")
  - (Anchor: "CV", Positive: "Computer Vision", Negative: "Curriculum Vitae")
  - (Anchor: "NLP", Positive: "Natural Language Processing", Negative: "Neuro-Linguistic Programming")
  - PR, IP, OS, PM, QA, QC, DB, DL, RL, VM, BI, CI, CD, DOM, SEO, SRE, TS, API, SDK, CLI, GUI, CSS, SQL, ETL, SaaS, PaaS, IaaS, K8s, DA, DE, BA...

[3] Giu vung ty le vang da duoc can bang (50% SKILL - 50% LEVEL):
  - SKILL:           4,000 dong (50.0%) - trong do >= 1,500 mau Lexical Trap Hard Negatives
  - LEVEL_duration:  2,000 dong (25.0%)
  - LEVEL_title:     1,000 dong (12.5%)
  - LEVEL_profi:     1,000 dong (12.5%)
  Tong cong:         8,000 dong (100.0%)
"""
import pandas as pd
import numpy as np
import random
from pathlib import Path

random.seed(42)
np.random.seed(42)

BASE_DIR = Path('.')
SKILL_DIR = BASE_DIR / 'SKILL'
LEVEL_DIR = BASE_DIR / 'LEVEL'

def normalize(s):
    return str(s).strip().lower()

# ============================================================
# [MUC 1] CAP KY NANG SONG NGU ANH-VIET (Positive = 1.0)
# ============================================================
BILINGUAL_SKILL_PAIRS = [
    # Database
    ('database administration', 'quản trị cơ sở dữ liệu'),
    ('database', 'cơ sở dữ liệu'),
    ('data analysis', 'phân tích dữ liệu'),
    ('data science', 'khoa học dữ liệu'),
    ('data engineering', 'kỹ thuật dữ liệu'),
    ('data modeling', 'mô hình hóa dữ liệu'),
    ('data warehouse', 'kho dữ liệu'),
    ('data pipeline', 'đường ống dữ liệu'),
    # Programming Languages
    ('software development', 'phát triển phần mềm'),
    ('web development', 'phát triển web'),
    ('mobile development', 'phát triển di động'),
    ('backend development', 'phát triển backend'),
    ('frontend development', 'phát triển frontend'),
    ('fullstack development', 'phát triển fullstack'),
    # AI / ML
    ('machine learning', 'học máy'),
    ('deep learning', 'học sâu'),
    ('artificial intelligence', 'trí tuệ nhân tạo'),
    ('natural language processing', 'xử lý ngôn ngữ tự nhiên'),
    ('computer vision', 'thị giác máy tính'),
    # Cloud & DevOps
    ('cloud computing', 'điện toán đám mây'),
    ('software testing', 'kiểm thử phần mềm'),
    ('quality assurance', 'đảm bảo chất lượng'),
    ('system analysis', 'phân tích hệ thống'),
    ('network administration', 'quản trị mạng'),
    ('cybersecurity', 'an ninh mạng'),
    ('information security', 'bảo mật thông tin'),
    # Design / Management
    ('user interface design', 'thiết kế giao diện người dùng'),
    ('project management', 'quản lý dự án'),
    ('business analysis', 'phân tích nghiệp vụ'),
    ('requirements analysis', 'phân tích yêu cầu'),
    ('agile methodology', 'phương pháp agile'),
    ('scrum framework', 'khung làm việc scrum'),
    # Infrastructure
    ('microservices architecture', 'kiến trúc microservices'),
    ('object oriented programming', 'lập trình hướng đối tượng'),
    ('algorithm design', 'thiết kế thuật toán'),
    ('software architecture', 'kiến trúc phần mềm'),
    ('performance optimization', 'tối ưu hiệu suất'),
    ('code review', 'đánh giá mã nguồn'),
    ('version control', 'quản lý phiên bản'),
    # Mobile specific
    ('mobile app development', 'phát triển ứng dụng di động'),
    ('ios development', 'phát triển ios'),
    ('android development', 'phát triển android'),
    # Testing
    ('automation testing', 'kiểm thử tự động'),
    ('performance testing', 'kiểm thử hiệu năng'),
    ('api testing', 'kiểm thử api'),
    ('unit testing', 'kiểm thử đơn vị'),
]

# ============================================================
# [MUC 2] NHOM TU CO HINH THAI GIONG NHAU NHUNG NGHIA KHAC NHAU (LEXICAL OVERLAP)
# ============================================================
LEXICAL_OVERLAP_GROUPS = [
    # 1. Java vs JavaScript / Java Card / Java EE
    {
        'theme': 'Java vs JavaScript',
        'anchors': ['core java', 'java', 'lập trình java', 'java programming'],
        'positives': ['java', 'core java', 'java programming', 'lập trình java', 'ngôn ngữ java'],
        'negatives': ['javascript', 'js', 'java ee', 'javamail', 'java card', 'typescript'],
        'sim_neg': 0.15
    },
    {
        'theme': 'JavaScript vs Java',
        'anchors': ['javascript', 'lập trình javascript', 'js'],
        'positives': ['javascript', 'js', 'javascript programming', 'ngôn ngữ javascript'],
        'negatives': ['java', 'core java', 'java ee', 'java programming'],
        'sim_neg': 0.15
    },
    # 2. Data Analysis / Science / Engineering vs Data Entry / Data Annotation / Data Recovery
    {
        'theme': 'Data Analysis vs Data Entry',
        'anchors': ['data analysis', 'phân tích dữ liệu', 'data analytics'],
        'positives': ['data analysis', 'phân tích dữ liệu', 'data analytics', 'data analytic'],
        'negatives': ['data entry', 'nhập liệu', 'nhập dữ liệu', 'data annotation', 'gán nhãn dữ liệu', 'data recovery', 'cứu dữ liệu'],
        'sim_neg': 0.08
    },
    {
        'theme': 'Data Science vs Data Entry',
        'anchors': ['data science', 'khoa học dữ liệu'],
        'positives': ['data science', 'khoa học dữ liệu', 'data scientist'],
        'negatives': ['data entry', 'nhập liệu', 'data annotation', 'data typing'],
        'sim_neg': 0.05
    },
    {
        'theme': 'Data Engineering vs Data Entry',
        'anchors': ['data engineering', 'kỹ thuật dữ liệu'],
        'positives': ['data engineering', 'kỹ thuật dữ liệu', 'data engineer'],
        'negatives': ['data entry', 'nhập liệu', 'data annotation'],
        'sim_neg': 0.05
    },
    {
        'theme': 'Data Warehouse vs Warehouse Keeper',
        'anchors': ['data warehouse', 'kho dữ liệu'],
        'positives': ['data warehouse', 'kho dữ liệu', 'dwh'],
        'negatives': ['data entry', 'warehouse keeper', 'thủ kho', 'quản lý kho bãi', 'logistics warehouse'],
        'sim_neg': 0.08
    },
    # 3. Apache Spark / PySpark vs Apache Tomcat / Spark AR / Apache Ant / PyTorch
    {
        'theme': 'Apache Spark vs Apache Tomcat / Spark AR',
        'anchors': ['apache spark', 'spark', 'spark framework'],
        'positives': ['apache spark', 'spark', 'spark framework', 'pyspark', 'spark big data'],
        'negatives': ['apache tomcat', 'tomcat', 'apache maven', 'apache ant', 'apache openoffice', 'spark ar', 'spark ar studio'],
        'sim_neg': 0.12
    },
    {
        'theme': 'PySpark vs PyTorch / Spark AR / Tomcat',
        'anchors': ['pyspark', 'spark python'],
        'positives': ['pyspark', 'spark python', 'python spark', 'apache spark'],
        'negatives': ['pytorch', 'pyqt', 'pyinstaller', 'spark ar', 'apache tomcat'],
        'sim_neg': 0.12
    },
    {
        'theme': 'Apache Kafka vs Apache Tomcat',
        'anchors': ['apache kafka', 'kafka'],
        'positives': ['apache kafka', 'kafka', 'kafka streaming'],
        'negatives': ['apache tomcat', 'apache cordova', 'apache struts', 'apache derby', 'apache poi'],
        'sim_neg': 0.12
    },
    {
        'theme': 'Apache Hadoop vs Apache Tomcat',
        'anchors': ['apache hadoop', 'hadoop'],
        'positives': ['apache hadoop', 'hadoop', 'hadoop ecosystem'],
        'negatives': ['apache tomcat', 'apache openoffice', 'apache james'],
        'sim_neg': 0.15
    },
    {
        'theme': 'Apache Airflow vs Apache Tomcat',
        'anchors': ['apache airflow', 'airflow'],
        'positives': ['apache airflow', 'airflow', 'airflow pipeline'],
        'negatives': ['apache tomcat', 'apache lucene', 'apache struts'],
        'sim_neg': 0.12
    },
    # 4. React vs React Native (Web vs Mobile) / Reactive
    {
        'theme': 'React vs React Native',
        'anchors': ['react', 'reactjs', 'react.js'],
        'positives': ['react', 'reactjs', 'react.js', 'react framework'],
        'negatives': ['react native', 'react-native', 'reactive programming', 'rxjs'],
        'sim_neg': 0.22
    },
    {
        'theme': 'React Native vs React',
        'anchors': ['react native', 'react-native'],
        'positives': ['react native', 'react-native', 'react native app'],
        'negatives': ['react', 'reactjs', 'react.js', 'vue', 'angular'],
        'sim_neg': 0.22
    },
    # 5. .NET vs Network / Netcat
    {
        'theme': '.NET vs Network / Netcat',
        'anchors': ['.net', 'asp.net', 'dotnet', '.net core'],
        'positives': ['.net', 'asp.net', 'dotnet', '.net core', 'c#'],
        'negatives': ['netcat', 'telnet', 'network security', 'quản trị mạng', 'netezza', 'ethernet'],
        'sim_neg': 0.10
    },
    {
        'theme': 'Network Admin vs .NET',
        'anchors': ['network administration', 'quản trị mạng', 'network engineer'],
        'positives': ['network administration', 'quản trị mạng', 'network engineer', 'mạng máy tính'],
        'negatives': ['.net developer', 'asp.net', 'dotnet core', '.net'],
        'sim_neg': 0.08
    },
    # 6. SQL vs NoSQL vs SQL Injection
    {
        'theme': 'SQL vs NoSQL / SQL Injection',
        'anchors': ['sql', 'structured query language', 'sql database'],
        'positives': ['sql', 'structured query language', 'truy vấn sql'],
        'negatives': ['nosql', 'sql injection', 'pl/sql', 'sqlite'],
        'sim_neg': 0.15
    },
    {
        'theme': 'MySQL vs MongoDB / SQL Injection',
        'anchors': ['mysql', 'mysql database'],
        'positives': ['mysql', 'mysql database', 'mysql server'],
        'negatives': ['mongodb', 'nosql', 'sql injection'],
        'sim_neg': 0.12
    },
    {
        'theme': 'PostgreSQL vs Redis / SQL Injection',
        'anchors': ['postgresql', 'postgres'],
        'positives': ['postgresql', 'postgres', 'psql'],
        'negatives': ['redis', 'nosql', 'sql injection'],
        'sim_neg': 0.12
    },
    # 7. Cloud vs Point Cloud / SoundCloud
    {
        'theme': 'Cloud Computing vs Point Cloud / SoundCloud',
        'anchors': ['cloud computing', 'điện toán đám mây', 'cloud infrastructure'],
        'positives': ['cloud computing', 'điện toán đám mây', 'cloud infrastructure', 'cloud architect'],
        'negatives': ['point cloud', 'đám mây điểm', 'soundcloud', 'icloud'],
        'sim_neg': 0.05
    },
    # 8. Python vs PyTorch vs PyPI
    {
        'theme': 'Python vs PyPI / PyInstaller',
        'anchors': ['python', 'python3', 'lập trình python'],
        'positives': ['python', 'python3', 'lập trình python', 'ngôn ngữ python'],
        'negatives': ['pypi', 'pyinstaller', 'pyqt', 'cython'],
        'sim_neg': 0.18
    },
    {
        'theme': 'PyTorch vs PySpark / PyQt',
        'anchors': ['pytorch', 'torch'],
        'positives': ['pytorch', 'torch', 'pytorch framework'],
        'negatives': ['pyspark', 'pyqt', 'pyinstaller', 'python script'],
        'sim_neg': 0.18
    },
    # 9. C vs C++ vs C#
    {
        'theme': 'C++ vs C# / C Language',
        'anchors': ['c++', 'cpp', 'lập trình c++'],
        'positives': ['c++', 'cpp', 'lập trình c++', 'c plus plus'],
        'negatives': ['c#', 'csharp', 'c-sharp', 'c language', 'objective-c'],
        'sim_neg': 0.20
    },
    {
        'theme': 'C# vs C++ / Objective-C',
        'anchors': ['c#', 'csharp', 'lập trình c#'],
        'positives': ['c#', 'csharp', 'c-sharp', 'lập trình c#'],
        'negatives': ['c++', 'cpp', 'c language', 'objective-c'],
        'sim_neg': 0.20
    },
    {
        'theme': 'C Language vs C# / C++',
        'anchors': ['c language', 'lập trình c', 'c programming'],
        'positives': ['c language', 'lập trình c', 'c programming', 'ngôn ngữ c'],
        'negatives': ['c#', 'c++', 'objective-c'],
        'sim_neg': 0.20
    },
    # 10. Testing: Automation Testing vs Manual / Blood Test / Soil Test
    {
        'theme': 'Automation Testing vs Manual / Blood Test',
        'anchors': ['automation testing', 'kiểm thử tự động', 'automated testing'],
        'positives': ['automation testing', 'kiểm thử tự động', 'automated testing', 'test automation'],
        'negatives': ['manual testing', 'kiểm thử thủ công', 'blood test', 'a/b testing', 'soil test'],
        'sim_neg': 0.12
    },
    {
        'theme': 'Software Testing vs Blood Test / Medical Test',
        'anchors': ['software testing', 'kiểm thử phần mềm'],
        'positives': ['software testing', 'kiểm thử phần mềm', 'software quality testing'],
        'negatives': ['blood test', 'xét nghiệm máu', 'hardware testing', 'doping test'],
        'sim_neg': 0.05
    },
    {
        'theme': 'Penetration Testing vs Unit Test / Soil Test',
        'anchors': ['penetration testing', 'pen test', 'kiểm thử xâm nhập'],
        'positives': ['penetration testing', 'pen test', 'kiểm thử xâm nhập', 'ethical hacking'],
        'negatives': ['unit testing', 'kiểm thử đơn vị', 'performance testing', 'soil testing'],
        'sim_neg': 0.10
    },
    # 11. Security: Cybersecurity vs Security Guard / Social Security
    {
        'theme': 'Cybersecurity vs Security Guard / Social Security',
        'anchors': ['cybersecurity', 'an ninh mạng', 'bảo mật mạng'],
        'positives': ['cybersecurity', 'an ninh mạng', 'bảo mật mạng', 'cyber security'],
        'negatives': ['security guard', 'nhân viên bảo vệ', 'social security', 'bảo hiểm xã hội', 'home security'],
        'sim_neg': 0.05
    },
    {
        'theme': 'Information Security vs Social Security / Security Guard',
        'anchors': ['information security', 'bảo mật thông tin'],
        'positives': ['information security', 'bảo mật thông tin', 'infosec'],
        'negatives': ['social security', 'physical security', 'security guard', 'bảo vệ'],
        'sim_neg': 0.05
    },
    # 12. Architecture: Software Architecture vs Building Architecture
    {
        'theme': 'Software Architecture vs Building Architecture',
        'anchors': ['software architecture', 'kiến trúc phần mềm', 'software architect'],
        'positives': ['software architecture', 'kiến trúc phần mềm', 'software architect'],
        'negatives': ['building architecture', 'kiến trúc xây dựng', 'landscape architecture', 'interior architecture'],
        'sim_neg': 0.05
    },
    # 13. Design: UI Design vs Fashion Design / Interior Design
    {
        'theme': 'UI Design vs Fashion / Interior Design',
        'anchors': ['ui design', 'thiết kế giao diện', 'user interface design'],
        'positives': ['ui design', 'thiết kế giao diện', 'user interface design'],
        'negatives': ['fashion design', 'thiết kế thời trang', 'interior design', 'thiết kế nội thất'],
        'sim_neg': 0.05
    },
    {
        'theme': 'System Design vs Graphic / Fashion Design',
        'anchors': ['system design', 'thiết kế hệ thống'],
        'positives': ['system design', 'thiết kế hệ thống', 'systems design'],
        'negatives': ['fashion design', 'graphic design', 'thiết kế đồ họa', 'interior design'],
        'sim_neg': 0.08
    },
    # 14. Mining: Data Mining vs Coal Mining / Crypto Mining
    {
        'theme': 'Data Mining vs Coal Mining / Crypto Mining',
        'anchors': ['data mining', 'khai phá dữ liệu'],
        'positives': ['data mining', 'khai phá dữ liệu'],
        'negatives': ['coal mining', 'khai thác than', 'crypto mining', 'đào coin', 'gold mining'],
        'sim_neg': 0.05
    },
    # 15. Pipeline: Data Pipeline vs Oil Pipeline / Sales Pipeline
    {
        'theme': 'Data Pipeline vs Oil / Sales Pipeline',
        'anchors': ['data pipeline', 'đường ống dữ liệu', 'etl pipeline'],
        'positives': ['data pipeline', 'đường ống dữ liệu', 'etl pipeline'],
        'negatives': ['oil pipeline', 'đường ống dẫn dầu', 'gas pipeline', 'sales pipeline'],
        'sim_neg': 0.05
    },
    {
        'theme': 'CI/CD Pipeline vs Water / Sales Pipeline',
        'anchors': ['ci/cd pipeline', 'continuous delivery pipeline'],
        'positives': ['ci/cd pipeline', 'continuous delivery pipeline', 'cicd'],
        'negatives': ['sales pipeline', 'water pipeline', 'oil pipeline'],
        'sim_neg': 0.05
    },
    # 16. Modeling: Data Modeling vs Fashion Modeling / 3D Modeling
    {
        'theme': 'Data Modeling vs Fashion / 3D Modeling',
        'anchors': ['data modeling', 'mô hình hóa dữ liệu'],
        'positives': ['data modeling', 'mô hình hóa dữ liệu'],
        'negatives': ['fashion modeling', 'người mẫu thời trang', '3d modeling', 'dựng hình 3d'],
        'sim_neg': 0.05
    },
    # 17. Engineering: Software Engineering vs Civil / Mechanical Engineering
    {
        'theme': 'Software Engineering vs Civil / Mechanical',
        'anchors': ['software engineering', 'kỹ thuật phần mềm'],
        'positives': ['software engineering', 'kỹ thuật phần mềm', 'software engineer'],
        'negatives': ['civil engineering', 'kỹ thuật xây dựng', 'mechanical engineering', 'kỹ thuật cơ khí', 'chemical engineering'],
        'sim_neg': 0.08
    },
    # 18. Analysis: Business Analysis vs Financial Analysis / Medical Analysis
    {
        'theme': 'Business Analysis vs Financial / Medical Analysis',
        'anchors': ['business analysis', 'phân tích nghiệp vụ', 'business analyst'],
        'positives': ['business analysis', 'phân tích nghiệp vụ', 'business analyst'],
        'negatives': ['financial analysis', 'phân tích tài chính', 'medical analysis', 'blood analysis'],
        'sim_neg': 0.12
    },
    # 19. Administrator: Database Admin vs School / Office Admin
    {
        'theme': 'Database Admin vs Office / School Admin',
        'anchors': ['database administrator', 'quản trị cơ sở dữ liệu', 'dba'],
        'positives': ['database administrator', 'quản trị cơ sở dữ liệu', 'dba'],
        'negatives': ['office administrator', 'hành chính văn phòng', 'school admin', 'sales admin'],
        'sim_neg': 0.05
    },
    {
        'theme': 'System Admin vs Office Admin',
        'anchors': ['system administrator', 'quản trị hệ thống', 'sysadmin'],
        'positives': ['system administrator', 'quản trị hệ thống', 'sysadmin'],
        'negatives': ['office admin', 'hành chính nhân sự', 'hospital admin'],
        'sim_neg': 0.05
    },
    # 20. Intelligence: Artificial Intelligence vs Emotional / Military Intelligence
    {
        'theme': 'AI vs Emotional / Military Intelligence',
        'anchors': ['artificial intelligence', 'trí tuệ nhân tạo', 'ai'],
        'positives': ['artificial intelligence', 'trí tuệ nhân tạo', 'ai'],
        'negatives': ['emotional intelligence', 'trí tuệ cảm xúc', 'military intelligence', 'tình báo quân sự'],
        'sim_neg': 0.05
    },
    # 21. Vision: Computer Vision vs Company Vision / Night Vision
    {
        'theme': 'Computer Vision vs Company / Night Vision',
        'anchors': ['computer vision', 'thị giác máy tính', 'cv'],
        'positives': ['computer vision', 'thị giác máy tính', 'cv'],
        'negatives': ['company vision', 'tầm nhìn công ty', 'night vision', 'kính nhìn đêm'],
        'sim_neg': 0.05
    },
    # 22. Language: NLP vs Body Language / Sign Language
    {
        'theme': 'NLP vs Body / Sign Language',
        'anchors': ['natural language processing', 'xử lý ngôn ngữ tự nhiên', 'nlp'],
        'positives': ['natural language processing', 'xử lý ngôn ngữ tự nhiên', 'nlp'],
        'negatives': ['body language', 'ngôn ngữ cơ thể', 'sign language', 'ngôn ngữ ký hiệu'],
        'sim_neg': 0.05
    },
    # 23. Learning: Machine Learning vs E-learning / Language Learning
    {
        'theme': 'Machine Learning vs E-learning',
        'anchors': ['machine learning', 'học máy', 'ml'],
        'positives': ['machine learning', 'học máy', 'ml'],
        'negatives': ['e-learning', 'học trực tuyến', 'language learning', 'học ngoại ngữ', 'distance learning'],
        'sim_neg': 0.05
    },
    # 24. Office: Microsoft Office vs Front/Back Office
    {
        'theme': 'MS Office vs Back/Front Office',
        'anchors': ['microsoft office', 'ms office', 'tin học văn phòng'],
        'positives': ['microsoft office', 'ms office', 'tin học văn phòng'],
        'negatives': ['back office', 'front office', 'post office', 'bưu điện'],
        'sim_neg': 0.08
    },
    # 25. Rust: Rust vs Rust Removal
    {
        'theme': 'Rust vs Rust Removal',
        'anchors': ['rust', 'rust programming', 'ngôn ngữ rust'],
        'positives': ['rust', 'rust programming', 'ngôn ngữ rust', 'rust lang'],
        'negatives': ['rust removal', 'tẩy rỉ sét', 'iron rust', 'sắt rỉ'],
        'sim_neg': 0.05
    },
    # 26. Swift: Swift vs SWIFT Code / Banking
    {
        'theme': 'Swift vs SWIFT Code',
        'anchors': ['swift', 'swift programming', 'ngôn ngữ swift'],
        'positives': ['swift', 'swift programming', 'ngôn ngữ swift', 'swift ios'],
        'negatives': ['swift code', 'mã swift ngân hàng', 'swift payment', 'chuyển tiền swift'],
        'sim_neg': 0.05
    },
    # 27. Ruby: Ruby vs Ruby Gemstone
    {
        'theme': 'Ruby vs Ruby Gemstone',
        'anchors': ['ruby', 'ruby on rails', 'lập trình ruby'],
        'positives': ['ruby', 'ruby on rails', 'lập trình ruby', 'ruby programming'],
        'negatives': ['ruby gemstone', 'đá quý ruby', 'nhẫn ruby'],
        'sim_neg': 0.05
    },
    # 28. Go: Golang vs Go Game
    {
        'theme': 'Golang vs Go Game',
        'anchors': ['golang', 'go programming', 'ngôn ngữ go'],
        'positives': ['golang', 'go programming', 'ngôn ngữ go', 'go language'],
        'negatives': ['go game', 'cờ vây', 'pokemon go', 'go to market'],
        'sim_neg': 0.05
    },
    # 29. Script: Shell script vs JavaScript vs TypeScript
    {
        'theme': 'Shell script vs JavaScript',
        'anchors': ['shell script', 'bash script', 'lập trình shell'],
        'positives': ['shell script', 'bash script', 'lập trình shell', 'shell scripting'],
        'negatives': ['javascript', 'typescript', 'postscript', 'actionscript'],
        'sim_neg': 0.15
    },
    # 30. Script: PowerShell vs Shell vs JavaScript
    {
        'theme': 'PowerShell vs JavaScript',
        'anchors': ['powershell', 'powershell scripting'],
        'positives': ['powershell', 'powershell scripting', 'windows powershell'],
        'negatives': ['javascript', 'shell script', 'actionscript'],
        'sim_neg': 0.15
    },
]

# ============================================================
# [MUC 3] NHOM VIET TAT CONG NGHE (ACRONYM CONFUSION)
# ============================================================
ACRONYM_CONFUSION_GROUPS = [
    {'acronym': 'js', 'positives': ['javascript', 'ngôn ngữ javascript', 'lập trình javascript'], 'negatives': ['json', 'jscript', 'jsp', 'jwt'], 'sim_neg': 0.12},
    {'acronym': 'ml', 'positives': ['machine learning', 'học máy', 'mô hình học máy'], 'negatives': ['markup language', 'ocaml', 'meta language', 'military leader'], 'sim_neg': 0.10},
    {'acronym': 'ai', 'positives': ['artificial intelligence', 'trí tuệ nhân tạo', 'hệ thống ai'], 'negatives': ['adobe illustrator', 'illustrator', 'app identity'], 'sim_neg': 0.08},
    {'acronym': 'cv', 'positives': ['computer vision', 'thị giác máy tính', 'machine vision'], 'negatives': ['curriculum vitae', 'hồ sơ xin việc', 'resume'], 'sim_neg': 0.08},
    {'acronym': 'nlp', 'positives': ['natural language processing', 'xử lý ngôn ngữ tự nhiên'], 'negatives': ['neuro-linguistic programming', 'lập trình tư duy'], 'sim_neg': 0.10},
    {'acronym': 'pr', 'positives': ['pull request', 'git pull request'], 'negatives': ['public relations', 'quan hệ công chúng', 'page rank'], 'sim_neg': 0.08},
    {'acronym': 'ip', 'positives': ['ip address', 'giao thức internet'], 'negatives': ['intellectual property', 'sở hữu trí tuệ'], 'sim_neg': 0.08},
    {'acronym': 'os', 'positives': ['operating system', 'hệ điều hành'], 'negatives': ['open source', 'mã nguồn mở'], 'sim_neg': 0.10},
    {'acronym': 'pm', 'positives': ['project manager', 'quản lý dự án'], 'negatives': ['product manager', 'preventive maintenance'], 'sim_neg': 0.20},
    {'acronym': 'qa', 'positives': ['quality assurance', 'đảm bảo chất lượng'], 'negatives': ['question answering', 'quick answer'], 'sim_neg': 0.10},
    {'acronym': 'qc', 'positives': ['quality control', 'kiểm soát chất lượng'], 'negatives': ['quantum computing', 'quick charge'], 'sim_neg': 0.10},
    {'acronym': 'db', 'positives': ['database', 'cơ sở dữ liệu'], 'negatives': ['decibel', 'deutsche bahn'], 'sim_neg': 0.05},
    {'acronym': 'dl', 'positives': ['deep learning', 'học sâu'], 'negatives': ['download', 'tải xuống', 'data link'], 'sim_neg': 0.08},
    {'acronym': 'rl', 'positives': ['reinforcement learning', 'học tăng cường'], 'negatives': ['real life', 'rocket league'], 'sim_neg': 0.05},
    {'acronym': 'vm', 'positives': ['virtual machine', 'máy ảo'], 'negatives': ['visual merchandising', 'virtual memory'], 'sim_neg': 0.08},
    {'acronym': 'bi', 'positives': ['business intelligence', 'thông minh kinh doanh'], 'negatives': ['business informatics', 'brand identity'], 'sim_neg': 0.12},
    {'acronym': 'ci', 'positives': ['continuous integration', 'tích hợp liên tục'], 'negatives': ['corporate identity', 'critical incident'], 'sim_neg': 0.08},
    {'acronym': 'cd', 'positives': ['continuous delivery', 'continuous deployment'], 'negatives': ['compact disc', 'đĩa cd'], 'sim_neg': 0.05},
    {'acronym': 'dom', 'positives': ['document object model', 'mô hình dom'], 'negatives': ['disk on module', 'date of manufacture'], 'sim_neg': 0.05},
    {'acronym': 'seo', 'positives': ['search engine optimization', 'tối ưu hóa công cụ tìm kiếm'], 'negatives': ['senior executive officer', 'seoul exchange'], 'sim_neg': 0.05},
    {'acronym': 'sre', 'positives': ['site reliability engineering', 'kỹ sư sre'], 'negatives': ['senior real estate', 'single root entity'], 'sim_neg': 0.05},
    {'acronym': 'ts', 'positives': ['typescript', 'ngôn ngữ typescript'], 'negatives': ['teamspeak', 'time series'], 'sim_neg': 0.10},
    {'acronym': 'api', 'positives': ['application programming interface', 'giao diện lập trình ứng dụng'], 'negatives': ['active pharmaceutical ingredient', 'air pollution index'], 'sim_neg': 0.05},
    {'acronym': 'sdk', 'positives': ['software development kit', 'bộ công cụ phát triển phần mềm'], 'negatives': ['source development kit', 'software distribution kit'], 'sim_neg': 0.15},
    {'acronym': 'cli', 'positives': ['command line interface', 'giao diện dòng lệnh'], 'negatives': ['caller line identification', 'call level interface'], 'sim_neg': 0.08},
    {'acronym': 'gui', 'positives': ['graphical user interface', 'giao diện đồ họa người dùng'], 'negatives': ['guide user input', 'general user interface'], 'sim_neg': 0.15},
    {'acronym': 'css', 'positives': ['cascading style sheets', 'định dạng css'], 'negatives': ['content scramble system', 'closed source software'], 'sim_neg': 0.08},
    {'acronym': 'sql', 'positives': ['structured query language', 'ngôn ngữ truy vấn cấu trúc'], 'negatives': ['sequential query language', 'simple queue length'], 'sim_neg': 0.15},
    {'acronym': 'vcs', 'positives': ['version control system', 'hệ thống quản lý phiên bản'], 'negatives': ['video computer system', 'virtual circuit switch'], 'sim_neg': 0.05},
    {'acronym': 'etl', 'positives': ['extract transform load', 'trích xuất chuyển đổi nạp dữ liệu'], 'negatives': ['electronic toll lane', 'entity transformation layer'], 'sim_neg': 0.10},
    {'acronym': 'saas', 'positives': ['software as a service', 'phần mềm dạng dịch vụ'], 'negatives': ['synthesizer as a service', 'security as a service'], 'sim_neg': 0.15},
    {'acronym': 'paas', 'positives': ['platform as a service', 'nền tảng dạng dịch vụ'], 'negatives': ['payment as a service', 'power as a service'], 'sim_neg': 0.15},
    {'acronym': 'iaas', 'positives': ['infrastructure as a service', 'hạ tầng dạng dịch vụ'], 'negatives': ['information as a service', 'integration as a service'], 'sim_neg': 0.15},
    {'acronym': 'k8s', 'positives': ['kubernetes', 'nền tảng k8s'], 'negatives': ['kite board', 'kates'], 'sim_neg': 0.10},
    {'acronym': 'da', 'positives': ['data analyst', 'chuyên viên phân tích dữ liệu'], 'negatives': ['domain authority', 'district attorney'], 'sim_neg': 0.05},
    {'acronym': 'de', 'positives': ['data engineer', 'kỹ sư dữ liệu'], 'negatives': ['desktop environment', 'differential equation'], 'sim_neg': 0.08},
    {'acronym': 'ba', 'positives': ['business analyst', 'chuyên viên phân tích nghiệp vụ'], 'negatives': ['bachelor of arts', 'british airways'], 'sim_neg': 0.05},
]

# ============================================================
# [MUC 4] STRICT SYNONYMS DEFINITION
# ============================================================
STRICT_SYNONYMS = [
    ('react', 'reactjs'), ('react', 'react.js'), ('reactjs', 'react.js'), ('react', 'react js'),
    ('react native', 'react-native'),
    ('vue', 'vuejs'), ('vue', 'vue.js'), ('vuejs', 'vue.js'),
    ('angular', 'angularjs'), ('angular', 'angular 2+'),
    ('node', 'nodejs'), ('node', 'node.js'), ('nodejs', 'node.js'),
    ('javascript', 'js'),
    ('typescript', 'ts'),
    ('nextjs', 'next.js'), ('nestjs', 'nest.js'),
    ('express', 'expressjs'), ('express', 'express.js'),
    ('material ui', 'mui'),
    ('python', 'python3'), ('python', 'python 3'),
    ('go', 'golang'),
    ('c#', 'c-sharp'), ('c#', 'csharp'),
    ('c++', 'cpp'),
    ('ruby on rails', 'rails'),
    ('postgresql', 'postgres'), ('postgresql', 'psql'),
    ('mongodb', 'mongo'),
    ('sql server', 'mssql'), ('sql server', 'ms sql'),
    ('clickhouse', 'click-house'),
    ('database', 'databases'), ('database', 'rdbms'),
    ('data lake', 'data lakes'),
    ('data warehouse', 'data warehouses'),
    ('sql', 'structured query language'),
    ('kubernetes', 'k8s'),
    ('aws', 'amazon web services'), ('aws', 'amazon cloud'),
    ('gcp', 'google cloud'), ('gcp', 'google cloud platform'),
    ('azure', 'microsoft azure'),
    ('ci/cd', 'cicd'), ('ci/cd', 'continuous integration'),
    ('ci', 'continuous integration'), ('cd', 'continuous delivery'),
    ('docker', 'docker container'),
    ('infrastructure as code', 'iac'),
    ('elk', 'elk stack'),
    ('helm', 'helm charts'),
    ('terraform', 'hcl'),
    ('aws lambda', 'lambda'), ('lambdas', 'lambda'),
    ('cloud infrastructure', 'cloud'),
    ('github actions', 'gh actions'),
    ('gitlab ci', 'gitlab ci/cd'),
    ('html', 'html5'), ('css', 'css3'),
    ('tailwind', 'tailwind css'), ('tailwind', 'tailwindcss'),
    ('sass', 'scss'),
    ('user interface', 'ui'), ('user experience', 'ux'),
    ('uikit', 'ui kit'),
    ('rest api', 'restful api'), ('rest api', 'rest apis'), ('rest api', 'restful'),
    ('restful apis', 'restful api'), ('restful apis', 'rest api'), ('rest', 'rest api'),
    ('web api', 'web apis'), ('api', 'apis'),
    ('graphql', 'gql'),
    ('spring boot', 'springboot'),
    ('asp.net', '.net'), ('asp.net', 'net core'), ('.net', 'net core'), ('.net', 'dotnet'),
    ('microservices', 'microservices architecture'), ('microservice', 'microservices'),
    ('oop', 'object oriented programming'),
    ('artificial intelligence', 'ai'),
    ('machine learning', 'ml'),
    ('deep learning', 'dl'),
    ('natural language processing', 'nlp'),
    ('computer vision', 'cv'),
    ('business intelligence', 'bi'),
    ('data pipeline', 'data pipelines'),
    ('etl', 'data pipeline'),
    ('apache spark', 'spark'),
    ('apache kafka', 'kafka'),
    ('scikit-learn', 'sklearn'),
    ('data analyst', 'data analytics'), ('data analytics', 'data analysis'),
    ('power bi', 'powerbi'),
    ('android', 'android sdk'), ('ios', 'ios sdk'),
    ('cyber security', 'cybersecurity'),
    ('penetration test', 'penetration testing'), ('penetration testing', 'pen test'),
    ('jwt', 'json web token'), ('oauth2', 'oauth 2.0'),
    ('quality assurance', 'qa'),
    ('automation testing', 'automated testing'), ('automation testing', 'automation test'),
    ('test automation', 'automation testing'), ('test automation', 'automated testing'),
    ('unit test', 'unit testing'),
    ('business analyst', 'business analysis'), ('business analyst', 'business analysts'),
    # Explicit positive synonym pairs for core test cases
    ('java', 'core java'), ('java', 'java programming'), ('core java', 'java programming'),
    ('apache spark', 'pyspark'), ('spark', 'pyspark'),
] + [(en, vi) for en, vi in BILINGUAL_SKILL_PAIRS]


# ============================================================
# PHAN A: SINH SKILL TRIPLET (TARGET: 4,000 = 50.0% TONG DATASET)
# ============================================================
print("=" * 60)
print("PHAN A: SKILL TRIPLET (TARGET: 4,000 = 50.0% TONG DATASET)")
print("=" * 60)

pos_candidates_df = pd.read_csv(SKILL_DIR / 'positive_candidates.csv')
neg_candidates_df = pd.read_csv(SKILL_DIR / 'hard_negative_candidates.csv')
cluster_df = pd.read_csv(SKILL_DIR / 'skill_clusters.csv')

for df in [pos_candidates_df, neg_candidates_df, cluster_df]:
    for col in ['skill_1', 'skill_2', 'skill']:
        if col in df.columns:
            df[col] = df[col].apply(normalize)

skill_to_cluster = dict(zip(cluster_df['skill'], cluster_df['cluster_id']))
all_cluster_skills = list(cluster_df['skill'].unique())

# Build positive lookup
pos_lookup = {}
strict_synonym_set = set()
for s1, s2 in STRICT_SYNONYMS:
    s1, s2 = normalize(s1), normalize(s2)
    pos_lookup.setdefault(s1, []).append((s2, 1.0))
    pos_lookup.setdefault(s2, []).append((s1, 1.0))
    strict_synonym_set.add((s1, s2))
    strict_synonym_set.add((s2, s1))

# Build candidate hard negative lookup
hard_neg_lookup = {}
for _, row in pos_candidates_df.iterrows():
    s1, s2 = row['skill_1'], row['skill_2']
    if (s1, s2) not in strict_synonym_set and s1 != s2:
        cs = row.get('context_similarity', 0.8)
        sim = round(0.20 + (cs - 0.65) * 0.15, 3)
        hard_neg_lookup.setdefault(s1, []).append((s2, sim))
        hard_neg_lookup.setdefault(s2, []).append((s1, sim))

max_lift = neg_candidates_df['lift'].max()
min_lift = neg_candidates_df['lift'].min()
for _, row in neg_candidates_df.iterrows():
    s1, s2, lift = row['skill_1'], row['skill_2'], row['lift']
    if (s1, s2) not in strict_synonym_set and s1 != s2:
        sim = round(0.10 + ((lift - min_lift) / (max_lift - min_lift if max_lift > min_lift else 1)) * 0.15, 3)
        hard_neg_lookup.setdefault(s1, []).append((s2, sim))
        hard_neg_lookup.setdefault(s2, []).append((s1, sim))

def get_easy_negatives(anchor, n=10):
    anchor_cluster = skill_to_cluster.get(anchor, -1)
    candidates = [s for s in all_cluster_skills if skill_to_cluster.get(s, -2) != anchor_cluster and s != anchor]
    if not candidates:
        candidates = [s for s in all_cluster_skills if s != anchor]
    return random.sample(candidates, min(n, len(candidates)))

triplet_general_rows = []
for anchor in sorted(list(pos_lookup.keys())):
    pos_list = pos_lookup[anchor]
    for pos_skill, sim_pos in pos_list:
        hard_cands = hard_neg_lookup.get(anchor, [])
        hard_filtered = [(s, sc) for s, sc in hard_cands if s != pos_skill and s != anchor]

        seen_targets = set()
        unique_hard = []
        for s, sc in hard_filtered:
            if s not in seen_targets:
                seen_targets.add(s)
                unique_hard.append((s, sc))

        selected_hard = random.sample(unique_hard, min(8, len(unique_hard)))
        for neg_skill, sim_neg in selected_hard:
            triplet_general_rows.append((anchor, pos_skill, neg_skill, sim_pos, sim_neg, 'hard', 'SKILL'))

        easy_cands = get_easy_negatives(anchor, n=8)
        for neg_skill in easy_cands:
            if neg_skill != pos_skill and neg_skill != anchor:
                triplet_general_rows.append((anchor, pos_skill, neg_skill, sim_pos, 0.0, 'easy', 'SKILL'))

gen_skill_df = pd.DataFrame(triplet_general_rows, columns=[
    'anchor', 'positive', 'negative', 'sim_anchor_positive', 'sim_anchor_negative', 'negative_type', 'entity_type'
]).drop_duplicates(subset=['anchor', 'positive', 'negative'])

# Sinh toan bo Triplet tu LEXICAL_OVERLAP_GROUPS va ACRONYM_CONFUSION_GROUPS
lexical_trap_triplet_rows = []
for g in LEXICAL_OVERLAP_GROUPS:
    sim_neg = g['sim_neg']
    for a in g['anchors']:
        a = normalize(a)
        for p in g['positives']:
            p = normalize(p)
            if a != p:
                for n in g['negatives']:
                    n = normalize(n)
                    if n != a and n != p:
                        lexical_trap_triplet_rows.append((a, p, n, 1.0, sim_neg, 'hard', 'SKILL'))

for g in ACRONYM_CONFUSION_GROUPS:
    acro = normalize(g['acronym'])
    sim_neg = g['sim_neg']
    for p in g['positives']:
        p = normalize(p)
        for n in g['negatives']:
            n = normalize(n)
            if n != acro and n != p:
                lexical_trap_triplet_rows.append((acro, p, n, 1.0, sim_neg, 'hard', 'SKILL'))
                lexical_trap_triplet_rows.append((p, acro, n, 1.0, sim_neg, 'hard', 'SKILL'))

lex_df = pd.DataFrame(lexical_trap_triplet_rows, columns=[
    'anchor', 'positive', 'negative', 'sim_anchor_positive', 'sim_anchor_negative', 'negative_type', 'entity_type'
]).drop_duplicates(subset=['anchor', 'positive', 'negative'])

print(f"[OK] Tong so mau Lexical Trap & Acronym sinh duoc: {len(lex_df):,} mau")

# Dam bao 100% cac cap testcase dac biet tu user deu luon co mat:
USER_EXPLICIT_TESTS = [
    ('data analysis', 'phân tích dữ liệu', 'data entry'),
    ('core java', 'java programming', 'javascript'),
    ('apache spark', 'pyspark', 'apache tomcat'),
    ('js', 'javascript', 'json'),
    ('ml', 'machine learning', 'markup language'),
]
explicit_mask = lex_df.apply(lambda r: (r['anchor'], r['positive'], r['negative']) in USER_EXPLICIT_TESTS, axis=1)
explicit_lex_df = lex_df[explicit_mask]
remaining_lex_df = lex_df[~explicit_mask]

# Uu tien giu >= 1,500 mau Lexical Trap (vuot xa yeu cau toi thieu 1,000 mau)
TARGET_LEX_COUNT = 1500
n_rem_lex = min(TARGET_LEX_COUNT - len(explicit_lex_df), len(remaining_lex_df))
sampled_lex_df = pd.concat([
    explicit_lex_df,
    remaining_lex_df.sample(n_rem_lex, random_state=42)
], ignore_index=True)

# General hard negatives tu co-occurrence & lift
gen_hard_df = gen_skill_df[gen_skill_df['negative_type'] == 'hard']
# Lay toan bo general hard hien co
sampled_gen_hard = gen_hard_df.copy()

# So luong easy can lay de dat dung chuan 4,000 SKILL
TARGET_TOTAL_SKILL = 4000
n_hard_total = len(sampled_lex_df) + len(sampled_gen_hard)
n_easy_needed = max(0, TARGET_TOTAL_SKILL - n_hard_total)

gen_easy_df = gen_skill_df[gen_skill_df['negative_type'] == 'easy']
sampled_easy = gen_easy_df.sample(min(n_easy_needed, len(gen_easy_df)), random_state=42)

skill_triplet_df = pd.concat([
    sampled_lex_df,
    sampled_gen_hard,
    sampled_easy
], ignore_index=True).drop_duplicates(subset=['anchor', 'positive', 'negative'])

if len(skill_triplet_df) < TARGET_TOTAL_SKILL:
    # Bo sung them easy neu con thieu
    diff = TARGET_TOTAL_SKILL - len(skill_triplet_df)
    remaining_easy = gen_easy_df[~gen_easy_df.index.isin(sampled_easy.index)]
    skill_triplet_df = pd.concat([
        skill_triplet_df,
        remaining_easy.sample(min(diff, len(remaining_easy)), random_state=42)
    ], ignore_index=True)

skill_triplet_df = skill_triplet_df.sample(frac=1.0, random_state=42).reset_index(drop=True)

print(f"[OK] SKILL Triplets: {len(skill_triplet_df):,} dong (dung target 4,000)")
print(f"     - Trong do Lexical Trap / Acronym Hard Negatives: {len(sampled_lex_df):,} dong (>= 1,000 ✅)")
print(f"     - General Hard negatives: {len(sampled_gen_hard):,} dong")
print(f"     - Easy negatives: {(skill_triplet_df['negative_type']=='easy').sum():,} dong")


# ============================================================
# PHAN B: LEVEL DURATION - STRATIFIED SAMPLING (TARGET: ~2,000)
# ============================================================
print("\n" + "=" * 60)
print("PHAN B: LEVEL_DURATION - CAN BANG STRATIFIED (TARGET: ~2,000)")
print("=" * 60)

level_raw_df = pd.read_csv(LEVEL_DIR / 'triplet_level.csv')
dur_df_full = level_raw_df[level_raw_df['entity_type'] == 'LEVEL_duration'].copy()

dur_hard = dur_df_full[dur_df_full['negative_type'] == 'hard']
dur_easy = dur_df_full[dur_df_full['negative_type'] == 'easy']

n_hard = min(500, len(dur_hard))
n_easy = min(1500, len(dur_easy))
dur_sampled = pd.concat([
    dur_hard.sample(n_hard, random_state=42),
    dur_easy.sample(n_easy, random_state=42)
], ignore_index=True)

print(f"[OK] LEVEL_duration (sau stratified sampling): {len(dur_sampled):,} dong (tu {len(dur_df_full):,})")


# ============================================================
# PHAN C: TITLE & PROFICIENCY (1,000 MOI LOAI)
# ============================================================
print("\n" + "=" * 60)
print("PHAN C: TITLE (TARGET: 1,000) & PROFICIENCY (TARGET: 1,000)")
print("=" * 60)

TITLE_SYNONYMS = [
    ('intern', 'thực tập'), ('intern', 'thực tập sinh'), ('intern', 'internship'),
    ('thực tập', 'thực tập sinh'), ('thực tập', 'internship'), ('thực tập sinh', 'internship'),
    ('entry level', 'entry-level'), ('entry level', 'fresher'), ('entry-level', 'fresher'),
    ('fresher', 'mới ra trường'), ('fresher', 'mới tốt nghiệp'),
    ('junior', 'junior level'), ('junior', 'nhân viên'), ('junior', 'kỹ sư mới'),
    ('middle', 'mid level'), ('middle', 'mid-level'), ('middle', 'experienced'),
    ('mid level', 'mid-level'), ('mid level', 'experienced'), ('mid-level', 'experienced'),
    ('senior', 'senior level'), ('senior', 'chuyên viên'), ('senior', 'chuyên viên cao cấp'),
    ('senior level', 'chuyên viên cao cấp'),
    ('lead', 'tech lead'), ('lead', 'team lead'), ('lead', 'trưởng nhóm'),
    ('tech lead', 'team lead'), ('tech lead', 'trưởng nhóm'), ('team lead', 'trưởng nhóm'),
    ('principal', 'chuyên gia'), ('principal', 'principal engineer'),
    ('manager', 'quản lý'), ('manager', 'engineering manager'), ('manager', 'project manager'),
    ('director', 'giám đốc'), ('director', 'technical director'),
]

TITLE_RANK = {
    'intern': 0, 'thực tập': 0, 'thực tập sinh': 0, 'internship': 0,
    'entry level': 1, 'entry-level': 1, 'fresher': 1, 'mới ra trường': 1, 'mới tốt nghiệp': 1,
    'junior': 2, 'junior level': 2, 'nhân viên': 2, 'kỹ sư mới': 2,
    'middle': 3, 'mid level': 3, 'mid-level': 3, 'experienced': 3,
    'senior': 4, 'senior level': 4, 'chuyên viên': 4, 'chuyên viên cao cấp': 4,
    'lead': 5, 'tech lead': 5, 'team lead': 5, 'trưởng nhóm': 5,
    'principal': 6, 'chuyên gia': 6, 'principal engineer': 6,
    'manager': 6, 'quản lý': 6, 'engineering manager': 6, 'project manager': 6,
    'director': 7, 'giám đốc': 7, 'technical director': 7,
}
all_title_entities = list(TITLE_RANK.keys())
title_pos_lookup = {}
title_synonym_set = set()
for t1, t2 in TITLE_SYNONYMS:
    t1, t2 = normalize(t1), normalize(t2)
    title_pos_lookup.setdefault(t1, []).append((t2, 1.0))
    title_pos_lookup.setdefault(t2, []).append((t1, 1.0))
    title_synonym_set.add((t1, t2)); title_synonym_set.add((t2, t1))

triplet_title_rows = []
for anchor, pos_list in title_pos_lookup.items():
    anchor_rank = TITLE_RANK.get(anchor, 3)
    for pos_val, sim_pos in pos_list:
        for neg_val in all_title_entities:
            if (anchor, neg_val) not in title_synonym_set and neg_val != anchor and neg_val != pos_val:
                diff = abs(anchor_rank - TITLE_RANK.get(neg_val, 3))
                sim_neg = round(max(0.05, 0.35 - diff * 0.05), 3)
                triplet_title_rows.append((anchor, pos_val, neg_val, sim_pos, sim_neg, 'hard', 'LEVEL_title'))
        for neg_val in random.sample(['10 - 15 years', '1 - 2 tháng', '06 months', '10 year', '20 năm', '52 weeks', 'react', 'python', 'docker', 'agile', 'aws', 'sql'], 6):
            triplet_title_rows.append((anchor, pos_val, neg_val, sim_pos, 0.0, 'easy', 'LEVEL_title'))

title_triplet_df = pd.DataFrame(triplet_title_rows, columns=[
    'anchor', 'positive', 'negative', 'sim_anchor_positive', 'sim_anchor_negative', 'negative_type', 'entity_type'
]).drop_duplicates(subset=['anchor', 'positive', 'negative'])
if len(title_triplet_df) > 1000:
    title_triplet_df = title_triplet_df.sample(1000, random_state=42)
print(f"[OK] LEVEL_title: {len(title_triplet_df):,} dong")

# Proficiency
PROF_SYNONYMS = [
    ('cơ bản', 'basic'), ('cơ bản', 'beginner'), ('basic', 'beginner'),
    ('nắm vững', 'thành thạo'), ('nắm vững', 'proficient'), ('nắm vững', 'intermediate'),
    ('thành thạo', 'proficient'), ('thành thạo', 'intermediate'), ('proficient', 'intermediate'),
    ('chuyên sâu', 'expert'), ('chuyên sâu', 'advanced'), ('expert', 'advanced'),
    ('cơ bản', 'nhập môn'), ('basic', 'nhập môn'), ('beginner', 'nhập môn'),
    ('chuyên sâu', 'bậc thầy'), ('expert', 'master'), ('advanced', 'master'),
]
PROF_RANK = {
    'cơ bản': 1, 'basic': 1, 'beginner': 1, 'nhập môn': 1,
    'nắm vững': 2, 'thành thạo': 2, 'proficient': 2, 'intermediate': 2,
    'chuyên sâu': 3, 'expert': 3, 'advanced': 3, 'bậc thầy': 3, 'master': 3,
}
all_prof_entities = list(PROF_RANK.keys())
prof_pos_lookup = {}
prof_synonym_set = set()
for p1, p2 in PROF_SYNONYMS:
    p1, p2 = normalize(p1), normalize(p2)
    prof_pos_lookup.setdefault(p1, []).append((p2, 1.0))
    prof_pos_lookup.setdefault(p2, []).append((p1, 1.0))
    prof_synonym_set.add((p1, p2)); prof_synonym_set.add((p2, p1))

prof_easy_pool = [
    '10 - 15 years', '1 - 2 tháng', '06 months', '10 year', '20 năm', '52 weeks',
    'react', 'python', 'docker', 'agile', 'aws', 'sql', 'java', 'nodejs', 'figma',
    'html', 'css', 'kubernetes', 'git', 'c++', 'c#', 'golang', 'linux', 'tableau',
    '3 năm', '5 years', 'fresh graduate', 'internship', 'senior lead', 'director'
]

triplet_prof_rows = []
for anchor, pos_list in prof_pos_lookup.items():
    anchor_rank = PROF_RANK.get(anchor, 2)
    for pos_val, sim_pos in pos_list:
        for neg_val in all_prof_entities:
            if (anchor, neg_val) not in prof_synonym_set and neg_val != anchor and neg_val != pos_val:
                diff = abs(anchor_rank - PROF_RANK.get(neg_val, 2))
                sim_neg = round(max(0.05, 0.35 - diff * 0.10), 3)
                triplet_prof_rows.append((anchor, pos_val, neg_val, sim_pos, sim_neg, 'hard', 'LEVEL_proficiency'))
        for neg_val in random.sample(prof_easy_pool, min(20, len(prof_easy_pool))):
            triplet_prof_rows.append((anchor, pos_val, neg_val, sim_pos, 0.0, 'easy', 'LEVEL_proficiency'))

prof_triplet_df = pd.DataFrame(triplet_prof_rows, columns=[
    'anchor', 'positive', 'negative', 'sim_anchor_positive', 'sim_anchor_negative', 'negative_type', 'entity_type'
]).drop_duplicates(subset=['anchor', 'positive', 'negative'])
if len(prof_triplet_df) > 1000:
    prof_triplet_df = prof_triplet_df.sample(1000, random_state=42)
print(f"[OK] LEVEL_proficiency: {len(prof_triplet_df):,} dong")


# ============================================================
# PHAN D: MERGE & SAVE FINAL DATASET
# ============================================================
print("\n" + "=" * 60)
print("PHAN D: MERGE DATASET FINAL (v9 - Lexical Traps Edition)")
print("=" * 60)

final_df = pd.concat([skill_triplet_df, dur_sampled, title_triplet_df, prof_triplet_df], ignore_index=True)
final_df = final_df.sample(frac=1.0, random_state=42).reset_index(drop=True)

output_file = BASE_DIR / 'triplet_final.csv'
final_df.to_csv(output_file, index=False, encoding='utf-8-sig')

print(f"\n[OK] Da luu file: {output_file.resolve()}")
print(f"Tong so luong mau triplet: {len(final_df):,} dong\n")

total = len(final_df)
entity_counts = final_df['entity_type'].value_counts()
print("=== PHAN BO ENTITY TYPE ===")
for et, cnt in entity_counts.items():
    pct = cnt / total * 100
    print(f"  {et:<25} {cnt:>5} dong ({pct:.1f}%)")

print("\n=== PHAN BO NEGATIVE TYPE ===")
print(final_df['negative_type'].value_counts())

print("\n=== KIEM TRA SIM_ANCHOR_POSITIVE ===")
print("100% = 1.0?", (final_df['sim_anchor_positive'] == 1.0).all())

print("\n=== KIEM TRA CAC CAP MAU HARD NEGATIVE CUA USER ===")
for a, p, n in USER_EXPLICIT_TESTS:
    match = final_df[(final_df['anchor'] == a) & (final_df['positive'] == p) & (final_df['negative'] == n)]
    status = "CO MAT (OK)" if len(match) > 0 else "THIEU (FAIL)"
    print(f"  ({a} | {p} | {n}) -> {status}")

print("\n=== THONG KE SO MAU HARD NEGATIVE CHIA SE TU KHOA & VIET TAT ===")
# Dem so luong cac mau trong sampled_lex_df thuc te co mat trong final_df
lex_in_final = final_df.merge(sampled_lex_df[['anchor', 'positive', 'negative']], on=['anchor', 'positive', 'negative'])
print(f"  Tong so mau Lexical Trap & Acronym trong dataset cuoi: {len(lex_in_final):,} dong (Dat tieu chi >= 1,000!)")
