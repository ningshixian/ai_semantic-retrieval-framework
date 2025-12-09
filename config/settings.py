"""
应用配置设置
使用环境变量进行配置，避免硬编码敏感信息
"""
import os
import json
import yaml
from typing import Dict, Any, List, Optional
from pydantic import BaseSettings, Field, validator
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from jinja2 import Template

from .server_config import bind, timeout, workers

# import sys
# sys.path.append(r"../")
from utils import db_util


class ConfigParser:
    """配置文件解析器"""

    def __init__(self, env=None):
        # 根据环境变量选择配置文件
        self.env = env or os.getenv('FAQ_ENV', 'test')
        self.raw_config = self._load_config()
        self.parsed_config = self._parse_config()
    
    def _load_config(self):
        config_path = Path(__file__).parent / 'config.yaml'
        with open(config_path, 'r', encoding='utf-8') as f:
            raw_config = yaml.safe_load(f)
        return raw_config
    
    def _parse_config(self):
        """
        解析配置，处理环境变量和模板变量
        
        Returns:
            SimpleNamespace: 解析后的配置对象
        """
        # 获取环境相关配置
        env_config = self.raw_config.get(self.env, self.raw_config['test'])
        common_config = {k: v for k, v in self.raw_config.items() if k not in ['prod', 'test']}
        # self.kafka_config = env_config['kafka']
        # self.redis_config = self.raw_config['redis']
        
        # 合并配置
        merged_config = {**env_config, **common_config}

        # 特殊处理kafka配置（因为它在环境配置中）
        if 'kafka' in env_config:
            merged_config['kafka'] = env_config['kafka']
        
        # 处理模板变量
        parsed_config = self._render_templates(merged_config)
        
        # 转换为SimpleNamespace对象以便访问
        return self._dict_to_namespace(parsed_config)
    

    # @property
    # def snapshot_key(self):
    #     return self.env_config['paths']['snapshot_key']

    def _render_templates(self, config):
        """递归渲染配置中的模板变量"""
        # 将配置转换为JSON字符串
        config_str = json.dumps(config)
        
        # 使用Jinja2渲染模板
        template = Template(config_str)
        
        # 多次渲染以处理嵌套的模板变量
        max_iterations = 10
        for _ in range(max_iterations):
            prev_str = config_str
            config_str = template.render(**config)
            template = Template(config_str)
            # config = json.loads(config_str)
            
            # 如果没有变化，说明所有模板都已渲染
            if prev_str == config_str:
                break
        
        # 将JSON字符串转换回字典
        return json.loads(config_str)
    
    def _dict_to_namespace(self, d):
        """
        将字典转换为SimpleNamespace对象
        
        Args:
            d (dict): 字典
            
        Returns:
            SimpleNamespace: 对象
        """
        if isinstance(d, dict):
            # 递归处理嵌套字典
            return SimpleNamespace(**{k: self._dict_to_namespace(v) for k, v in d.items()})
        elif isinstance(d, list):
            # 处理列表中的字典元素
            return [self._dict_to_namespace(item) if isinstance(item, dict) else item for item in d]
        else:
            return d
    
    @property
    def config(self) -> Dict[str, Any]:
        """获取完整配置"""
        return self.parsed_config
    
    def __repr__(self) -> str:
        return f"ConfigParser(env='{self.env}', config_path='{self.config_path}')"



class Settings(BaseSettings):
    """应用设置"""
    cp = ConfigParser() # $FAQ_ENV
    parsed_config = cp.config

    # 环境变量
    env = os.getenv('FAQ_ENV')

    # 服务器设置
    host = bind[:-5]
    port = bind[-4:]
    timeout = timeout
    workers = workers

    # 调试模式
    debug = False

    # 获取模型配置
    pretrained_model_config = parsed_config.pretrained_model_config.__dict__
    fine_tuned_model_config = parsed_config.fine_tuned_model_config.__dict__
    rerank_model_path = parsed_config.rerank_model_path

    # 获取定义的所有路径
    paths = parsed_config.paths

    # kafka配置
    kafka_config = parsed_config.kafka

    # redis配置
    redis_config = parsed_config.redis
    snapshot_key = parsed_config.redis.snapshot_key

    # # 其他数据
    # train_config = parsed_config.train.__dict__
    # train_similar_qq_path = train_config["train_similar_qq_path"]
    # eval_config = parsed_config.eval.__dict__

    # 全量/增量更新 URLs
    urls = parsed_config.urls

    # 置信度阈值 & 知识优先级
    threshold_priority_config = parsed_config.threshold_priority
    # print(threshold_priority_config.__dict__)

    # 数据库集群
    if env == "prod":
        engine = db_util.connect_saos_db("prod")
        # vecs_whitening_pkl = None
    else:   # test
        engine = db_util.connect_saos_db("test")

    vecs_whitening_pkl = os.path.join(parsed_config.path_root, "whitening_model.pkl")
    # 向量whitening实现，用于调整向量基底，使其近似等于标准正交基
    # 但是测试环境的数据较少且噪音多，会导致白话操作计算的均值和协方差不准，因此直接加载算好的模型


# 全局配置实例
settings = Settings()
