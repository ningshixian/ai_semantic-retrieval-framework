"""
向量微调器抽象
基于Sentence Transformers的向量模型微调，支持多种训练策略和损失函数
"""

import os
import re
import pandas as pd
import numpy as np
import torch
from torch.utils.data import DataLoader
from sentence_transformers import (
    SentenceTransformer,
    SentenceTransformerTrainer,
    SentenceTransformerTrainingArguments,
    InputExample
)
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator, InformationRetrievalEvaluator
from sentence_transformers.evaluation import SimilarityFunction
from sentence_transformers.losses import CoSENTLoss, CosineSimilarityLoss, MultipleNegativesRankingLoss
from sentence_transformers.training_args import BatchSamplers
from datasets import Dataset
import gc
import atexit


class VectorFinetuner:
    """向量微调器抽象类

    支持功能：
    1. Sentence Transformers模型微调
    2. 多种损失函数（CoSENT, CosineSimilarity, MultipleNegativesRanking）
    3. 硬负采样和随机负采样
    4. 训练过程监控和评估
    5. 模型保存和加载
    """

    def __init__(
        self,
        pretrained_model_path: str,
        output_dir: str,
        device: str = "cuda",
        cache_folder: Optional[str] = None
    ):
        """
        初始化向量微调器

        Args:
            pretrained_model_path: 预训练模型路径
            output_dir: 输出目录
            device: 运行设备
            cache_folder: 缓存文件夹
        """
        self.pretrained_model_path = pretrained_model_path
        self.output_dir = output_dir
        self.device = device
        self.cache_folder = cache_folder

        # 初始化模型
        self.model = SentenceTransformer(
            pretrained_model_path,
            cache_folder=cache_folder,
            device=device
        )

        # 注册清理函数
        atexit.register(self._cleanup)

    def _cleanup(self):
        """清理GPU内存"""
        try:
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            gc.collect()
        except Exception as e:
            print(f"清理内存时出错: {e}")

    def load_and_clean_data(self, data_path: str) -> pd.DataFrame:
        """
        加载和清理训练数据

        Args:
            data_path: 数据文件路径

        Returns:
            清理后的DataFrame
        """
        try:
            df = pd.read_csv(data_path, header=0, sep=",", encoding="utf-8", index_col=False)
            print(f"数据shape: {df.shape}")
        except Exception as e:
            raise ValueError(f"加载CSV文件失败: {e}")

        # 清理数据
        df = df.applymap(lambda x: re.sub(r'[\"”“]', '', str(x)))
        df = df.dropna()
        return df

    def prepare_negative_sampling(
        self,
        df: pd.DataFrame,
        sampling_method: str = "random",
        n_negatives: int = 10,
        **kwargs
    ) -> Dataset:
        """
        准备负采样数据

        Args:
            df: 原始数据DataFrame
            sampling_method: 采样方法（random/hard）
            n_negatives: 负样本数量
            **kwargs: 其他采样参数

        Returns:
            处理后的Dataset
        """
        if sampling_method == "random":
            return self._random_negative_sampling(df, n_negatives)
        elif sampling_method == "hard":
            return self._hard_negative_sampling(df, **kwargs)
        else:
            raise ValueError(f"不支持的采样方法: {sampling_method}")

    def _random_negative_sampling(
        self,
        df: pd.DataFrame,
        n_negatives: int = 10
    ) -> Dataset:
        """随机负采样"""
        positive_df = pd.DataFrame()
        negative_df = pd.DataFrame()

        # 对每个标准问进行负采样
        grouped = df.groupby("standard_question")
        for name, group in grouped:
            # 从其他标准问中随机选择负样本
            negative_samples = df[df["standard_question"] != name].sample(n_negatives)["similar_question"]
            negative_samples = pd.DataFrame({
                "standard_question": [name] * n_negatives,
                "similar_question": negative_samples.values
            })
            positive_df = pd.concat([positive_df, group])
            negative_df = pd.concat([negative_df, negative_samples])

        # 合并正负样本
        positive_df['label'] = 1.0
        negative_df['label'] = 0.0
        all_examples_df = pd.concat([positive_df, negative_df])
        all_examples_df.rename(
            columns={"standard_question": "sentence1", "similar_question": "sentence2"},
            inplace=True
        )

        # 转换为Dataset
        dataset = Dataset.from_dict({
            "sentence1": all_examples_df['sentence1'],
            "sentence2": all_examples_df['sentence2'],
            "label": all_examples_df['label'],
        })

        return dataset

    def _hard_negative_sampling(
        self,
        df: pd.DataFrame,
        range_min: int = 10,
        range_max: int = 50,
        max_score: float = 0.8,
        margin: float = 0.1,
        num_negatives: int = 5,
        sampling_strategy: str = "random",
        batch_size: int = 128,
        use_faiss: bool = True
    ) -> Dataset:
        """硬负采样"""
        from sentence_transformers.util import mine_hard_negatives

        # 转换为Dataset
        dataset = Dataset.from_dict({
            "standard_question": df['standard_question'],
            "similar_question": df['similar_question'],
        })

        # 挖掘硬负样本
        dataset = mine_hard_negatives(
            dataset=dataset,
            model=self.model,
            range_min=range_min,
            range_max=range_max,
            max_score=max_score,
            margin=margin,
            num_negatives=num_negatives,
            sampling_strategy=sampling_strategy,
            batch_size=batch_size,
            use_faiss=use_faiss,
        )

        return dataset

    def create_loss_function(
        self,
        loss_type: str = "cosent",
        **kwargs
    ):
        """
        创建损失函数

        Args:
            loss_type: 损失函数类型（cosent/cosine/multiple_negatives）
            **kwargs: 损失函数参数

        Returns:
            损失函数实例
        """
        if loss_type == "cosent":
            return CoSENTLoss(self.model, **kwargs)
        elif loss_type == "cosine":
            return CosineSimilarityLoss(self.model, **kwargs)
        elif loss_type == "multiple_negatives":
            return MultipleNegativesRankingLoss(self.model, **kwargs)
        else:
            raise ValueError(f"不支持的损失函数类型: {loss_type}")

    def create_evaluator(
        self,
        eval_dataset: Dataset,
        evaluator_type: str = "similarity",
        **kwargs
    ):
        """
        创建评估器

        Args:
            eval_dataset: 评估数据集
            evaluator_type: 评估器类型（similarity/retrieval）
            **kwargs: 评估器参数

        Returns:
            评估器实例
        """
        if evaluator_type == "similarity":
            return EmbeddingSimilarityEvaluator(
                sentences1=eval_dataset["sentence1"],
                sentences2=eval_dataset["sentence2"],
                scores=eval_dataset["label"],
                main_similarity=SimilarityFunction.COSINE,
                **kwargs
            )
        elif evaluator_type == "retrieval":
            return InformationRetrievalEvaluator(
                queries=eval_dataset["sentence1"],
                corpus=eval_dataset["sentence2"],
                relevant_docs={i: [i] for i in range(len(eval_dataset))},
                **kwargs
            )
        else:
            raise ValueError(f"不支持的评估器类型: {evaluator_type}")

    def finetune(
        self,
        train_dataset: Dataset,
        eval_dataset: Optional[Dataset] = None,
        loss_type: str = "cosent",
        training_args: Optional[Dict[str, Any]] = None,
        evaluator_type: Optional[str] = None,
        **kwargs
    ) -> SentenceTransformer:
        """
        微调模型

        Args:
            train_dataset: 训练数据集
            eval_dataset: 评估数据集
            loss_type: 损失函数类型
            training_args: 训练参数
            evaluator_type: 评估器类型
            **kwargs: 其他参数

        Returns:
            微调后的模型
        """
        # 默认训练参数
        default_args = {
            "output_dir": self.output_dir,
            "num_train_epochs": 5,
            "learning_rate": 1e-5,
            "warmup_ratio": 0.1,
            "per_device_train_batch_size": 16,
            "per_device_eval_batch_size": 16,
            "fp16": False,
            "bf16": False,
            "load_best_model_at_end": True,
            "metric_for_best_model": 'eval_loss',
            "greater_is_better": False,
            "eval_strategy": "steps",
            "eval_steps": 500,
            "save_strategy": "steps",
            "save_steps": 500,
            "save_total_limit": 3,
            "logging_steps": 500,
        }

        if training_args:
            default_args.update(training_args)

        args = SentenceTransformerTrainingArguments(**default_args)

        # 创建损失函数
        loss = self.create_loss_function(loss_type, **kwargs)

        # 创建评估器（可选）
        evaluator = None
        if eval_dataset and evaluator_type:
            evaluator = self.create_evaluator(eval_dataset, evaluator_type)

        # 创建训练器
        trainer = SentenceTransformerTrainer(
            model=self.model,
            args=args,
            train_dataset=train_dataset,
            eval_dataset=eval_dataset,
            loss=loss,
            evaluator=evaluator,
        )

        # 开始训练
        trainer.train()

        # 保存最终模型
        final_model_path = os.path.join(self.output_dir, "final")
        self.model.save_pretrained(final_model_path)
        print(f"模型已保存到: {final_model_path}")

        return self.model

    def evaluate_model(
        self,
        test_sentences1: List[str],
        test_sentences2: List[str],
        test_labels: List[float],
        model_path: Optional[str] = None
    ) -> Dict[str, float]:
        """
        评估模型性能

        Args:
            test_sentences1: 测试句子1列表
            test_sentences2: 测试句子2列表
            test_labels: 测试标签列表
            model_path: 模型路径（如为None则使用当前模型）

        Returns:
            评估指标字典
        """
        # 加载模型
        if model_path:
            model = SentenceTransformer(model_path, device=self.device)
        else:
            model = self.model

        # 创建评估器
        evaluator = EmbeddingSimilarityEvaluator(
            sentences1=test_sentences1,
            sentences2=test_sentences2,
            scores=test_labels,
            main_similarity=SimilarityFunction.COSINE,
            name='test'
        )

        # 执行评估
        score = evaluator(model)
        return {"spearman_correlation": score}

    def create_training_pipeline(
        self,
        data_path: str,
        test_size: float = 0.1,
        sampling_method: str = "random",
        loss_type: str = "cosent",
        training_args: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> SentenceTransformer:
        """
        创建完整的训练流水线

        Args:
            data_path: 数据路径
            test_size: 测试集比例
            sampling_method: 采样方法
            loss_type: 损失函数类型
            training_args: 训练参数
            **kwargs: 其他参数

        Returns:
            微调后的模型
        """
        print("=" * 50)
        print("开始训练流水线")
        print("=" * 50)

        # 1. 加载和清理数据
        print("1. 加载数据...")
        df = self.load_and_clean_data(data_path)

        # 2. 准备训练数据（负采样）
        print("2. 准备训练数据（负采样）...")
        dataset = self.prepare_negative_sampling(df, sampling_method=sampling_method, **kwargs)

        # 3. 划分训练集和测试集
        print("3. 划分数据集...")
        dataset = dataset.train_test_split(test_size=test_size, seed=123, shuffle=True)
        train_dataset = dataset["train"]
        eval_dataset = dataset["test"]

        print(f"训练集大小: {len(train_dataset)}")
        print(f"评估集大小: {len(eval_dataset)}")

        # 4. 微调模型
        print("4. 微调模型...")
        model = self.finetune(
            train_dataset=train_dataset,
            eval_dataset=eval_dataset,
            loss_type=loss_type,
            training_args=training_args,
            evaluator_type="similarity",
            **kwargs
        )

        print("=" * 50)
        print("训练流水线完成")
        print("=" * 50)

        return model


# 使用示例
if __name__ == "__main__":
    print("向量微调器抽象完成")
    print("支持功能：")
    print("1. Sentence Transformers模型微调")
    print("2. 多种损失函数：")
    print("   - CoSENTLoss（推荐）")
    print("   - CosineSimilarityLoss")
    print("   - MultipleNegativesRankingLoss")
    print("3. 多种负采样策略：")
    print("   - 随机负采样")
    print("   - 硬负采样（使用FAISS加速）")
    print("4. 完整的训练流水线")
    print("5. 模型评估和保存")

    # 示例用法
    # finetuner = VectorFinetuner(
    #     pretrained_model_path="path/to/pretrained-model",
    #     output_dir="./finetuned_models",
    #     device="cuda"
    # )

    # # 完整训练流水线
    # model = finetuner.create_training_pipeline(
    #     data_path="path/to/training_data.csv",
    #     test_size=0.1,
    #     sampling_method="random",
    #     loss_type="cosent",
    #     training_args={
    #         "num_train_epochs": 3,
    #         "learning_rate": 2e-5,
    #         "per_device_train_batch_size": 32
    #     }
    # )