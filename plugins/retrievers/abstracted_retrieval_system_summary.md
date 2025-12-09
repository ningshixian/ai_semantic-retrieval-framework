# 语义检索系统组件抽象

基于原始代码分析，抽象出5个核心组件，移除了特定业务逻辑和敏感数据，保留了核心架构并进行了技术升级。

## 1. BM25检索器 (`abstracted_bm25_retriever.py`)

### 核心功能
- 基于`bm25s`库的高效BM25+算法
- 中文分词支持（jieba）
- 增量文档更新和去重管理
- 多种分数归一化策略（Min-Max, Softmax）

### 技术升级
- 使用BM25+算法（delta参数可调）
- 优化的增量更新策略
- 支持文档状态管理（is_delete标记）

### 使用示例
```python
from abstracted_bm25_retriever import BM25Retriever

# 初始化
retriever = BM25Retriever(documents)

# 检索
results = retriever.search(
    queries=["查询文本"],
    top_k=10,
    normalize_method="min_max"
)

# 增量更新
retriever.add_documents(new_documents)
```

## 2. 向量检索器 (`abstracted_vector_retriever.py`)

### 核心功能
- 基于Sentence Transformers的文本编码
- FAISS向量索引（支持多种索引类型）
- 向量白化和归一化处理
- 增量文档更新

### 技术升级
- 支持多种FAISS索引类型（Flat, HNSW等）
- 多种相似度度量方式（cos, l2, l1等）
- 向量白化改善向量质量
- 优化的增量更新策略

### 使用示例
```python
from abstracted_vector_retriever import VectorRetriever

# 初始化
retriever = VectorRetriever(
    model_path="path/to/model",
    documents=documents,
    index_type="HNSW64",
    metric="cos",
    use_whitening=True
)

# 检索
results = retriever.search(queries, top_k=5)

# 计算相似度
dot_product, cosine_sim = retriever.calculate_similarity(text1, text2)
```

## 3. 混合检索器 (`abstracted_hybrid_retriever.py`)

### 核心功能
- BM25稀疏检索 + 向量语义检索双路召回
- 多种融合策略（加权融合、RRF、Concat）
- 文档去重和结果归一化
- 可配置的检索策略

### 技术升级
- 支持多种融合算法
- Reciprocal Rank Fusion (RRF)支持
- 灵活的权重配置
- 统一的文档去重逻辑

### 使用示例
```python
from abstracted_hybrid_retriever import HybridRetriever

# 初始化
retriever = HybridRetriever(
    documents=documents,
    vector_model_path="path/to/model",
    bm25_config={"delta": 1.5},
    vector_config={"index_type": "Flat"}
)

# 混合检索
merged_results, vector_results = retriever.retrieve(
    queries=["查询文本"],
    top_k=10,
    strategy='hybrid',
    fusion_method='weighted',
    bm25_weight=0.4,
    vector_weight=0.6
)
```

## 4. 重排序器 (`abstracted_reranker.py`)

### 核心功能
- 基于Cross-Encoder的精细化排序
- 分数归一化（Sigmoid函数）
- 多路召回结果融合
- 批量查询-文档对评分

### 技术升级
- 使用`rerankers`库（支持多种模型）
- Sigmoid分数归一化
- 支持多路召回融合
- 批量处理优化

### 使用示例
```python
from abstracted_reranker import Reranker

# 初始化
reranker = Reranker(
    model_path="path/to/cross-encoder",
    model_type='cross-encoder',
    device="cuda"
)

# 重排序
reranked_results = reranker.rerank(
    queries=["查询文本"],
    documents=[recall_results],
    fusion=True
)

# 批量评分
scores = reranker.batch_rerank(query_doc_pairs)
```

## 5. 向量微调器 (`abstracted_vector_finetuner.py`)

### 核心功能
- Sentence Transformers模型微调
- 多种损失函数（CoSENT, CosineSimilarity, MultipleNegativesRanking）
- 硬负采样和随机负采样
- 训练过程监控和评估

### 技术升级
- 支持CoSENT损失函数（推荐）
- 硬负采样支持（使用FAISS加速）
- 完整的训练流水线
- 自动内存清理

### 使用示例
```python
from abstracted_vector_finetuner import VectorFinetuner

# 初始化
finetuner = VectorFinetuner(
    pretrained_model_path="path/to/pretrained-model",
    output_dir="./finetuned_models"
)

# 完整训练流水线
model = finetuner.create_training_pipeline(
    data_path="training_data.csv",
    sampling_method="hard",  # 或 "random"
    loss_type="cosent",
    training_args={
        "num_train_epochs": 5,
        "learning_rate": 1e-5
    }
)
```

## 系统架构图

```
┌─────────────────────────────────────────────────┐
│              混合检索器 (HybridRetriever)         │
│  ┌──────────────┐        ┌──────────────┐      │
│  │ BM25检索器   │        │ 向量检索器    │      │
│  │ (稀疏检索)   │        │ (语义检索)    │      │
│  └──────────────┘        └──────────────┘      │
│          │                     │                │
│          └─────────┬───────────┘                │
│                    │                            │
│            ┌───────▼───────┐                    │
│            │ 结果融合策略   │                    │
│            │ (加权/RRF/拼接)│                    │
│            └───────┬───────┘                    │
└────────────────────┼────────────────────────────┘
                     │
            ┌───────▼───────┐
            │  重排序器      │
            │ (精细化排序)   │
            └───────┬───────┘
                    │
            ┌───────▼───────┐
            │  最终结果      │
            └───────────────┘

┌─────────────────────────────────────────────────┐
│              向量微调器 (VectorFinetuner)        │
│  ┌─────────────────────────────────────────┐    │
│  │ 训练流水线：                            │    │
│  │ 1. 数据加载和清理                      │    │
│  │ 2. 负采样（随机/硬负）                 │    │
│  │ 3. 模型微调（多种损失函数）            │    │
│  │ 4. 评估和保存                          │    │
│  └─────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
```

## 技术特点总结

### 1. 模块化设计
- 每个组件独立可替换
- 清晰的接口定义
- 松耦合架构

### 2. 性能优化
- 增量更新策略
- 批量处理支持
- 内存管理优化

### 3. 可扩展性
- 支持多种算法变体
- 可配置的参数
- 易于集成新模型

### 4. 最新技术集成
- BM25+算法
- FAISS多种索引
- Cross-Encoder重排序
- 硬负采样训练

### 5. 生产就绪特性
- 错误处理
- 日志记录
- 状态管理
- 资源清理

## 使用建议

1. **小规模数据**：使用BM25检索器 + 简单向量检索
2. **中等规模数据**：使用混合检索器 + 加权融合
3. **大规模数据**：使用混合检索器 + RRF融合 + 重排序
4. **领域特定**：使用向量微调器定制化模型

## 依赖要求

```txt
sentence-transformers>=3.0.0
faiss-cpu>=1.7.0  # 或 faiss-gpu
bm25s>=0.3.0
rerankers>=0.2.0
jieba>=0.42.1
torch>=2.0.0
numpy>=1.21.0
pandas>=1.3.0
```

## 后续扩展方向

1. **多模态检索**：集成图像、音频等模态
2. **联邦学习**：支持分布式模型训练
3. **实时学习**：在线学习和模型更新
4. **可解释性**：检索结果的可解释性分析
5. **多语言支持**：扩展多语言检索能力