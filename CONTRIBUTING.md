# 贡献指南

感谢您对 Semantic Retrieval Framework 的兴趣！我们欢迎各种形式的贡献。

## 🎯 如何贡献

### 报告问题

如果您发现了 bug 或有功能建议，请先查看 [Issues](https://github.com/yourusername/semantic-retrieval-framework/issues) 是否已有相关讨论。

创建新 issue 时请包含：

1. **清晰的问题描述**
2. **复现步骤**
3. **期望行为**
4. **实际行为**
5. **环境信息**（Python 版本、操作系统等）
6. **相关日志或截图**

### 提交代码

1. **Fork 仓库**
2. **创建分支** (`git checkout -b feature/your-feature`)
3. **提交更改** (`git commit -m 'Add some feature'`)
4. **推送到分支** (`git push origin feature/your-feature`)
5. **创建 Pull Request**

### 编写文档

文档改进同样重要！包括：

- 修复错别字或语法错误
- 添加使用示例
- 完善 API 文档
- 翻译文档

## 📝 开发规范

### 代码风格

我们使用以下工具确保代码质量：

```bash
# 代码格式化
black .

# 导入排序
isort .

# 代码检查
flake8 .

# 类型检查
mypy .
```

### 提交信息格式

遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

```
类型(范围): 描述

详细说明（可选）

关联问题: #123
```

**类型**：
- `feat`: 新功能
- `fix`: bug 修复
- `docs`: 文档更新
- `style`: 代码格式（不影响功能）
- `refactor`: 代码重构
- `test`: 测试相关
- `chore`: 构建过程或辅助工具

**范围**（可选）：
- `api`: API 相关
- `core`: 核心框架
- `plugin`: 插件系统
- `config`: 配置管理
- `docs`: 文档

### 测试要求

所有新功能必须包含测试：

```bash
# 运行测试
pytest tests/

# 检查覆盖率
pytest --cov=. --cov-report=html
```

覆盖率要求：
- 核心模块：≥ 80%
- 插件模块：≥ 70%
- 工具模块：≥ 60%

## 🏗️ 项目结构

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

### 添加新插件

1. 在 `plugins/` 下创建相应目录
2. 实现对应的接口
3. 添加单元测试
4. 更新文档

### 修改核心接口

核心接口修改需要：

1. 详细说明修改原因
2. 评估向后兼容性
3. 更新所有实现
4. 更新文档

## 🔧 开发环境

### 设置环境

```bash
# 克隆仓库
git clone https://github.com/yourusername/semantic-retrieval-framework.git
cd semantic-retrieval-framework

# 安装开发依赖
./run.sh install dev

# 安装预提交钩子
pre-commit install
```

### 预提交钩子

项目使用 pre-commit 确保代码质量：

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/psf/black
    rev: 23.11.0
    hooks:
      - id: black
        language_version: python3

  - repo: https://github.com/pycqa/isort
    rev: 5.12.0
    hooks:
      - id: isort
        args: ["--profile", "black"]

  - repo: https://github.com/pycqa/flake8
    rev: 6.1.0
    hooks:
      - id: flake8
        args: ["--max-line-length=88"]
```

### 调试

```bash
# 启动开发服务器
./run.sh start

# 查看日志
tail -f logs/app.log

# 运行单个测试
pytest tests/test_retriever.py -v
```

## 📚 文档规范

### API 文档

使用 FastAPI 的自动文档生成，需要：

1. 完整的类型提示
2. 清晰的函数文档字符串
3. 示例请求和响应
4. 错误代码说明

### 用户文档

- 使用 Markdown 格式
- 包含代码示例
- 提供截图或图表
- 保持更新

## 🚀 发布流程

### 版本管理

遵循 [语义化版本](https://semver.org/)：

- **主版本号**：不兼容的 API 修改
- **次版本号**：向下兼容的功能新增
- **修订号**：向下兼容的问题修正

### 发布检查清单

- [ ] 所有测试通过
- [ ] 代码覆盖率达标
- [ ] 文档更新完成
- [ ] 版本号更新
- [ ] CHANGELOG 更新
- [ ] 发布说明编写

## 🤔 常见问题

### 如何添加新依赖？

1. 添加到 `requirements.txt`（生产依赖）
2. 或 `requirements-dev.txt`（开发依赖）
3. 或 `requirements-full.txt`（完整依赖）
4. 更新 `setup.py`（如果发布到 PyPI）

### 如何处理数据库迁移？

使用 Alembic 进行数据库迁移：

```bash
# 创建迁移
alembic revision --autogenerate -m "描述"

# 应用迁移
alembic upgrade head
```

### 如何添加新的配置项？

1. 在 `config/settings.py` 中添加字段
2. 更新 `.env.example`
3. 更新文档

## 📞 获取帮助

- **问题讨论**: [GitHub Discussions](https://github.com/yourusername/semantic-retrieval-framework/discussions)
- **即时交流**: [Discord/Slack 链接]
- **邮件列表**: [邮件列表地址]

## 🙏 行为准则

我们遵守 [贡献者公约](https://www.contributor-covenant.org/)，请确保您的行为符合规范。

## 📄 许可证

贡献即表示您同意您的贡献将在 MIT 许可证下发布。

---

感谢您的贡献！🎉