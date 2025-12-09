"""
Mock检索器
基于提供的abstract检索器实现，用于演示和测试
"""
import json
import os
import random
import numpy as np
from typing import List, Dict, Any, Optional, Union
from dataclasses import asdict

from core.interfaces import BaseRetriever, Document, SearchType

# 尝试导入abstract检索器
try:
    from abstracted_vector_retriever import VectorRetriever, VectorProcessor, IndexBuilder
    from abstracted_bm25_retriever import BM25Retriever
    from abstracted_hybrid_retriever import HybridRetriever
    ABSTRACT_RETRIEVERS_AVAILABLE = True
except ImportError as e:
    print(f"警告: 无法导入abstract检索器: {e}")
    print("将使用简化版本的Mock检索器")
    ABSTRACT_RETRIEVERS_AVAILABLE = False


class MockAbstractVectorProcessor:
    """基于abstract VectorProcessor的Mock向量处理器"""

    def __init__(self, vector_dim: int = 384):
        self.vector_dim = vector_dim
        self._cache = {}

    def encode(self, texts: Union[List[str], np.ndarray]) -> np.ndarray:
        """模拟文本编码为向量"""
        if not texts:
            raise ValueError("输入文本列表不能为空")

        if isinstance(texts, str):
            texts = [texts]

        vectors = []
        for text in texts:
            # 使用缓存或生成随机向量
            if text in self._cache:
                vector = self._cache[text]
            else:
                # 生成基于文本内容的确定性随机向量
                seed = hash(text) % (2**32)
                np.random.seed(seed)
                vector = np.random.randn(self.vector_dim).astype(np.float32)
                # 归一化
                norm = np.linalg.norm(vector)
                if norm > 0:
                    vector = vector / norm
                self._cache[text] = vector
            vectors.append(vector)

        return np.array(vectors)

    def calculate_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """计算余弦相似度"""
        if vec1.shape != vec2.shape:
            raise ValueError("向量维度不匹配")
        return float(np.dot(vec1, vec2.T) / (np.linalg.norm(vec1) * np.linalg.norm(vec2)))


class MockAbstractIndex:
    """基于abstract IndexBuilder的Mock索引"""

    def __init__(self, dimension: int, metric: str = 'cos'):
        self.dimension = dimension
        self.metric = metric
        self.vectors = []
        self.doc_ids = []

    def add(self, vectors: np.ndarray):
        """添加向量到索引"""
        for i, vector in enumerate(vectors):
            self.vectors.append(vector)
            self.doc_ids.append(len(self.doc_ids))

    def search(self, query_vectors: np.ndarray, top_k: int):
        """模拟搜索"""
        distances = []
        indices = []

        for query_vec in query_vectors:
            # 计算与所有向量的相似度
            scores = []
            for doc_vec in self.vectors:
                if self.metric == 'cos':
                    score = np.dot(query_vec, doc_vec.T) / (np.linalg.norm(query_vec) * np.linalg.norm(doc_vec))
                else:
                    score = -np.linalg.norm(query_vec - doc_vec)  # 负距离作为相似度
                scores.append(score)

            # 获取top_k结果
            sorted_indices = np.argsort(scores)[::-1][:top_k]
            sorted_scores = [scores[i] for i in sorted_indices]

            # 填充不足的结果
            while len(sorted_indices) < top_k:
                sorted_indices = np.append(sorted_indices, -1)
                sorted_scores = np.append(sorted_scores, -float('inf'))

            distances.append(sorted_scores)
            indices.append(sorted_indices)

        return np.array(distances), np.array(indices)

    @property
    def ntotal(self):
        return len(self.vectors)


