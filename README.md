# Semantic Retrieval Framework

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

一个通用的语义检索框架，支持多种检索算法和自然语言处理功能。基于 FastAPI + 插件化架构，易于扩展和定制。

## ✨ 特性

- **模块化设计**: 清晰的接口抽象，支持插件化扩展
- **多算法支持**: 支持语义检索、关键词检索、混合检索
- **生产就绪**: 完整的日志、监控、配置管理
- **开箱即用**: 提供 Mock 服务和示例数据
- **易于扩展**: 支持自定义检索器、排序器、抽取器
- **RESTful API**: 完整的 API 文档和类型提示

## 🚀 快速开始

### 环境要求

- Python 3.8+
- pip 或 conda

### 安装

```bash
# 克隆项目
git clone https://github.com/yourusername/semantic-retrieval-framework.git
cd semantic-retrieval-framework

# 安装依赖
./run.sh install

# 或使用 pip
pip install -r requirements.txt
```

### 启动服务

```bash
# 开发模式（自动重载）
./run.sh start

# 生产模式
./run.sh start-prod

# 使用 Docker
docker-compose up -d
```

服务将在 http://localhost:8092 启动，API 文档在 http://localhost:8092/docs

## 📖 使用示例

### Python 客户端

```python
import requests

# 搜索文档
response = requests.post(
    "http://localhost:8092/search",
    json={
        "query": "如何重置密码",
        "top_k": 5
    }
)

# 相似度计算
response = requests.post(
    "http://localhost:8092/similarity/calculate",
    json={
        "text1": "如何重置密码",
        "text2": "忘记密码怎么办"
    }
)

# 查找相似文本
response = requests.post(
    "http://localhost:8092/similarity/find",
    json={
        "query": "账户管理",
        "candidates": ["密码管理", "用户账户", "登录设置"],
        "top_k": 2
    }
)

# 更新检索器
response = requests.post(
    "http://localhost:8092/similarity/retriever/update",
    json={
        "operation": "reload",
        "force": True
    }
)

# 抽取实体
response = requests.post(
    "http://localhost:8092/nlp/entities",
    json={
        "text": "张三在北京的公司工作"
    }
)

# 添加文档
response = requests.post(
    "http://localhost:8092/search/documents",
    json={
        "content": "新产品的使用教程",
        "metadata": {"category": "tutorial"}
    }
)
```

### cURL 示例

```bash
# 搜索
curl -X POST "http://localhost:8092/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "系统登录问题", "top_k": 3}'

# 批量搜索
curl -X POST "http://localhost:8092/search/batch" \
  -H "Content-Type: application/json" \
  -d '{"queries": ["密码重置", "账户问题"], "top_k": 2}'

# 相似度计算
curl -X POST "http://localhost:8092/similarity/calculate" \
  -H "Content-Type: application/json" \
  -d '{"text1": "如何重置密码", "text2": "忘记密码怎么办"}'

# 查找相似文本
curl -X POST "http://localhost:8092/similarity/find" \
  -H "Content-Type: application/json" \
  -d '{"query": "账户管理", "candidates": ["密码管理", "用户账户", "登录设置"], "top_k": 2}'

# 更新检索器
curl -X POST "http://localhost:8092/similarity/retriever/update" \
  -H "Content-Type: application/json" \
  -d '{"operation": "reload"}'

# 健康检查
curl "http://localhost:8092/health"
```

## 🏗️ 架构设计

### 核心模块

```
semantic-retrieval-framework/
├── core/                    # 核心框架
│   ├── interfaces/         # 抽象接口
│   ├── services/          # 基础服务
│   ├── models/            # 数据模型
│   └── exceptions/        # 异常类
├── plugins/               # 插件系统
│   ├── retrievers/       # 检索器插件
│   ├── rankers/          # 排序器插件
│   ├── extractors/       # 抽取器插件
│   └── data_sync/        # 数据同步插件
├── api/                   # API层
│   ├── routers/          # 路由
│   ├── schemas/          # 请求/响应模型
│   └── dependencies/     # 依赖注入
├── config/               # 配置管理
├── utils/                # 通用工具
├── examples/             # 使用示例
└── tests/                # 测试
```

### 接口抽象

框架定义了以下核心接口：

