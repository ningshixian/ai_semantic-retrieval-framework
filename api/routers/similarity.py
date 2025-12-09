"""
相似度计算和检索器更新路由
"""
import logging
from typing import List, Tuple

from fastapi import APIRouter, Depends, HTTPException

from api.schemas import (
    SimilarityRequest,
    BatchSimilarityRequest,
    PairwiseSimilarityRequest,
    FindSimilarRequest,
    SimilarityResponse,
    BatchSimilarityResponse,
    PairwiseSimilarityResponse,
    FindSimilarResponse,
    SimilarityResultDetail,
    SimilarCandidate
)
from api.dependencies import (
    get_similarity_calculator,
)
from plugins.similarity.mock_similarity import MockSimilarityCalculator

router = APIRouter(prefix="/similarity", tags=["similarity"])
logger = logging.getLogger(__name__)


@router.post("/calculate", response_model=SimilarityResponse)
async def calculate_similarity(
    request: SimilarityRequest,
    calculator: MockSimilarityCalculator = Depends(get_similarity_calculator)
):
    """计算两个文本的相似度"""
    try:
        result = calculator.calculate(request.text1, request.text2)

        return SimilarityResponse(
            success=True,
            message="Similarity calculated successfully",
            code=200,
            data=SimilarityResultDetail(
                text1=result.text1,
                text2=result.text2,
                score=result.score,
                details=result.details
            )
        )

    except Exception as e:
        logger.error(f"Similarity calculation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch", response_model=BatchSimilarityResponse)
async def batch_calculate_similarity(
    request: BatchSimilarityRequest,
    calculator: MockSimilarityCalculator = Depends(get_similarity_calculator)
):
    """批量计算相似度"""
    try:
        # 将元组列表转换为两个列表
        texts1 = [pair[0] for pair in request.pairs]
        texts2 = [pair[1] for pair in request.pairs]

        results = calculator.batch_calculate(texts1, texts2)

        result_details = []
        for result in results:
            result_details.append(
                SimilarityResultDetail(
                    text1=result.text1,
                    text2=result.text2,
                    score=result.score,
                    details=result.details
                )
            )

        return BatchSimilarityResponse(
            success=True,
            message="Batch similarity calculation completed successfully",
            code=200,
            data=result_details
        )

    except Exception as e:
        logger.error(f"Batch similarity calculation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/pairwise", response_model=PairwiseSimilarityResponse)
async def pairwise_calculate_similarity(
    request: PairwiseSimilarityRequest,
    calculator: MockSimilarityCalculator = Depends(get_similarity_calculator)
):
    """计算文本列表中所有文本对之间的相似度"""
    try:
        matrix = calculator.pairwise_calculate(request.texts)

        # 转换矩阵格式
        matrix_details = []
        for row in matrix:
            row_details = []
            for result in row:
                row_details.append(
                    SimilarityResultDetail(
                        text1=result.text1,
                        text2=result.text2,
                        score=result.score,
                        details=result.details
                    )
                )
            matrix_details.append(row_details)

        return PairwiseSimilarityResponse(
            success=True,
            message="Pairwise similarity calculation completed successfully",
            code=200,
            data={
                "texts": request.texts,
                "matrix": matrix_details
            }
        )

    except Exception as e:
        logger.error(f"Pairwise similarity calculation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/find", response_model=FindSimilarResponse)
async def find_similar_texts(
    request: FindSimilarRequest,
    calculator: MockSimilarityCalculator = Depends(get_similarity_calculator)
):
    """在候选文本中查找与查询最相似的文本"""
    try:
        results = calculator.find_most_similar(
            request.query,
            request.candidates,
            request.top_k
        )

        candidates = []
        for text, score in results:
            candidates.append(
                SimilarCandidate(text=text, score=score)
            )

        return FindSimilarResponse(
            success=True,
            message="Similar texts found successfully",
            code=200,
            query=request.query,
            data=candidates
        )

    except Exception as e:
        logger.error(f"Find similar texts failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
