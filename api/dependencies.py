"""
依赖注入
"""
from typing import Generator
from fastapi import Depends

from core.services import RetrievalService
from plugins.retrievers.mock_retriever import MockRetriever
from plugins.rankers.mock_ranker import MockRanker
from plugins.extractors.mock_extractor import (
    MockEntityExtractor,
    MockIntentClassifier,
    MockTextProcessor
)
from plugins.similarity.mock_similarity import MockSimilarityCalculator
from config import settings


def get_retriever() -> MockRetriever:
    """获取检索器"""
    data_file = f"{settings.data_dir}/sample_knowledge.json"
    return MockRetriever(data_file=data_file)


def get_ranker() -> MockRanker:
    """获取排序器"""
    return MockRanker()


def get_retrieval_service(
    retriever: MockRetriever = Depends(get_retriever),
    ranker: MockRanker = Depends(get_ranker)
) -> RetrievalService:
    """获取检索服务"""
    return RetrievalService(retriever=retriever, ranker=ranker)


def get_entity_extractor() -> MockEntityExtractor:
    """获取实体抽取器"""
    return MockEntityExtractor()


def get_intent_classifier() -> MockIntentClassifier:
    """获取意图分类器"""
    return MockIntentClassifier()


def get_text_processor() -> MockTextProcessor:
    """获取文本处理器"""
    return MockTextProcessor()


def get_similarity_calculator() -> MockSimilarityCalculator:
    """获取相似度计算器"""
    return MockSimilarityCalculator()