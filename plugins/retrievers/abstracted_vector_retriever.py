"""
向量检索器抽象
基于FAISS和Sentence Transformers实现，支持多种索引类型和向量处理技术
"""

import copy
from collections import defaultdict
from typing import List, Union, Dict, Any, Optional, Tuple
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from sklearn.preprocessing import normalize as sk_normalize


class VectorProcessor:
    """向量处理器，负责文本编码、白化和归一化"""

    def __init__(
        self,
        model: SentenceTransformer,
        use_whitening: bool = False,
        whitening_dim: int = 128,
        normalize: bool = False
    ):
        self.model = model
        self.use_whitening = use_whitening
        self.whitening_dim = whitening_dim
        self.normalize = normalize
        self.whitening_model = None

    def encode(self, texts: Union[List[str], np.ndarray]) -> np.ndarray:
        """将文本编码为向量"""
        if not texts:
            raise ValueError("输入文本列表不能为空")

        # 批量编码
        vectors = self.model.encode(
            sentences=texts,
            batch_size=64,
            device='cuda' if self.model.device.type == 'cuda' else 'cpu'
        )

        # 白化处理
        if self.use_whitening:
            vectors = self._apply_whitening(vectors)

        # 归一化处理
        if self.normalize:
            vectors = self._normalize_vectors(vectors)

        return vectors.astype(np.float32)

    def _apply_whitening(self, vectors: np.ndarray) -> np.ndarray:
        """向量白化处理，改善向量质量"""
        if self.whitening_model is None:
            self.whitening_model = VecsWhitening(n_components=self.whitening_dim)
            self.whitening_model.fit(vectors)

        return self.whitening_model.transform(vectors)

    @staticmethod
    def _normalize_vectors(vectors: np.ndarray) -> np.ndarray:
        """向量归一化"""
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1, norms)
        return vectors / norms


class VecsWhitening:
    """向量白化类，用于解决向量空间坍缩问题"""

    def __init__(self, n_components: int):
        self.n_components = n_components
        self.kernel = None
        self.bias = None
        self.origin_dim = None

    def fit(self, vecs: np.ndarray):
        """训练白化模型"""
        self.origin_dim = vecs.shape[1]
        if self.origin_dim >= self.n_components:
            mu = vecs.mean(axis=0, keepdims=True)
            cov = np.cov(vecs.T)
            u, s, vh = np.linalg.svd(cov)
            W = np.dot(u, np.diag(1 / np.sqrt(s)))
            self.kernel = W[:, :self.n_components]
            self.bias = -mu
        else:
            raise ValueError("n_components必须小于等于原始向量维度")

    def transform(self, vecs: np.ndarray) -> np.ndarray:
        """应用白化变换"""
        if self.kernel is not None and self.bias is not None:
            if vecs.shape[1] == self.kernel.shape[0]:
                return (vecs + self.bias).dot(self.kernel)
            else:
                raise ValueError("向量维度与白化模型不匹配")
        else:
            raise ValueError("白化模型未训练")


class IndexBuilder:
    """FAISS索引构建器"""

    METRIC_MAP = {
        'cos': faiss.METRIC_INNER_PRODUCT,
        'l1': faiss.METRIC_L1,
        'l2': faiss.METRIC_L2,
        'l_inf': faiss.METRIC_Linf,
        'brayCurtis': faiss.METRIC_BrayCurtis,
        'canberra': faiss.METRIC_Canberra,
        'jensen_shannon': faiss.METRIC_JensenShannon
    }

    @classmethod
    def build(
        cls,
        dimension: int,
        index_type: str = 'Flat',
        metric: str = 'cos'
    ) -> faiss.Index:
        """构建FAISS索引"""
        metric_value = cls._get_metric_value(metric)

        if 'hnsw' in index_type.lower() and ',' not in index_type:
            # HNSW索引
            hnsw_size = cls._extract_hnsw_size(index_type)
            index = faiss.IndexHNSWFlat(dimension, hnsw_size, metric_value)
        else:
            # 其他索引类型
            index = faiss.index_factory(dimension, index_type, metric_value)

        index.verbose = True
        return index

    @staticmethod
    def _get_metric_value(metric: str) -> int:
        """获取度量方式对应的FAISS常量"""
        if metric not in IndexBuilder.METRIC_MAP:
            supported = ', '.join(IndexBuilder.METRIC_MAP.keys())
            raise ValueError(f"不支持的度量方式: '{metric}'，支持: [{supported}]")
        return IndexBuilder.METRIC_MAP[metric]

    @staticmethod
    def _extract_hnsw_size(index_type: str) -> int:
        """从索引类型字符串中提取HNSW大小参数"""
        try:
            return int(index_type.lower().split('hnsw')[-1])
        except (ValueError, IndexError):
            raise ValueError(f"无法从 '{index_type}' 中提取HNSW参数")