class MockAbstractRetriever(BaseRetriever):
    """基于abstract检索器模式的Mock检索器"""

    def __init__(
        self,
        data_file: Optional[str] = None,
        vector_dim: int = 384,
        metric: str = 'cos',
        use_cache: bool = True,
        retriever_type: str = 'vector'  # 'vector', 'bm25', 'hybrid'
    ):
        self.documents: Dict[str, Document] = {}
        self.next_id = 1
        self.vector_dim = vector_dim
        self.metric = metric
        self.use_cache = use_cache
        self.retriever_type = retriever_type

        # 初始化向量处理器和索引（模拟abstract检索器的组件）
        self.vector_processor = MockAbstractVectorProcessor(vector_dim=vector_dim)
        self.index = MockAbstractIndex(dimension=vector_dim, metric=metric)

        # 加载示例数据
        if data_file and os.path.exists(data_file):
            self._load_sample_data(data_file)
        else:
            self._create_sample_data()

        # 构建索引
        self._build_index()

    def _load_sample_data(self, data_file: str):
        """从文件加载示例数据"""
        try:
            with open(data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            new_docs = []
            for item in data:
                doc = Document(
                    id=str(self.next_id),
                    content=item.get("content", ""),
                    metadata=item.get("metadata", {}),
                    score=0.0
                )
                new_docs.append(doc)
                self.next_id += 1

            self.add_documents(new_docs)
            print(f"Loaded {len(new_docs)} documents from {data_file}")
        except Exception as e:
            print(f"Failed to load sample data: {e}")
            self._create_sample_data()

    def _create_sample_data(self):
        """创建示例数据"""
        sample_data = [
            {
                "content": "如何重置用户密码？",
                "metadata": {"category": "account", "source": "faq"}
            },
            {
                "content": "系统登录失败怎么办？",
                "metadata": {"category": "login", "source": "faq"}
            },
            {
                "content": "如何查看账户余额？",
                "metadata": {"category": "account", "source": "faq"}
            },
            {
                "content": "忘记密码如何找回？",
                "metadata": {"category": "account", "source": "faq"}
            },
            {
                "content": "如何联系客服？",
                "metadata": {"category": "support", "source": "faq"}
            },
            {
                "content": "系统使用教程",
                "metadata": {"category": "tutorial", "source": "docs"}
            },
            {
                "content": "常见问题解答",
                "metadata": {"category": "faq", "source": "docs"}
            },
            {
                "content": "产品功能介绍",
                "metadata": {"category": "feature", "source": "docs"}
            },
            {
                "content": "价格和套餐信息",
                "metadata": {"category": "pricing", "source": "docs"}
            },
            {
                "content": "技术支持联系方式",
                "metadata": {"category": "support", "source": "contact"}
            }
        ]

        new_docs = []
        for item in sample_data:
            doc = Document(
                id=str(self.next_id),
                content=item["content"],
                metadata=item["metadata"],
                score=0.0
            )
            new_docs.append(doc)
            self.next_id += 1

        self.add_documents(new_docs)
        print(f"Created {len(new_docs)} sample documents")
        return new_docs

    def _build_index(self):
        """构建向量索引（模拟abstract检索器的_build_index方法）"""
        if not self.documents:
            return

        # 提取文档内容
        contents = [doc.content for doc in self.documents.values()]

        # 编码为向量
        vectors = self.vector_processor.encode(contents)

        # 添加到索引
        self.index.add(vectors)

    def search(
        self,
        query: str,
        top_k: int = 10,
        search_type: SearchType = SearchType.HYBRID,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """
        检索相似文档

        基于abstract检索器模式实现，支持语义搜索和过滤
        """
        if not self.documents:
            return []

        # 编码查询向量
        query_vector = self.vector_processor.encode([query])

        # 执行向量搜索（模拟abstract检索器的search方法）
        distances, indices = self.index.search(query_vector, top_k)

        results = []
        for score, idx in zip(distances[0], indices[0]):
            if idx < 0 or idx >= len(self.documents):
                continue

            # 获取文档ID
            doc_id = list(self.documents.keys())[idx]
            doc = self.documents[doc_id]

            # 检查过滤条件
            if filters and not self._check_filters(doc, filters):
                continue

            # 创建结果文档
            result_doc = Document(
                id=doc.id,
                content=doc.content,
                metadata=doc.metadata.copy(),
                score=float(score)
            )
            results.append(result_doc)

        # 如果向量搜索结果不足，补充关键词匹配结果
        if len(results) < top_k and search_type in [SearchType.HYBRID, SearchType.KEYWORD]:
            keyword_results = self._keyword_search(query, top_k - len(results), filters)
            results.extend(keyword_results)

        # 去重并排序
        seen_ids = set()
        unique_results = []
        for doc in results:
            if doc.id not in seen_ids:
                seen_ids.add(doc.id)
                unique_results.append(doc)

        unique_results.sort(key=lambda x: x.score, reverse=True)
        return unique_results[:top_k]

    def _keyword_search(
        self,
        query: str,
        top_k: int,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """关键词搜索（模拟BM25检索）"""
        query_lower = query.lower()
        query_words = set(query_lower.split())

        scored_docs = []
        for doc in self.documents.values():
            # 检查过滤条件
            if filters and not self._check_filters(doc, filters):
                continue

            # 计算关键词匹配分数
            content_lower = doc.content.lower()
            content_words = set(content_lower.split())

            # 计算匹配分数（模拟BM25评分）
            score = 0.0
            if query_lower == content_lower:
                score = 1.0
            elif query_lower in content_lower:
                score = 0.8
            elif query_words & content_words:
                common_words = query_words & content_words
                score = len(common_words) / len(query_words) * 0.6

            if score > 0:
                scored_docs.append((score, doc))

        # 按分数排序
        scored_docs.sort(key=lambda x: x[0], reverse=True)

        # 创建结果文档
        results = []
        for score, doc in scored_docs[:top_k]:
            result_doc = Document(
                id=doc.id,
                content=doc.content,
                metadata=doc.metadata.copy(),
                score=score
            )
            results.append(result_doc)

        return results

    def _check_filters(self, doc: Document, filters: Dict[str, Any]) -> bool:
        """检查文档是否满足过滤条件"""
        for key, value in filters.items():
            if key in doc.metadata:
                if isinstance(value, list):
                    if doc.metadata[key] not in value:
                        return False
                elif doc.metadata[key] != value:
                    return False
        return True

    def add_documents(self, documents: List[Document]) -> None:
        """添加文档到索引（模拟abstract检索器的add_documents方法）"""
        if not documents:
            return

        new_docs = []
        for doc in documents:
            # 分配ID
            if not doc.id:
                doc.id = str(self.next_id)
                self.next_id += 1

            # 检查是否已存在
            if doc.id in self.documents:
                continue

            self.documents[doc.id] = doc
            new_docs.append(doc)

        if new_docs:
            # 编码新文档向量
            contents = [doc.content for doc in new_docs]
            vectors = self.vector_processor.encode(contents)

            # 添加到索引
            self.index.add(vectors)

    def delete_document(self, doc_id: str) -> bool:
        """删除文档"""
        if doc_id in self.documents:
            # 注意：MockIndex不支持删除，这里只从文档字典中删除
            del self.documents[doc_id]
            # 重建索引（简化实现）
            self._rebuild_index()
            return True
        return False

    def update_document(self, doc_id: str, document: Document) -> bool:
        """更新文档"""
        if doc_id in self.documents:
            document.id = doc_id
            self.documents[doc_id] = document
            # 重建索引
            self._rebuild_index()
            return True
        return False

    def upsert_documents(self, documents: List[Document]) -> None:
        """upsert文档（存在则更新，不存在则添加）"""
        for doc in documents:
            if doc.id and doc.id in self.documents:
                self.update_document(doc.id, doc)
            else:
                self.add_documents([doc])

    def get_document(self, doc_id: str) -> Optional[Document]:
        """获取单个文档"""
        return self.documents.get(doc_id)

    def clear(self) -> None:
        """清空索引"""
        self.documents.clear()
        self.next_id = 1
        # 重置索引
        self.index = MockAbstractIndex(dimension=self.vector_dim, metric=self.metric)

    def _rebuild_index(self):
        """重建索引"""
        self.index = MockAbstractIndex(dimension=self.vector_dim, metric=self.metric)
        self._build_index()

    def get_stats(self) -> Dict[str, Any]:
        """获取索引统计信息（模拟abstract检索器的get_stats方法）"""
        categories = {}
        sources = {}

        for doc in self.documents.values():
            category = doc.metadata.get("category", "unknown")
            categories[category] = categories.get(category, 0) + 1

            source = doc.metadata.get("source", "unknown")
            sources[source] = sources.get(source, 0) + 1

        return {
            "total_documents": len(self.documents),
            "vector_dimension": self.vector_dim,
            "metric": self.metric,
            "index_size": self.index.ntotal,
            "categories": categories,
            "sources": sources,
            "retriever_type": self.retriever_type,
            "abstract_retrievers_available": ABSTRACT_RETRIEVERS_AVAILABLE
        }

    def calculate_similarity(self, text1: str, text2: str) -> float:
        """计算两个文本的相似度（模拟abstract检索器的calculate_similarity方法）"""
        vec1 = self.vector_processor.encode([text1])
        vec2 = self.vector_processor.encode([text2])
        return self.vector_processor.calculate_similarity(vec1[0], vec2[0])


# 如果abstract检索器可用，创建使用真实abstract检索器的版本
if ABSTRACT_RETRIEVERS_AVAILABLE:
    class MockRetrieverWithAbstract(BaseRetriever):
        """使用真实abstract检索器的Mock检索器"""

        def __init__(
            self,
            data_file: Optional[str] = None,
            retriever_type: str = 'vector',  # 'vector', 'bm25', 'hybrid'
            **kwargs
        ):
            self.retriever_type = retriever_type
            self.documents_dict: Dict[str, Document] = {}
            self.next_id = 1

            # 创建文档列表（abstract检索器需要的格式）
            self.documents_list = []

            # 加载示例数据
            if data_file and os.path.exists(data_file):
                self._load_sample_data(data_file)
            else:
                self._create_sample_data()

            # 根据类型初始化不同的abstract检索器
            if retriever_type == 'vector':
                # 需要模型路径，这里使用模拟的
                model_path = "mock_model_path"
                self.retriever = VectorRetriever(
                    model_path=model_path,
                    documents=self.documents_list,
                    **kwargs
                )
            elif retriever_type == 'bm25':
                self.retriever = BM25Retriever(self.documents_list)
            elif retriever_type == 'hybrid':
                # 需要模型路径，这里使用模拟的
                model_path = "mock_model_path"
                self.retriever = HybridRetriever(
                    documents=self.documents_list,
                    vector_model_path=model_path,
                    **kwargs
                )
            else:
                raise ValueError(f"不支持的检索器类型: {retriever_type}")

        def _load_sample_data(self, data_file: str):
            """从文件加载示例数据"""
            try:
                with open(data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                for item in data:
                    doc = Document(
                        id=str(self.next_id),
                        content=item.get("content", ""),
                        metadata=item.get("metadata", {}),
                        score=0.0
                    )
                    self.documents_dict[doc.id] = doc

                    # 转换为abstract检索器需要的格式
                    abstract_doc = {
                        "id": self.next_id - 1,
                        "content": doc.content,
                        "meta": doc.metadata
                    }
                    self.documents_list.append(abstract_doc)
                    self.next_id += 1

                print(f"Loaded {len(self.documents_dict)} documents from {data_file}")
            except Exception as e:
                print(f"Failed to load sample data: {e}")
                self._create_sample_data()

        def _create_sample_data(self):
            """创建示例数据"""
            sample_data = [
                {
                    "content": "如何重置用户密码？",
                    "metadata": {"category": "account", "source": "faq"}
                },
                {
                    "content": "系统登录失败怎么办？",
                    "metadata": {"category": "login", "source": "faq"}
                },
                {
                    "content": "如何查看账户余额？",
                    "metadata": {"category": "account", "source": "faq"}
                },
                {
                    "content": "忘记密码如何找回？",
                    "metadata": {"category": "account", "source": "faq"}
                },
                {
                    "content": "如何联系客服？",
                    "metadata": {"category": "support", "source": "faq"}
                }
            ]

            for item in sample_data:
                doc = Document(
                    id=str(self.next_id),
                    content=item["content"],
                    metadata=item["metadata"],
                    score=0.0
                )
                self.documents_dict[doc.id] = doc

                # 转换为abstract检索器需要的格式
                abstract_doc = {
                    "id": self.next_id - 1,
                    "content": doc.content,
                    "meta": doc.metadata
                }
                self.documents_list.append(abstract_doc)
                self.next_id += 1

            print(f"Created {len(self.documents_dict)} sample documents")

        def search(
            self,
            query: str,
            top_k: int = 10,
            search_type: SearchType = SearchType.HYBRID,
            filters: Optional[Dict[str, Any]] = None
        ) -> List[Document]:
            """使用abstract检索器进行搜索"""
            # abstract检索器的search方法返回格式不同，需要转换
            if hasattr(self.retriever, 'search'):
                results = self.retriever.search([query], top_k=top_k)
                if results and len(results) > 0:
                    # 转换结果为Document对象
                    documents = []
                    for result in results[0]:  # 第一个查询的结果
                        doc_id = str(result.get("id", 0))
                        doc = self.documents_dict.get(doc_id)
                        if doc:
                            result_doc = Document(
                                id=doc.id,
                                content=doc.content,
                                metadata=doc.metadata.copy(),
                                score=result.get("score", 0.0)
                            )
                            # 应用过滤条件
                            if filters and not self._check_filters(result_doc, filters):
                                continue
                            documents.append(result_doc)
                    return documents[:top_k]
            return []

        def _check_filters(self, doc: Document, filters: Dict[str, Any]) -> bool:
            """检查文档是否满足过滤条件"""
            for key, value in filters.items():
                if key in doc.metadata:
                    if isinstance(value, list):
                        if doc.metadata[key] not in value:
                            return False
                    elif doc.metadata[key] != value:
                        return False
            return True

        def add_documents(self, documents: List[Document]) -> None:
            """添加文档"""
            for doc in documents:
                if not doc.id:
                    doc.id = str(self.next_id)
                    self.next_id += 1

                self.documents_dict[doc.id] = doc

                # 转换为abstract检索器需要的格式
                abstract_doc = {
                    "id": self.next_id - 1,
                    "content": doc.content,
                    "meta": doc.metadata
                }
                self.documents_list.append(abstract_doc)

            # 更新abstract检索器
            if hasattr(self.retriever, 'add_documents'):
                self.retriever.add_documents([
                    {
                        "id": len(self.documents_list) - 1,
                        "content": doc.content,
                        "meta": doc.metadata
                    }
                    for doc in documents
                ])

        def delete_document(self, doc_id: str) -> bool:
            """删除文档"""
            if doc_id in self.documents_dict:
                del self.documents_dict[doc_id]
                # abstract检索器不支持删除，需要重建
                self._rebuild_retriever()
                return True
            return False

        def update_document(self, doc_id: str, document: Document) -> bool:
            """更新文档"""
            if doc_id in self.documents_dict:
                document.id = doc_id
                self.documents_dict[doc_id] = document
                # abstract检索器不支持更新，需要重建
                self._rebuild_retriever()
                return True
            return False

        def _rebuild_retriever(self):
            """重建abstract检索器"""
            # 重新构建文档列表
            self.documents_list = []
            for doc_id, doc in self.documents_dict.items():
                abstract_doc = {
                    "id": int(doc_id) - 1,
                    "content": doc.content,
                    "meta": doc.metadata
                }
                self.documents_list.append(abstract_doc)

            # 重新创建检索器
            if self.retriever_type == 'vector':
                model_path = "mock_model_path"
                self.retriever = VectorRetriever(
                    model_path=model_path,
                    documents=self.documents_list
                )
            elif self.retriever_type == 'bm25':
                self.retriever = BM25Retriever(self.documents_list)
            elif self.retriever_type == 'hybrid':
                model_path = "mock_model_path"
                self.retriever = HybridRetriever(
                    documents=self.documents_list,
                    vector_model_path=model_path
                )

        def upsert_documents(self, documents: List[Document]) -> None:
            """upsert文档"""
            for doc in documents:
                if doc.id and doc.id in self.documents_dict:
                    self.update_document(doc.id, doc)
                else:
                    self.add_documents([doc])

        def get_document(self, doc_id: str) -> Optional[Document]:
            """获取单个文档"""
            return self.documents_dict.get(doc_id)

        def clear(self) -> None:
            """清空索引"""
            self.documents_dict.clear()
            self.documents_list.clear()
            self.next_id = 1
            self._rebuild_retriever()

        def get_stats(self) -> Dict[str, Any]:
            """获取统计信息"""
            if hasattr(self.retriever, 'get_stats'):
                stats = self.retriever.get_stats()
                stats["retriever_type"] = self.retriever_type
                stats["total_documents"] = len(self.documents_dict)
                return stats
            return {
                "retriever_type": self.retriever_type,
                "total_documents": len(self.documents_dict),
                "abstract_retriever": True
            }

    # 默认使用带abstract检索器的版本
    MockRetriever = MockRetrieverWithAbstract
else:
    # 使用模拟的abstract检索器版本
    MockRetriever = MockAbstractRetriever


# 使用示例
if __name__ == "__main__":
    # 创建Mock检索器
    retriever = MockRetriever(retriever_type='vector')

    # 测试搜索
    query = "如何重置密码"
    results = retriever.search(query, top_k=3)
    print(f"查询: '{query}'")
    print(f"找到 {len(results)} 个结果:")
    for i, doc in enumerate(results, 1):
        print(f"{i}. {doc.content} (分数: {doc.score:.3f})")

    # 测试统计信息
    stats = retriever.get_stats()
    print(f"\n统计信息: {stats}")

    if hasattr(retriever, 'calculate_similarity'):
        # 测试相似度计算
        sim = retriever.calculate_similarity("密码重置", "如何重置用户密码")
        print(f"\n相似度计算: '密码重置' vs '如何重置用户密码' = {sim:.3f}")