"""
基础测试
"""
import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture
def client():
    """测试客户端"""
    return TestClient(app)


def test_health_check(client):
    """测试健康检查"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "service" in data
    assert "version" in data


def test_root_endpoint(client):
    """测试根端点"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data


def test_search_endpoint(client):
    """测试搜索端点"""
    response = client.post(
        "/search",
        json={
            "query": "测试查询",
            "top_k": 5
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "data" in data
    assert "query" in data
    assert "total" in data


def test_batch_search(client):
    """测试批量搜索"""
    response = client.post(
        "/search/batch",
        json={
            "queries": ["查询1", "查询2"],
            "top_k": 3
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]) == 2
    assert data["queries"] == ["查询1", "查询2"]


def test_add_document(client):
    """测试添加文档"""
    response = client.post(
        "/search/documents",
        json={
            "content": "测试文档内容",
            "metadata": {"category": "test"}
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert data["data"] is not None
    assert data["data"]["content"] == "测试文档内容"


def test_entity_extraction(client):
    """测试实体抽取"""
    response = client.post(
        "/nlp/entities",
        json={
            "text": "测试文本"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "data" in data


def test_intent_classification(client):
    """测试意图分类"""
    response = client.post(
        "/nlp/intent",
        json={
            "text": "测试意图"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["intent"] is not None


def test_text_processing(client):
    """测试文本处理"""
    response = client.post(
        "/nlp/process",
        json={
            "text": "测试  文本  ",
            "operation": "clean"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"] == "测试 文本"


def test_invalid_operation(client):
    """测试无效操作"""
    response = client.post(
        "/nlp/process",
        json={
            "text": "测试",
            "operation": "invalid"
        }
    )
    assert response.status_code == 400


def test_search_with_filters(client):
    """测试带过滤条件的搜索"""
    response = client.post(
        "/search",
        json={
            "query": "密码",
            "top_k": 5,
            "filters": {"category": "account"},
            "score_threshold": 0.5
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True


def test_get_stats(client):
    """测试获取统计信息"""
    response = client.get("/search/stats")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "data" in data
    assert "total_documents" in data["data"]