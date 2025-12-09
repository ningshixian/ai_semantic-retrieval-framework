"""
自然语言处理路由
"""
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException

from api.schemas import (
    EntityExtractRequest,
    BatchEntityExtractRequest,
    IntentClassifyRequest,
    TextProcessRequest,
    EntityExtractResponse,
    BatchEntityExtractResponse,
    IntentClassifyResponse,
    TextProcessResponse,
    KeywordsResponse,
    EntityResult,
    IntentResult,
    KeywordResult
)
from api.dependencies import (
    get_entity_extractor,
    get_intent_classifier,
    get_text_processor
)
from plugins.extractors.mock_extractor import (
    MockEntityExtractor,
    MockIntentClassifier,
    MockTextProcessor
)

router = APIRouter(prefix="/nlp", tags=["nlp"])
logger = logging.getLogger(__name__)


@router.post("/entities", response_model=EntityExtractResponse)
async def extract_entities(
    request: EntityExtractRequest,
    extractor: MockEntityExtractor = Depends(get_entity_extractor)
):
    """抽取实体"""
    try:
        entities = extractor.extract(request.text)

        # 转换格式
        formatted_entities = {}
        for entity_type, entity_list in entities.items():
            formatted_entities[entity_type] = [
                EntityResult(
                    text=entity["text"],
                    start=entity["start"],
                    end=entity["end"],
                    confidence=entity["confidence"]
                )
                for entity in entity_list
            ]

        return EntityExtractResponse(
            success=True,
            message="Entities extracted successfully",
            code=200,
            data=formatted_entities
        )

    except Exception as e:
        logger.error(f"Entity extraction failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/entities/batch", response_model=BatchEntityExtractResponse)
async def batch_extract_entities(
    request: BatchEntityExtractRequest,
    extractor: MockEntityExtractor = Depends(get_entity_extractor)
):
    """批量抽取实体"""
    try:
        entities_list = extractor.batch_extract(request.texts)

        # 转换格式
        formatted_results = []
        for entities in entities_list:
            formatted_entities = {}
            for entity_type, entity_list in entities.items():
                formatted_entities[entity_type] = [
                    EntityResult(
                        text=entity["text"],
                        start=entity["start"],
                        end=entity["end"],
                        confidence=entity["confidence"]
                    )
                    for entity in entity_list
                ]
            formatted_results.append(formatted_entities)

        return BatchEntityExtractResponse(
            success=True,
            message="Entities extracted successfully",
            code=200,
            data=formatted_results
        )

    except Exception as e:
        logger.error(f"Batch entity extraction failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/intent", response_model=IntentClassifyResponse)
async def classify_intent(
    request: IntentClassifyRequest,
    classifier: MockIntentClassifier = Depends(get_intent_classifier)
):
    """分类意图"""
    try:
        result = classifier.classify(request.text)

        intent_result = IntentResult(
            intent=result["intent"],
            confidence=result["confidence"],
            all_scores=result["all_scores"]
        )

        return IntentClassifyResponse(
            success=True,
            message="Intent classified successfully",
            code=200,
            data=intent_result
        )

    except Exception as e:
        logger.error(f"Intent classification failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/process", response_model=TextProcessResponse)
async def process_text(
    request: TextProcessRequest,
    processor: MockTextProcessor = Depends(get_text_processor)
):
    """处理文本"""
    try:
        if request.operation == "clean":
            result = processor.clean(request.text)
        elif request.operation == "tokenize":
            result = processor.tokenize(request.text)
        elif request.operation == "normalize":
            result = processor.normalize(request.text)
        elif request.operation == "keywords":
            keywords = processor.extract_keywords(request.text, top_k=10)
            result = [
                KeywordResult(keyword=k, score=s)
                for k, s in keywords
            ]
            return KeywordsResponse(
                success=True,
                message="Keywords extracted successfully",
                code=200,
                data=result
            )
        else:
            raise HTTPException(status_code=400, detail="Invalid operation")

        return TextProcessResponse(
            success=True,
            message=f"Text {request.operation} completed successfully",
            code=200,
            data=result
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Text processing failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))