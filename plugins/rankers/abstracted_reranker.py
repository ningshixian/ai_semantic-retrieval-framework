"""
重排序器抽象
基于Cross-Encoder实现，对召回结果进行精细化排序
"""

import copy
from collections import defaultdict
from typing import List, Union, Dict, Any, Optional
import numpy as np
import torch
from contextlib import redirect_stdout, redirect_stderr
import os


class Reranker:
    """重排序器抽象类

    支持功能：
    1. 基于Cross-Encoder的精细化排序
    2. 分数归一化（Sigmoid）
    3. 多路召回结果融合
    4. 支持多种重排序模型
    """

    def __init__(
        self,
        model_path: str,
        model_type: str = 'cross-encoder',
        device: str = "cuda",
        batch_size: int = 64,
        dtype: Optional[torch.dtype] = None,
        **kwargs
    ):
        """
        初始化重排序器

        Args:
            model_path: 模型路径
            model_type: 模型类型（cross-encoder/colbert等）
            device: 运行设备
            batch_size: 批处理大小
            dtype: 数据类型（如torch.float16）
        """
        # 抑制导入时的输出
        with open(os.devnull, 'w') as f, redirect_stdout(f), redirect_stderr(f):
            from rerankers import Reranker as RerankerLib
            from rerankers import Document

        self.model_type = model_type
        self.device = device
        self.batch_size = batch_size
        self.dtype = dtype

        # 初始化重排序模型
        self.ranker = RerankerLib(
            model_path,
            model_type=model_type,
            device=device,
            batch_size=batch_size,
            dtype=dtype,
            **kwargs
        )

        self.Document = Document

    def rerank(
        self,
        queries: Union[str, List[str]],
        documents: List[List[Dict[str, Any]]],
        fusion: bool = False,
        fusion_weights: List[float] = None
    ) -> List[List[Dict[str, Any]]]:
        """
        对召回结果进行重排序

        Args:
            queries: 查询文本或列表
            documents: 召回结果列表，每个查询对应一个文档列表
            fusion: 是否进行融合（多路召回时使用）
            fusion_weights: 融合权重列表

        Returns:
            重排序后的结果
        """
        if isinstance(queries, str):
            queries = [queries]

        if len(queries) != len(documents):
            raise ValueError("查询数量与文档列表数量不匹配")

        # 分别对每个查询进行重排
        results = []
        for query, docs in zip(queries, documents):
            if not docs:
                results.append([])
                continue

            # 单个查询重排
            reranked_docs = self._rerank_single_query(query, docs)
            results.append(reranked_docs)

        # 多路召回融合
        if fusion and len(documents) > 1:
            results = self._fuse_multiple_results(results, fusion_weights)

        return results

    def _rerank_single_query(
        self,
        query: str,
        documents: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        对单个查询的召回结果进行重排序

        Args:
            query: 查询文本
            documents: 文档列表

        Returns:
            重排序后的文档列表
        """
        if len(documents) <= 1:
            return documents

        # 构建重排序输入
        rerank_docs = [
            self.Document(text=doc.get("content", ""), doc_id=idx)
            for idx, doc in enumerate(documents)
        ]

        # 执行重排序
        try:
            ranked_results = self.ranker.rank(query=query, docs=rerank_docs)
        except Exception as e:
            # 如果重排序失败，返回原始排序
            print(f"重排序失败，返回原始排序: {e}")
            return documents

        # 分数归一化（Sigmoid）
        score_logits = [result.score for result in ranked_results]
        scores = torch.sigmoid(torch.tensor(score_logits)).tolist()

        # 更新文档分数
        reranked_documents = []
        for idx, result in enumerate(ranked_results):
            doc_idx = result.doc_id
            doc = copy.deepcopy(documents[doc_idx])
            doc["rerank_score"] = scores[idx]
            doc["score"] = scores[idx]  # 更新总分数
            reranked_documents.append(doc)

        # 按重排序分数排序
        reranked_documents.sort(key=lambda x: x.get("rerank_score", 0), reverse=True)
        return reranked_documents

    def _fuse_multiple_results(
        self,
        results_list: List[List[List[Dict[str, Any]]]],
        weights: Optional[List[float]] = None
    ) -> List[List[Dict[str, Any]]]:
        """
        融合多路召回的重排序结果

        Args:
            results_list: 多路召回结果列表
            weights: 各路权重

        Returns:
            融合后的结果
        """
        if not results_list:
            return []

        num_queries = len(results_list[0])
        if weights is None:
            weights = [1.0 / len(results_list)] * len(results_list)

        if len(weights) != len(results_list):
            raise ValueError("权重数量与结果列表数量不匹配")

        # 对每个查询进行融合
        fused_results = []
        for query_idx in range(num_queries):
            # 收集该查询的所有结果
            query_results = []
            for path_idx, path_results in enumerate(results_list):
                if query_idx < len(path_results):
                    weighted_docs = []
                    for doc in path_results[query_idx]:
                        doc_copy = copy.deepcopy(doc)
                        doc_copy["score"] = doc_copy.get("score", 0) * weights[path_idx]
                        weighted_docs.append(doc_copy)
                    query_results.append(weighted_docs)

            # 加权融合
            fused_query_results = self._weighted_fusion(query_results, weights)
            fused_results.append(fused_query_results)

        return fused_results

    def _weighted_fusion(
        self,
        document_lists: List[List[Dict[str, Any]]],
        weights: List[float]
    ) -> List[Dict[str, Any]]:
        """
        加权融合多个文档列表

        Args:
            document_lists: 文档列表列表
            weights: 权重列表

        Returns:
            融合后的文档列表
        """
        if not document_lists:
            return []

        scores_map = defaultdict(float)
        documents_map = {}

        for documents, weight in zip(document_lists, weights):
            for doc in documents:
                doc_id = doc.get("meta", {}).get("question_id")
                if doc_id:
                    scores_map[doc_id] += doc.get("score", 0) * weight
                    if doc_id not in documents_map:
                        documents_map[doc_id] = copy.deepcopy(doc)

        # 更新分数并排序
        fused_documents = []
        for doc_id, score in sorted(scores_map.items(), key=lambda x: x[1], reverse=True):
            doc = documents_map[doc_id]
            doc["score"] = score
            fused_documents.append(doc)

        return fused_documents

    def rank_with_cross_encoder(
        self,
        query: str,
        candidates: List[str],
        return_scores: bool = True
    ) -> Union[List[Dict[str, Any]], List[float]]:
        """
        使用Cross-Encoder对候选文本进行排序

        Args:
            query: 查询文本
            candidates: 候选文本列表
            return_scores: 是否返回带分数的字典列表

        Returns:
            排序结果
        """
        if not candidates:
            return [] if return_scores else []

        # 构建文档对象
        docs = [self.Document(text=candidate, doc_id=idx) for idx, candidate in enumerate(candidates)]

        # 执行排序
        ranked_results = self.ranker.rank(query=query, docs=docs)

        if return_scores:
            # 返回带分数的字典列表
            results = []
            for result in ranked_results:
                results.append({
                    "text": candidates[result.doc_id],
                    "score": float(result.score),
                    "sigmoid_score": float(torch.sigmoid(torch.tensor(result.score)))
                })
            return results
        else:
            # 只返回分数
            return [float(result.score) for result in ranked_results]

    def batch_rerank(
        self,
        query_doc_pairs: List[Tuple[str, str]],
        batch_size: Optional[int] = None
    ) -> List[float]:
        """
        批量重排序查询-文档对

        Args:
            query_doc_pairs: (查询, 文档)对列表
            batch_size: 批处理大小

        Returns:
            相似度分数列表
        """
        if not query_doc_pairs:
            return []

        batch_size = batch_size or self.batch_size
        scores = []

        for i in range(0, len(query_doc_pairs), batch_size):
            batch = query_doc_pairs[i:i + batch_size]
            queries = [pair[0] for pair in batch]
            documents = [self.Document(text=pair[1], doc_id=j) for j, pair in enumerate(batch)]

            # 批量处理
            batch_scores = self.ranker.score(queries=queries, docs=documents)
            scores.extend([float(score) for score in batch_scores])

        return scores

    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            "model_type": self.model_type,
            "device": self.device,
            "batch_size": self.batch_size,
            "dtype": str(self.dtype) if self.dtype else None
        }


# 使用示例
if __name__ == "__main__":
    print("重排序器抽象完成")
    print("支持功能：")
    print("1. 基于Cross-Encoder的精细化排序")
    print("2. 分数归一化（Sigmoid函数）")
    print("3. 多路召回结果融合")
    print("4. 批量查询-文档对评分")
    print("5. 支持多种重排序模型（cross-encoder/colbert等）")

    # 示例用法（需要实际模型路径）
    # reranker = Reranker(
    #     model_path="path/to/cross-encoder-model",
    #     model_type='cross-encoder',
    #     device="cuda",
    #     batch_size=64
    # )

    # # 示例文档
    # documents = [
    #     {"content": "人工智能是计算机科学的一个分支", "meta": {"question_id": "Q001"}},
    #     {"content": "机器学习是人工智能的重要实现方式", "meta": {"question_id": "Q002"}},
    #     {"content": "深度学习是机器学习的一个子领域", "meta": {"question_id": "Q003"}}
    # ]

    # # 执行重排序
    # reranked_results = reranker.rerank(
    #     queries="人工智能",
    #     documents=[documents]
    # )

    # print("重排序结果:", reranked_results)