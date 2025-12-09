"""
请求数据模型
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    """搜索请求"""
    query: str = Field(..., description="搜索查询文本")
    top_k: int = Field(10, description="返回结果数量", ge=1, le=100)
    filters: Optional[Dict[str, Any]] = Field(None, description="过滤条件")
    score_threshold: Optional[float] = Field(None, description="分数阈值", ge=0.0, le=1.0)


class BatchSearchRequest(BaseModel):
    """批量搜索请求"""
    queries: List[str] = Field(..., description="查询文本列表", min_items=1, max_items=100)
    top_k: int = Field(10, description="返回结果数量", ge=1, le=100)
    filters: Optional[Dict[str, Any]] = Field(None, description="过滤条件")


class DocumentRequest(BaseModel):
    """文档请求"""
    content: str = Field(..., description="文档内容")
    metadata: Optional[Dict[str, Any]] = Field(None, description="文档元数据")


class UpdateDocumentRequest(BaseModel):
    """更新文档请求"""
    content: str = Field(..., description="文档内容")
    metadata: Optional[Dict[str, Any]] = Field(None, description="文档元数据")


class EntityExtractRequest(BaseModel):
    """实体抽取请求"""
    text: str = Field(..., description="待抽取文本")


class BatchEntityExtractRequest(BaseModel):
    """批量实体抽取请求"""
    texts: List[str] = Field(..., description="待抽取文本列表", min_items=1, max_items=100)


class IntentClassifyRequest(BaseModel):
    """意图分类请求"""
    text: str = Field(..., description="待分类文本")


class TextProcessRequest(BaseModel):
    """文本处理请求"""
    text: str = Field(..., description="待处理文本")
    operation: str = Field("clean", description="处理操作", regex="^(clean|tokenize|normalize|keywords)$")


class DataSyncRequest(BaseModel):
    """数据同步请求"""
    source_config: Dict[str, Any] = Field(..., description="数据源配置")
    full_sync: bool = Field(True, description="是否全量同步")


class SimilarityRequest(BaseModel):
    """相似度计算请求"""
    text1: str = Field(..., description="第一个文本")
    text2: str = Field(..., description="第二个文本")


class BatchSimilarityRequest(BaseModel):
    """批量相似度计算请求"""
    pairs: List[Tuple[str, str]] = Field(..., description="文本对列表", min_items=1, max_items=100)


class PairwiseSimilarityRequest(BaseModel):
    """成对相似度计算请求"""
    texts: List[str] = Field(..., description="文本列表", min_items=2, max_items=50)


class FindSimilarRequest(BaseModel):
    """查找相似文本请求"""
    query: str = Field(..., description="查询文本")
    candidates: List[str] = Field(..., description="候选文本列表", min_items=1, max_items=100)
    top_k: int = Field(5, description="返回最相似的数量", ge=1, le=20)
