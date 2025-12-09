"""
Mock抽取器
用于演示和测试
"""
import re
import random
from typing import List, Dict, Any

from core.interfaces import (
    BaseEntityExtractor,
    BaseIntentClassifier,
    BaseTextProcessor
)


class MockEntityExtractor(BaseEntityExtractor):
    """Mock实体抽取器"""

    def __init__(self):
        self.entity_patterns = {
            "person": [r'张[三|四|五]', r'李[明|华|强]', r'王[伟|芳|刚]'],
            "location": [r'北京', r'上海', r'广州', r'深圳'],
            "organization": [r'公司', r'集团', r'银行', r'学校'],
            "date": [
                r'\d{4}年\d{1,2}月\d{1,2}日',
                r'\d{4}-\d{1,2}-\d{1,2}',
                r'今天|明天|昨天'
            ],
            "product": [r'手机', r'电脑', r'软件', r'系统'],
            "number": [r'\d+', r'第[一二三四五六七八九十]'],
        }

    def extract(self, text: str) -> Dict[str, List[Dict[str, Any]]]:
        """抽取实体"""
        entities = {}

        for entity_type, patterns in self.entity_patterns.items():
            matches = []
            for pattern in patterns:
                for match in re.finditer(pattern, text):
                    matches.append({
                        "text": match.group(),
                        "start": match.start(),
                        "end": match.end(),
                        "confidence": random.uniform(0.7, 0.95)
                    })

            if matches:
                entities[entity_type] = matches

        return entities

    def batch_extract(self, texts: List[str]) -> List[Dict[str, List[Dict[str, Any]]]]:
        """批量抽取"""
        return [self.extract(text) for text in texts]


class MockIntentClassifier(BaseIntentClassifier):
    """Mock意图分类器"""

    def __init__(self):
        self.intent_keywords = {
            "query": ["什么", "如何", "怎么", "为什么", "哪里"],
            "problem": ["错误", "失败", "问题", "故障", "无法"],
            "operation": ["操作", "使用", "设置", "配置", "安装"],
            "account": ["账号", "密码", "登录", "注册", "注销"],
            "support": ["客服", "帮助", "联系", "咨询", "支持"],
        }

    def classify(self, text: str) -> Dict[str, Any]:
        """分类意图"""
        text_lower = text.lower()

        # 计算每个意图的分数
        scores = {}
        for intent, keywords in self.intent_keywords.items():
            score = 0
            for keyword in keywords:
                if keyword in text_lower:
                    score += 1
            scores[intent] = score / len(keywords) if keywords else 0

        # 添加随机性
        for intent in scores:
            scores[intent] += random.uniform(-0.1, 0.1)
            scores[intent] = max(0.0, min(1.0, scores[intent]))

        # 找到最高分意图
        if scores:
            best_intent = max(scores.items(), key=lambda x: x[1])
            return {
                "intent": best_intent[0],
                "confidence": best_intent[1],
                "all_scores": scores
            }
        else:
            return {
                "intent": "unknown",
                "confidence": 0.0,
                "all_scores": scores
            }

    def batch_classify(self, texts: List[str]) -> List[Dict[str, Any]]:
        """批量分类"""
        return [self.classify(text) for text in texts]


class MockTextProcessor(BaseTextProcessor):
    """Mock文本处理器"""

    def clean(self, text: str) -> str:
        """清洗文本"""
        # 移除多余空格
        text = re.sub(r'\s+', ' ', text)
        # 移除特殊字符（保留中文、英文、数字、常见标点）
        text = re.sub(r'[^\w\u4e00-\u9fff\s.,!?;:，。！？；：]', '', text)
        return text.strip()

    def tokenize(self, text: str) -> List[str]:
        """分词（简单实现）"""
        # 按空格和标点分割
        tokens = re.findall(r'[\w\u4e00-\u9fff]+|[.,!?;:，。！？；：]', text)
        return tokens

    def normalize(self, text: str) -> str:
        """文本规范化"""
        text = self.clean(text)
        # 全角转半角
        text = text.replace('，', ',').replace('。', '.').replace('！', '!').replace('？', '?')
        # 转小写
        text = text.lower()
        return text

    def extract_keywords(self, text: str, top_k: int = 10) -> List[tuple]:
        """提取关键词（简单实现）"""
        tokens = self.tokenize(text)

        # 过滤停用词
        stopwords = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
        filtered_tokens = [t for t in tokens if t not in stopwords and len(t) > 1]

        # 计算词频
        freq = {}
        for token in filtered_tokens:
            freq[token] = freq.get(token, 0) + 1

        # 排序
        sorted_keywords = sorted(freq.items(), key=lambda x: x[1], reverse=True)

        # 归一化分数
        if sorted_keywords:
            max_freq = sorted_keywords[0][1]
            keywords_with_score = [
                (word, freq / max_freq)
                for word, freq in sorted_keywords[:top_k]
            ]
            return keywords_with_score

        return []