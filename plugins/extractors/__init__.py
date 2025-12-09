"""
抽取器插件模块
"""
from .mock_extractor import (
    MockEntityExtractor,
    MockIntentClassifier,
    MockTextProcessor
)

__all__ = [
    "MockEntityExtractor",
    "MockIntentClassifier",
    "MockTextProcessor"
]