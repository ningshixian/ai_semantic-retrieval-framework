# 更新日志

所有 Semantic Retrieval Framework 的显著更改都将记录在此文件中。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
并且本项目遵循 [语义化版本](https://semver.org/spec/v2.0.0.html)。

## [1.0.0] - 2024-12-09

### 新增
- 初始版本发布
- 核心框架架构
- 插件化系统设计
- Mock 服务和示例数据
- 完整的 RESTful API
- 配置管理系统
- 开发工具和脚本

### 核心功能
- 抽象接口定义（检索器、排序器、抽取器）
- 检索服务组合框架
- 依赖注入系统
- 错误处理和日志
- 健康检查和监控

### 插件系统
- Mock 检索器（用于演示和测试）
- Mock 排序器
- Mock 实体抽取器
- Mock 意图分类器
- Mock 文本处理器

### API 端点
- `POST /search` - 文档搜索
- `POST /search/batch` - 批量搜索
- `POST /search/documents` - 添加文档
- `PUT /search/documents/{id}` - 更新文档
- `DELETE /search/documents/{id}` - 删除文档
- `GET /search/documents/{id}` - 获取文档
- `DELETE /search/clear` - 清空索引
- `GET /search/stats` - 获取统计信息
- `POST /nlp/entities` - 抽取实体
- `POST /nlp/entities/batch` - 批量抽取实体
- `POST /nlp/intent` - 意图分类
- `POST /nlp/process` - 文本处理
- `GET /health` - 健康检查
- `GET /` - 根端点

### 配置管理
- 环境变量配置
- 多环境支持（development/production）
- 类型安全的配置验证
- 配置文件模板

### 开发工具
- 启动脚本（run.sh）
- Docker 支持
- Docker Compose 配置
- 测试框架
- 代码质量工具

### 文档
- 完整的 README
- 贡献指南
- API 文档
- 使用示例
- 部署指南

## 版本规划

### [1.1.0] - 计划中
- 支持 FAISS 向量检索
- 支持 BM25 关键词检索
- 添加更多示例插件
- 性能优化和缓存

### [1.2.0] - 计划中
- 数据库集成（MySQL/PostgreSQL）
- Redis 缓存支持
- Kafka 消息队列集成
- 监控和指标收集

### [2.0.0] - 计划中
- 分布式部署支持
- 流式处理 API
- 管理界面
- 云服务集成

## 版本说明

### 版本号规则
- **主版本号**：不兼容的 API 修改
- **次版本号**：向下兼容的功能新增
- **修订号**：向下兼容的问题修正

### 升级指南
- 修订号更新：直接升级
- 次版本号更新：检查新功能使用
- 主版本号更新：需要代码迁移

### 弃用策略
- 弃用功能会保留两个主版本
- 弃用时会给出迁移指南
- 弃用警告会记录在日志中

## 贡献者

感谢所有贡献者！🎉

### 核心团队
- [Your Name](https://github.com/yourusername)

### 特别感谢
- FastAPI 团队
- Pydantic 团队
- 所有开源项目贡献者

---

*此文件基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/) 维护。*