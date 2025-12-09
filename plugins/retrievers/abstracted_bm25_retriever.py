"""
BM25检索器抽象
基于bm25s库实现，支持增量更新和多种归一化策略
"""

import copy
from collections import defaultdict
from typing import List, Union, Dict, Any, Optional
import numpy as np
import bm25s
from bm25s.tokenization import Tokenized
import jieba


class BM25Retriever:
    """BM25稀疏检索器抽象类

    支持功能：
    1. 基于bm25s的高效BM25+算法
    2. 中文分词支持
    3. 增量文档更新
    4. 多种分数归一化策略
    5. 文档去重和状态管理
    """

    def __init__(self, documents: List[Dict[str, Any]]):
        """
        初始化BM25检索器

        Args:
            documents: 文档列表，每个文档至少包含content字段
        """
        self.documents = documents
        self.sentences = []
        self.tokens = []
        self.retriever = None
        self._initialize_retriever()

    def _tokenize_text(self, texts: List[str]) -> List[List[str]]:
        """中文分词函数"""
        return [jieba.lcut(text) for text in texts]

    def _initialize_retriever(self):
        """初始化BM25检索器"""
        self.sentences = [doc.get("content", "") for doc in self.documents]
        self.tokens = self._tokenize_text(self.sentences)

        # 使用BM25+算法，delta参数可调节
        self.retriever = bm25s.BM25(
            method="bm25+",
            delta=1.5,
            corpus=self.sentences
        )
        self.retriever.index(self.tokens)

    def add_documents(self, new_documents: List[Dict[str, Any]]):
        """
        增量添加文档，支持文档更新和去重

        Args:
            new_documents: 新文档列表
        """
        if not new_documents:
            return

        # 提取新文档内容
        new_texts = [doc.get("content", "") for doc in new_documents]
        new_tokens = self._tokenize_text(new_texts)

        # 构建现有文档查找表（基于question_id）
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
        self.sentences.extend(new_texts)
        self.tokens.extend(new_tokens)

        # 重新索引（bm25s索引速度很快）
        self.retriever.index(self.tokens)

    def _normalize_min_max(self, scores: np.ndarray) -> np.ndarray:
        """Min-Max归一化"""
        min_val = np.min(scores, keepdims=True)
        max_val = np.max(scores, keepdims=True)
        diff = max_val - min_val
        return np.where(diff == 0, 1.0, (scores - min_val) / (diff + 1e-9))

    def _normalize_softmax(self, scores: np.ndarray, temperature: float = 1.0) -> np.ndarray:
        """Softmax归一化"""
        exp_scores = np.exp((scores - np.max(scores, keepdims=True)) / temperature)
        return exp_scores / exp_scores.sum(keepdims=True)

    def search(
        self,
        queries: Union[str, List[str]],
        top_k: int = 10,
        normalize_method: str = "min_max"
    ) -> List[List[Dict[str, Any]]]:
        """
        执行BM25检索

        Args:
            queries: 查询文本或列表
            top_k: 返回结果数量
            normalize_method: 分数归一化方法（min_max/softmax/none）

        Returns:
            检索结果列表，每个查询对应一个结果列表
        """
        if not self.sentences:
            raise ValueError("检索器未初始化，请先添加文档")

        if isinstance(queries, str):
            queries = [queries]

        top_k = min(top_k, len(self.sentences))
        query_tokens = self._tokenize_text(queries)

        # 执行检索
        indices, scores = self.retriever.retrieve(
            query_tokens,
            corpus=list(range(len(self.sentences))),
            k=top_k,
            show_progress=False
        )

        # 分数归一化
        if normalize_method == "min_max":
            scores = [self._normalize_min_max(score) for score in scores]
        elif normalize_method == "softmax":
            scores = [self._normalize_softmax(score, temperature=5.0) for score in scores]

        # 构建结果
        results = []
        for i in range(len(queries)):
            query_results = []
            for j in range(top_k):
                idx = indices[i][j]
                score = float(scores[i][j])

                doc = copy.deepcopy(self.documents[idx])
                doc["score"] = round(score, 4)
                query_results.append(doc)

            results.append(query_results)

        return results

    def get_stats(self) -> Dict[str, Any]:
        """获取检索器统计信息"""
        return {
            "total_documents": len(self.documents),
            "total_sentences": len(self.sentences),
            "algorithm": "BM25+",
            "delta": 1.5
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

    # 创建检索器
    retriever = BM25Retriever(documents)

    # 执行检索
    queries = ["人工智能", "机器学习"]
    results = retriever.search(queries, top_k=2)

    for i, query in enumerate(queries):
        print(f"查询: {query}")
        for result in results[i]:
            print(f"  文档ID: {result['id']}, 分数: {result['score']}, 内容: {result['content'][:50]}...")
        print()

    # 获取统计信息
    stats = retriever.get_stats()
    print("检索器统计:", stats)