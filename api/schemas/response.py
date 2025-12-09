"""
响应数据模型
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from core.interfaces import Document


class BaseResponse(BaseModel):
    """基础响应"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    code: int = Field(200, description="响应状态码")


class SearchResult(BaseModel):
    """搜索结果"""
    id: str = Field(..., description="文档ID")
    content: str = Field(..., description="文档内容")
    score: float = Field(..., description="相似度分数", ge=0.0, le=1.0)
    metadata: Dict[str, Any] = Field(..., description="文档元数据")


class SearchResponse(BaseResponse):
    """搜索响应"""
    data: List[SearchResult] = Field(..., description="搜索结果")
    query: str = Field(..., description="查询文本")
    total: int = Field(..., description="结果总数")


class BatchSearchResponse(BaseResponse):
    """批量搜索响应"""
    data: List[List[SearchResult]] = Field(..., description="批量搜索结果")
    queries: List[str] = Field(..., description="查询文本列表")


class DocumentResponse(BaseResponse):
    """文档响应"""
    data: Optional[SearchResult] = Field(None, description="文档数据")


class StatsResponse(BaseResponse):
    """统计信息响应"""
    data: Dict[str, Any] = Field(..., description="统计信息")


class EntityResult(BaseModel):
    """实体结果"""
    text: str = Field(..., description="实体文本")
    start: int = Field(..., description="起始位置")
    end: int = Field(..., description="结束位置")
    confidence: float = Field(..., description="置信度", ge=0.0, le=1.0)


class EntityExtractResponse(BaseResponse):
    """实体抽取响应"""
    data: Dict[str, List[EntityResult]] = Field(..., description="抽取的实体")


class BatchEntityExtractResponse(BaseResponse):
    """批量实体抽取响应"""
    data: List[Dict[str, List[EntityResult]]] = Field(..., description="批量抽取的实体")


class IntentResult(BaseModel):
    """意图结果"""
    intent: str = Field(..., description="意图标签")
    confidence: float = Field(..., description="置信度", ge=0.0, le=1.0)
    all_scores: Dict[str, float] = Field(..., description="所有意图分数")


class IntentClassifyResponse(BaseResponse):
    """意图分类响应"""
    data: IntentResult = Field(..., description="意图分类结果")


class TextProcessResponse(BaseResponse):
    """文本处理响应"""
    data: Any = Field(..., description="处理结果")


class KeywordResult(BaseModel):
    """关键词结果"""
    keyword: str = Field(..., description="关键词")
    score: float = Field(..., description="重要性分数", ge=0.0, le=1.0)


class KeywordsResponse(BaseResponse):
    """关键词提取响应"""
    data: List[KeywordResult] = Field(..., description="关键词列表")


class DataSyncResponse(BaseResponse):
    """数据同步响应"""
    data: List[Dict[str, Any]] = Field(..., description="同步的数据")
    count: int = Field(..., description="数据数量")


class SimilarityResultDetail(BaseModel):
    """相似度结果详情"""
    text1: str = Field(..., description="第一个文本")
    text2: str = Field(..., description="第二个文本")
    score: float = Field(..., description="相似度分数", ge=0.0, le=1.0)
    details: Optional[Dict[str, Any]] = Field(None, description="详细计算信息")


class SimilarityResponse(BaseResponse):
    """相似度计算响应"""
    data: SimilarityResultDetail = Field(..., description="相似度计算结果")


class BatchSimilarityResponse(BaseResponse):
    """批量相似度计算响应"""
    data: List[SimilarityResultDetail] = Field(..., description="批量相似度计算结果")


class PairwiseSimilarityMatrix(BaseModel):
    """成对相似度矩阵"""
    texts: List[str] = Field(..., description="文本列表")
    matrix: List[List[SimilarityResultDetail]] = Field(..., description="相似度矩阵")


class PairwiseSimilarityResponse(BaseResponse):
    """成对相似度计算响应"""
    data: PairwiseSimilarityMatrix = Field(..., description="成对相似度计算结果")


class SimilarCandidate(BaseModel):
    """相似候选结果"""
    text: str = Field(..., description="候选文本")
    score: float = Field(..., description="相似度分数", ge=0.0, le=1.0)


class FindSimilarResponse(BaseResponse):
    """查找相似文本响应"""
    query: str = Field(..., description="查询文本")
    data: List[SimilarCandidate] = Field(..., description="相似候选结果")