- `BaseRetriever`: 检索器接口
- `BaseRanker`: 排序器接口
- `BaseEntityExtractor`: 实体抽取器接口
- `BaseIntentClassifier`: 意图分类器接口
- `BaseTextProcessor`: 文本处理器接口
- `BaseSimilarityCalculator`: 相似度计算器接口
- `BaseDataSync`: 数据同步接口
- `BaseDataSource`: 数据源接口

## 🔌 插件开发

### 创建自定义检索器

```python
# plugins/retrievers/my_retriever.py
from core.interfaces import BaseRetriever, Document
from typing import List, Dict, Any, Optional

class MyRetriever(BaseRetriever):
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        # 初始化逻辑

    def search(self, query: str, top_k: int = 10, **kwargs) -> List[Document]:
        # 实现搜索逻辑
        pass

    def add_documents(self, documents: List[Document]) -> None:
        # 实现添加文档逻辑
        pass
```

### 注册插件

```python
# api/dependencies.py
from plugins.retrievers.my_retriever import MyRetriever

def get_my_retriever() -> MyRetriever:
    return MyRetriever(config={"param": "value"})
```

## ⚙️ 配置

### 环境变量

复制 `.env.example` 为 `.env` 并修改：

```bash
# 环境
ENV=development
DEBUG=true

# 服务器
HOST=0.0.0.0
PORT=8092

# 数据库
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/db

# Redis
REDIS_URL=redis://localhost:6379/0

# 模型
EMBEDDING_MODEL=BAAI/bge-large-zh
RERANK_MODEL=BAAI/bge-reranker-large
```

### 配置文件

详细配置见 `config/settings.py`

## 🧪 测试

```bash
# 运行所有测试
./run.sh test

# 运行特定测试
pytest tests/ -v

# 生成测试覆盖率报告
pytest --cov=. --cov-report=html
```

## 📊 监控

### 健康检查

```
GET /health
```

### 性能指标

框架内置 Prometheus 指标端点（需要安装 `prometheus-client`）：

```
GET /metrics
```

### 日志

日志配置在 `config/settings.py` 中，支持不同级别：

- DEBUG: 开发环境
- INFO: 生产环境
- ERROR: 错误跟踪

## 🐳 Docker 部署

### 构建镜像

```bash
docker build -t semantic-retrieval:latest .
```

### 使用 Docker Compose

```bash
# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### Kubernetes 部署

示例部署文件见 `k8s/` 目录

## 🔧 管理命令

```bash
# 查看所有命令
./run.sh help

# 安装依赖
./run.sh install [dev|full]

# 启动服务
./run.sh start          # 开发模式
./run.sh start-prod     # 生产模式

# 服务管理
./run.sh stop
./run.sh restart
./run.sh status

# 代码质量
./run.sh lint
./run.sh test
./run.sh clean
```

## 📈 性能优化

### 缓存策略

- 使用 Redis 缓存频繁查询结果
- 实现向量索引预加载
- 支持结果分页和懒加载

### 并发处理

- 异步 I/O 操作
- 连接池管理
- 批量处理支持

### 内存管理

- 大文件分块处理
- 流式响应
- 内存监控和告警

## 🤝 贡献指南

### 开发流程

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

### 代码规范

- 使用 Black 格式化代码
- 遵循 PEP 8 规范
- 添加类型提示
- 编写单元测试
- 更新文档

### 提交信息格式

```
类型(范围): 描述

详细说明（可选）

关联问题: #123
```

类型包括：feat, fix, docs, style, refactor, test, chore

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代、快速的 Web 框架
- [Pydantic](https://docs.pydantic.dev/) - 数据验证和设置管理
- [FAISS](https://github.com/facebookresearch/faiss) - 向量相似性搜索库
- [Sentence Transformers](https://www.sbert.net/) - 句子嵌入模型

## 📞 支持

- 问题反馈: [GitHub Issues](https://github.com/yourusername/semantic-retrieval-framework/issues)
- 文档: [项目 Wiki](https://github.com/yourusername/semantic-retrieval-framework/wiki)
- 讨论: [GitHub Discussions](https://github.com/yourusername/semantic-retrieval-framework/discussions)

## 🚧 路线图

- [ ] 支持更多向量数据库（Milvus, Qdrant, Weaviate）
- [ ] 添加流式处理支持
- [ ] 实现分布式部署
- [ ] 增加多语言支持
- [ ] 开发管理界面
- [ ] 提供云服务版本

---

**Star ⭐ 这个项目如果你觉得它有用！**