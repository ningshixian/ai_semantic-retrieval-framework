"""
插件系统模块
"""
from .retrievers.mock_retriever import MockRetriever
from .rankers.mock_ranker import MockRanker
from .extractors.mock_extractor import (
    MockEntityExtractor,
    MockIntentClassifier,
    MockTextProcessor
)
from .similarity.mock_similarity import MockSimilarityCalculator

__all__ = [
    "MockRetriever",
    "MockRanker",
    "MockEntityExtractor",
    "MockIntentClassifier",
    "MockTextProcessor",
    "MockSimilarityCalculator"
]