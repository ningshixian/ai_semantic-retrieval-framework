"""
混合检索器抽象
结合BM25稀疏检索和向量语义检索，支持多种融合策略
"""

import copy
from collections import defaultdict
from typing import List, Union, Dict, Any, Optional, Tuple
from math import inf
import numpy as np

from abstracted_bm25_retriever import BM25Retriever
from abstracted_vector_retriever import VectorRetriever


class HybridRetriever:
    """混合检索器抽象类

    支持功能：
    1. BM25稀疏检索 + 向量语义检索双路召回
    2. 多种融合策略（加权融合、RRF、Concat等）
    3. 文档去重和结果归一化
    4. 可配置的检索策略
    """

    def __init__(
        self,
        documents: List[Dict[str, Any]],
        vector_model_path: str,
        bm25_config: Optional[Dict[str, Any]] = None,
        vector_config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化混合检索器

        Args:
            documents: 文档列表
            vector_model_path: 向量模型路径
            bm25_config: BM25检索器配置
            vector_config: 向量检索器配置
        """
        self.documents = documents

        # 默认配置
        bm25_config = bm25_config or {}
        vector_config = vector_config or {}

        # 初始化BM25检索器
        self.bm25_retriever = BM25Retriever(documents)

        # 初始化向量检索器
        self.vector_retriever = VectorRetriever(
            model_path=vector_model_path,
            documents=documents,
            **vector_config
        )

    def retrieve(
        self,
        queries: Union[str, List[str]],
        top_k: int = 10,
        strategy: str = 'hybrid',
        fusion_method: str = 'weighted',
        bm25_weight: float = 0.4,
        vector_weight: float = 0.6
    ) -> Union[List[List[Dict[str, Any]]], Tuple]:
        """
        执行混合检索

        Args:
            queries: 查询文本或列表
            top_k: 返回结果数量
            strategy: 检索策略（hybrid/bm25/vector）
            fusion_method: 融合方法（weighted/rrf/concat）
            bm25_weight: BM25权重（仅weighted融合有效）
            vector_weight: 向量权重（仅weighted融合有效）

        Returns:
            检索结果列表或元组（hybrid策略返回(融合结果, 向量结果)）
        """
        if isinstance(queries, str):
            queries = [queries]

        if strategy == 'hybrid':
            # 双路召回
            bm25_results = self.bm25_retriever.search(
                queries, top_k=top_k * 5, normalize_method="min_max"
            )
            vector_results = self.vector_retriever.search(queries, top_k=top_k * 5)

            # 去重处理
            bm25_results = [self._remove_duplicates(hits) for hits in bm25_results]
            vector_results = [self._remove_duplicates(hits) for hits in vector_results]

            # 融合结果
            if fusion_method == 'weighted':
                merged_results = [
                    self._weighted_fusion(bm25_hits, vector_hits, bm25_weight, vector_weight)
                    for bm25_hits, vector_hits in zip(bm25_results, vector_results)
                ]
            elif fusion_method == 'rrf':
                merged_results = [
                    self._rrf_fusion(bm25_hits, vector_hits, k=60)
                    for bm25_hits, vector_hits in zip(bm25_results, vector_results)
                ]
            elif fusion_method == 'concat':
                merged_results = [
                    self._concat_fusion(bm25_hits, vector_hits, top_k)
                    for bm25_hits, vector_hits in zip(bm25_results, vector_results)
                ]
            else:
                raise ValueError(f"不支持的融合方法: {fusion_method}")

            return merged_results, vector_results

        elif strategy == 'bm25':
            results = self.bm25_retriever.search(queries, top_k=top_k * 10)
            return [self._remove_duplicates(hits) for hits in results]

        elif strategy == 'vector':
            results = self.vector_retriever.search(queries, top_k=top_k * 10)
            return [self._remove_duplicates(hits) for hits in results]

        else:
            raise ValueError(f"不支持的检索策略: {strategy}")

    def _remove_duplicates(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        文档去重，每个question_id保留最高分文档

        Args:
            documents: 文档列表

        Returns:
            去重后的文档列表
        """
        docs_by_id = defaultdict(list)
        for idx, doc in enumerate(documents):
            question_id = doc.get("meta", {}).get("question_id")
            if question_id:
                docs_by_id[question_id].append((idx, doc))

        # 选择最优文档：分数最高，同分时索引最大
        result = []
        for group in docs_by_id.values():
            _, best_doc = max(group, key=lambda x: (x[1].get("score", -inf), x[0]))
            result.append(best_doc)

        result.sort(key=lambda x: x.get("score", 0), reverse=True)
        return result

    def _weighted_fusion(
        self,
        hits1: List[Dict[str, Any]],
        hits2: List[Dict[str, Any]],
        weight1: float = 0.4,
        weight2: float = 0.6
    ) -> List[Dict[str, Any]]:
        """
        加权融合

        Args:
            hits1: 第一路召回结果
            hits2: 第二路召回结果
            weight1: 第一路权重
            weight2: 第二路权重

        Returns:
            融合后的结果
        """
        combined_results = defaultdict(lambda: {"score": 0})

        # 第一路结果加权
        for hit in hits1:
            hit = copy.deepcopy(hit)
            hit["score"] *= weight1
            qid = hit.get("meta", {}).get("question_id")
            if qid:
                combined_results[qid] = hit

        # 第二路结果加权并融合
        for hit in hits2:
            hit = copy.deepcopy(hit)
            hit["score"] *= weight2
            qid = hit.get("meta", {}).get("question_id")
            if qid:
                if qid in combined_results:
                    combined_results[qid]["score"] += hit["score"]
                else:
                    combined_results[qid] = hit

        # 按分数降序排序
        sorted_results = sorted(
            combined_results.values(),
            key=lambda x: x.get("score", 0),
            reverse=True
        )
        return sorted_results

    def _rrf_fusion(
        self,
        hits1: List[Dict[str, Any]],
        hits2: List[Dict[str, Any]],
        k: int = 60
    ) -> List[Dict[str, Any]]:
        """
        Reciprocal Rank Fusion (RRF)融合

        Args:
            hits1: 第一路召回结果
            hits2: 第二路召回结果
            k: RRF参数，通常为60

        Returns:
            融合后的结果
        """
        # 构建文档到排名的映射
        rank_map = defaultdict(float)

        for rank, hit in enumerate(hits1, 1):
            qid = hit.get("meta", {}).get("question_id")
            if qid:
                rank_map[qid] += 1.0 / (k + rank)

        for rank, hit in enumerate(hits2, 1):
            qid = hit.get("meta", {}).get("question_id")
            if qid:
                rank_map[qid] += 1.0 / (k + rank)

        # 获取所有文档
        all_docs = {}
        for hit in hits1 + hits2:
            qid = hit.get("meta", {}).get("question_id")
            if qid and qid not in all_docs:
                all_docs[qid] = copy.deepcopy(hit)

        # 按RRF分数排序
        sorted_docs = []
        for qid, score in sorted(rank_map.items(), key=lambda x: x[1], reverse=True):
            doc = all_docs[qid]
            doc["score"] = score
            sorted_docs.append(doc)

        return sorted_docs

    def _concat_fusion(
        self,
        hits1: List[Dict[str, Any]],
        hits2: List[Dict[str, Any]],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """
        简单拼接融合

        Args:
            hits1: 第一路召回结果
            hits2: 第二路召回结果
            top_k: 返回结果数量

        Returns:
            拼接去重后的结果
        """
        # 合并结果
        combined = hits1 + hits2

        # 去重
        unique_docs = {}
        for doc in combined:
            qid = doc.get("meta", {}).get("question_id")
            if qid:
                if qid not in unique_docs or doc.get("score", 0) > unique_docs[qid].get("score", 0):
                    unique_docs[qid] = doc

        # 按分数排序并截取
        sorted_docs = sorted(
            unique_docs.values(),
            key=lambda x: x.get("score", 0),
            reverse=True
        )
        return sorted_docs[:top_k]

    def add_documents(self, new_documents: List[Dict[str, Any]]):
        """
        增量添加文档到两个检索器

        Args:
            new_documents: 新文档列表
        """
        self.bm25_retriever.add_documents(new_documents)
        self.vector_retriever.add_documents(new_documents)
        self.documents.extend(new_documents)

    def get_stats(self) -> Dict[str, Any]:
        """获取混合检索器统计信息"""
        bm25_stats = self.bm25_retriever.get_stats()
        vector_stats = self.vector_retriever.get_stats()

        return {
            "retriever_type": "hybrid",
            "bm25_stats": bm25_stats,
            "vector_stats": vector_stats,
            "total_documents": len(self.documents)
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

    print("混合检索器抽象完成")
    print("支持功能：")
    print("1. BM25 + 向量双路召回")
    print("2. 多种融合策略：")
    print("   - 加权融合（weighted）")
    print("   - RRF融合（rrf）")
    print("   - 拼接融合（concat）")
    print("3. 文档去重和结果归一化")
    print("4. 增量文档更新")
    print("5. 可配置的检索策略（hybrid/bm25/vector）")

    # 示例用法（需要实际模型路径）
    # hybrid_retriever = HybridRetriever(
    #     documents=documents,
    #     vector_model_path="path/to/model",
    #     bm25_config={"delta": 1.5},
    #     vector_config={"index_type": "Flat", "metric": "cos"}
    # )

    # # 执行混合检索
    # results = hybrid_retriever.retrieve(
    #     queries=["人工智能", "机器学习"],
    #     top_k=5,
    #     strategy='hybrid',
    #     fusion_method='weighted'
    # )