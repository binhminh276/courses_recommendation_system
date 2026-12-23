import torch
from sentence_transformers import SentenceTransformer, util

class EmbeddingStore:
    def __init__(self, model_path: str):
        # Nạp mô hình Fine-tuned từ thư mục, KHÔNG train lại ở bước này
        print(f">> Đang nạp mô hình embedding từ: {model_path}")
        self.model = SentenceTransformer(model_path)
        self.catalog_embeddings = None
        self.catalog_ids = []

    def encode(self, text: str) -> torch.Tensor:
        """Mã hóa chuỗi văn bản thành vector ngữ nghĩa"""
        return self.model.encode(text, convert_to_tensor=True)

    def add_to_catalog(self, node_id: str, text: str):
        """Thêm vector của kỹ năng chuẩn (Canonical Key) vào không gian nhớ"""
        vector = self.encode(text).unsqueeze(0)
        self.catalog_ids.append(node_id)
        
        if self.catalog_embeddings is None:
            self.catalog_embeddings = vector
        else:
            self.catalog_embeddings = torch.cat((self.catalog_embeddings, vector), dim=0)

    def search_top_1(self, query_vector: torch.Tensor):
        """Tìm kiếm node có ngữ nghĩa gần nhất trong Master Registry"""
        if self.catalog_embeddings is None:
            return None, 0.0
            
        # Tính ma trận Cosine Similarity
        sims = util.cos_sim(query_vector, self.catalog_embeddings)[0]
        max_idx = torch.argmax(sims).item()
        
        return self.catalog_ids[max_idx], sims[max_idx].item()