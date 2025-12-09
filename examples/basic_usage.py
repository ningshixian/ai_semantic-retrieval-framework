"""
基本使用示例
"""
import asyncio
import httpx
import json


async def test_search():
    """测试搜索功能"""
    async with httpx.AsyncClient() as client:
        # 1. 搜索文档
        print("1. 搜索文档...")
        response = await client.post(
            "http://localhost:8092/search",
            json={
                "query": "如何重置密码",
                "top_k": 3
            }
        )
        print(f"状态码: {response.status_code}")
        print(f"结果: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")

        # 2. 添加文档
        print("\n2. 添加文档...")
        response = await client.post(
            "http://localhost:8092/search/documents",
            json={
                "content": "新产品的安装和配置指南",
                "metadata": {"category": "tutorial", "source": "docs"}
            }
        )
        print(f"状态码: {response.status_code}")
        print(f"结果: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")

        # 3. 批量搜索
        print("\n3. 批量搜索...")
        response = await client.post(
            "http://localhost:8092/search/batch",
            json={
                "queries": ["密码问题", "账户管理", "技术支持"],
                "top_k": 2
            }
        )
        print(f"状态码: {response.status_code}")
        data = response.json()
        print(f"查询数量: {len(data.get('data', []))}")

        # 4. 获取统计信息
        print("\n4. 获取统计信息...")
        response = await client.get("http://localhost:8092/search/stats")
        print(f"状态码: {response.status_code}")
        print(f"统计: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")

        # 5. 实体抽取
        print("\n5. 实体抽取...")
        response = await client.post(
            "http://localhost:8092/nlp/entities",
            json={
                "text": "张三在北京的公司工作，计划2024年12月10日发布新产品"
            }
        )
        print(f"状态码: {response.status_code}")
        data = response.json()
        if data.get("success"):
            entities = data.get("data", {})
            for entity_type, entity_list in entities.items():
                print(f"{entity_type}: {[e['text'] for e in entity_list]}")

        # 6. 意图分类
        print("\n6. 意图分类...")
        response = await client.post(
            "http://localhost:8092/nlp/intent",
            json={
                "text": "我的账号无法登录，提示密码错误"
            }
        )
        print(f"状态码: {response.status_code}")
        print(f"意图: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")

        # 7. 健康检查
        print("\n7. 健康检查...")
        response = await client.get("http://localhost:8092/health")
        print(f"状态码: {response.status_code}")
        print(f"健康状态: {json.dumps(response.json(), ensure_ascii=False, indent=2)}")


async def test_all():
    """运行所有测试"""
    try:
        await test_search()
    except httpx.ConnectError:
        print("❌ 无法连接到服务器，请先启动服务：")
        print("   ./run.sh start")
    except Exception as e:
        print(f"❌ 测试失败: {e}")


if __name__ == "__main__":
    print("🚀 开始测试 Semantic Retrieval Framework...")
    asyncio.run(test_all())
    print("\n✅ 测试完成！")