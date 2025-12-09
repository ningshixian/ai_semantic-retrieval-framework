# 快速启动指南

## 🚀 5分钟快速开始

### 1. 获取代码
```bash
# 克隆项目（替换为你的仓库）
git clone https://github.com/yourusername/semantic-retrieval-framework.git
cd semantic-retrieval-framework
```

### 2. 安装依赖
```bash
# 方法1：使用启动脚本（推荐）
./run.sh install

# 方法2：手动安装
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. 启动服务
```bash
# 开发模式（自动重载）
./run.sh start

# 生产模式
./run.sh start-prod
```

### 4. 测试API
```bash
# 健康检查
curl http://localhost:8092/health

# 搜索示例
curl -X POST "http://localhost:8092/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "如何重置密码", "top_k": 3}'
```

### 5. 查看文档
打开浏览器访问：http://localhost:8092/docs

## 📖 基础使用

### Python客户端
```python
import requests

# 搜索
response = requests.post(
    "http://localhost:8092/search",
    json={"query": "技术支持", "top_k": 5}
)
print(response.json())

# 添加文档
response = requests.post(
    "http://localhost:8092/search/documents",
    json={
        "content": "新功能使用说明",
        "metadata": {"category": "docs"}
    }
)

# 实体抽取
response = requests.post(
    "http://localhost:8092/nlp/entities",
    json={"text": "张三在北京工作"}
)
```

### 常用API端点

| 方法 | 端点 | 描述 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/search` | 文档搜索 |
| POST | `/search/batch` | 批量搜索 |
| POST | `/search/documents` | 添加文档 |
| GET | `/search/documents/{id}` | 获取文档 |
| PUT | `/search/documents/{id}` | 更新文档 |
| DELETE | `/search/documents/{id}` | 删除文档 |
| GET | `/search/stats` | 统计信息 |
| POST | `/nlp/entities` | 实体抽取 |
| POST | `/nlp/intent` | 意图分类 |
| POST | `/similarity/calculate` | 计算文本相似度 |
| POST | `/similarity/batch` | 批量计算相似度 |
| POST | `/similarity/find` | 查找相似文本 |
| POST | `/similarity/retriever/update` | 更新检索器 |
| GET | `/similarity/retriever/status` | 检索器状态 |

## ⚙️ 基本配置

### 环境变量
复制并修改 `.env.example`：
```bash
cp .env.example .env
# 编辑 .env 文件
```

### 关键配置项
```bash
# 环境
ENV=development  # development 或 production
DEBUG=true       # 开发模式开启调试

# 服务器
HOST=0.0.0.0     # 监听地址
PORT=8092        # 监听端口

# 模型（使用HuggingFace模型名）
EMBEDDING_MODEL=BAAI/bge-large-zh
RERANK_MODEL=BAAI/bge-reranker-large
```

## 🔧 管理命令

```bash
# 查看所有命令
./run.sh help

# 服务管理
./run.sh start        # 启动（开发模式）
./run.sh start-prod   # 启动（生产模式）
./run.sh stop         # 停止
./run.sh restart      # 重启
./run.sh status       # 状态

# 开发工具
./run.sh install      # 安装依赖
./run.sh test         # 运行测试
./run.sh lint         # 代码检查
./run.sh clean        # 清理文件
```

## 🐳 Docker部署

### 快速启动
```bash
# 使用Docker Compose（包含Redis）
docker-compose up -d

# 仅启动主服务
docker build -t semantic-retrieval .
docker run -p 8092:8092 semantic-retrieval
```

### 自定义配置
```bash
# 使用自定义环境变量
docker run -p 8092:8092 \
  -e ENV=production \
  -e DEBUG=false \
  semantic-retrieval
```

## 🧪 运行示例

### 示例脚本
```bash
# 运行Python示例
python examples/basic_usage.py

# 运行测试
pytest tests/
```

### 手动测试
```bash
# 1. 搜索文档
curl -X POST "http://localhost:8092/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "账户管理", "top_k": 3, "filters": {"category": "account"}}'

# 2. 相似度计算
curl -X POST "http://localhost:8092/similarity/calculate" \
  -H "Content-Type: application/json" \
  -d '{"text1": "如何重置密码", "text2": "忘记密码怎么办"}'

# 3. 批量相似度计算
curl -X POST "http://localhost:8092/similarity/batch" \
  -H "Content-Type: application/json" \
  -d '{"pairs": [["文本1", "文本2"], ["苹果", "香蕉"]]}'

# 4. 查找相似文本
curl -X POST "http://localhost:8092/similarity/find" \
  -H "Content-Type: application/json" \
  -d '{"query": "技术支持", "candidates": ["客服", "帮助", "问题解决"], "top_k": 2}'

# 5. 更新检索器
curl -X POST "http://localhost:8092/similarity/retriever/update" \
  -H "Content-Type: application/json" \
  -d '{"operation": "reload", "force": true}'

# 6. 查看检索器状态
curl "http://localhost:8092/similarity/retriever/status"

# 7. 批量搜索
curl -X POST "http://localhost:8092/search/batch" \
  -H "Content-Type: application/json" \
  -d '{"queries": ["密码", "登录", "账户"], "top_k": 2}'

# 8. 实体抽取
curl -X POST "http://localhost:8092/nlp/entities" \
  -H "Content-Type: application/json" \
  -d '{"text": "李四在上海的公司工作，计划2025年发布新产品"}'

# 9. 查看统计
curl "http://localhost:8092/search/stats"
```

## 🚨 故障排除

### 常见问题

**1. 端口冲突**
```bash
# 修改端口
export PORT=8093
./run.sh start
```

**2. 依赖安装失败**
```bash
# 升级pip
pip install --upgrade pip

# 使用国内镜像
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

**3. Docker启动失败**
```bash
# 检查Docker服务
docker --version
docker-compose --version

# 清理旧容器
docker-compose down
docker system prune -a
```

**4. API无法访问**
```bash
# 检查服务状态
./run.sh status

# 查看日志
tail -f logs/app.log
```

### 获取帮助
- 查看详细文档：`README.md`
- 查看API文档：http://localhost:8092/docs
- 查看配置说明：`config/settings.py`
- 提交问题：GitHub Issues

## 📚 下一步

### 学习路径
1. **基础使用** → 完成本指南
2. **配置定制** → 修改 `.env` 文件
3. **API探索** → 访问 `/docs` 页面
4. **插件开发** → 查看 `CONTRIBUTING.md`
5. **生产部署** → 查看 `Dockerfile` 和部署指南

### 资源链接
- [完整文档](README.md)
- [贡献指南](CONTRIBUTING.md)
- [API参考](http://localhost:8092/docs)
- [示例代码](examples/)
- [插件开发](plugins/)

---

**提示**: 框架使用 Mock 服务开箱即用，无需外部依赖。生产环境请配置真实的数据源和模型。

**开始你的语义检索之旅吧！** 🎉