class VectorRetriever:
    """向量检索器抽象类

    支持功能：
    1. 基于Sentence Transformers的文本编码
    2. FAISS向量索引（支持多种索引类型）
    3. 向量白化和归一化
    4. 增量文档更新
    5. 多种相似度度量方式
    """

    def __init__(
        self,
        model_path: str,
        documents: List[Dict[str, Any]],
        index_type: str = 'Flat',
        metric: str = 'cos',
        use_whitening: bool = False,
        whitening_dim: int = 128,
        **kwargs
    ):
        self.documents = documents
        self.model_path = model_path
        self.index_type = index_type
        self.metric = metric

        # 初始化句子嵌入模型
        self.model = SentenceTransformer(model_path, device="cuda")

        # 初始化向量处理器
        normalize = (metric == 'cos')
        self.vector_processor = VectorProcessor(
            model=self.model,
            use_whitening=use_whitening,
            whitening_dim=whitening_dim,
            normalize=normalize
        )

        # 索引相关属性
        self.index: Optional[faiss.Index] = None
        self.vectors: Optional[np.ndarray] = None
        self.sentences: List[str] = []
        self.vector_dim: Optional[int] = None

        # 构建索引
        self._build_index()

    def _build_index(self):
        """构建向量索引"""
        # 提取句子内容
        self.sentences = [doc.get("content", "") for doc in self.documents]

        # 向量化
        self.vectors = self.vector_processor.encode(self.sentences)
        self.vector_dim = self.vectors.shape[1]

        # 构建索引
        self.index = IndexBuilder.build(
            dimension=self.vector_dim,
            index_type=self.index_type,
            metric=self.metric
        )

        # 训练索引（如果需要）
        if not self.index.is_trained:
            self.index.train(self.vectors)

        # 添加向量到索引
        self.index.add(self.vectors)

    def search(
        self,
        queries: Union[str, List[str]],
        top_k: int = 5
    ) -> List[List[Dict[str, Any]]]:
        """
        执行向量检索

        Args:
            queries: 查询文本或列表
            top_k: 返回结果数量

        Returns:
            检索结果列表
        """
        if isinstance(queries, str):
            queries = [queries]

        if not queries:
            return []

        # 编码查询向量
        query_vectors = self.vector_processor.encode(queries)

        # 执行检索
        distances, indices = self.index.search(query_vectors, top_k)

        # 构建结果
        results = []
        for query, dist_row, idx_row in zip(queries, distances, indices):
            query_results = []
            for score, idx in zip(dist_row, idx_row):
                if idx < 0 or idx >= len(self.documents):
                    continue

                doc = copy.deepcopy(self.documents[idx])
                doc["score"] = round(float(score), 4)
                query_results.append(doc)

            results.append(query_results)

        return results

    def add_documents(self, new_documents: List[Dict[str, Any]]):
        """
        增量添加文档

        Args:
            new_documents: 新文档列表
        """
        if not new_documents:
            return

        # 提取新文档内容并编码
        new_sentences = [doc.get("content", "") for doc in new_documents]
        new_vectors = self.vector_processor.encode(new_sentences)

        # 构建现有文档查找表
        existing_qid_map = defaultdict(list)
        target_qids = {doc.get("meta", {}).get("question_id")
                      for doc in new_documents} - {None}

        if target_qids:
            for idx, doc in enumerate(self.documents):
                q_id = doc.get("meta", {}).get("question_id")
                if q_id in target_qids and doc.get("meta", {}).get("is_delete") != 1:
                    existing_qid_map[q_id].append(idx)

        # 处理新文档逻辑
        current_doc_len = len(self.documents)
        for i, new_doc in enumerate(new_documents):
            new_doc["id"] = current_doc_len + i
            q_id = new_doc.get("meta", {}).get("question_id")

            # 标记旧文档为删除状态
            if q_id in existing_qid_map:
                for old_index in existing_qid_map[q_id]:
                    self.documents[old_index]["meta"]["is_delete"] = 1
                del existing_qid_map[q_id]

        # 更新内存数据
        self.documents.extend(new_documents)
        self.sentences.extend(new_sentences)

        # 添加到向量索引
        try:
            self.index.add(new_vectors)
            self.vectors = np.vstack([self.vectors, new_vectors])
        except Exception as e:
            # 回滚操作
            self.documents = self.documents[:-len(new_documents)]
            self.sentences = self.sentences[:-len(new_sentences)]
            raise RuntimeError(f"添加文档到索引失败: {e}")

    def calculate_similarity(
        self,
        text1: str,
        text2: str
    ) -> Tuple[float, float]:
        """
        计算两个文本的相似度

        Returns:
            (点积相似度, 余弦相似度)
        """
        vec1 = self.vector_processor.encode([text1])
        vec2 = self.vector_processor.encode([text2])

        dot_product = float(np.dot(vec1, vec2.T))
        cosine_sim = float(np.dot(vec1, vec2.T) / (np.linalg.norm(vec1) * np.linalg.norm(vec2)))

        return dot_product, cosine_sim

    def get_stats(self) -> Dict[str, Any]:
        """获取检索器统计信息"""
        return {
            'index_type': self.index_type,
            'metric': self.metric,
            'total_documents': len(self.documents),
            'vector_dimension': self.vector_dim,
            'index_size': self.index.ntotal if self.index else 0,
            'use_whitening': self.vector_processor.use_whitening,
            'whitening_dim': self.vector_processor.whitening_dim
        }


# 使用示例
if __name__ == "__main__":
    # 示例文档
    documents = [
        {
            "id": 0,
            "content": "人工智能是计算机科学的一个分支",
            "meta": {"question_id": "Q001", "category": "科技"}
        },
        {
            "id": 1,
            "content": "机器学习是人工智能的重要实现方式",
            "meta": {"question_id": "Q002", "category": "科技"}
        },
        {
            "id": 2,
            "content": "深度学习是机器学习的一个子领域",
            "meta": {"question_id": "Q003", "category": "科技"}
        }
    ]

    # 创建检索器（需要提供实际的模型路径）
    # retriever = VectorRetriever(
    #     model_path="path/to/sentence-transformer-model",
    #     documents=documents,
    #     index_type="Flat",
    #     metric="cos",
    #     use_whitening=False
    # )

    # 示例用法
    print("向量检索器抽象完成")
    print("支持功能：")
    print("1. 多种FAISS索引类型（Flat, HNSW等）")
    print("2. 多种相似度度量方式（cos, l2, l1等）")
    print("3. 向量白化和归一化")
    print("4. 增量文档更新")
    print("5. 文档去重和状态管理")