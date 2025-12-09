"""
异常类模块
"""


class RetrievalError(Exception):
    """检索异常基类"""
    pass


class ConfigurationError(RetrievalError):
    """配置错误"""
    pass


class ModelError(RetrievalError):
    """模型错误"""
    pass


class DataError(RetrievalError):
    """数据错误"""
    pass


class ServiceError(RetrievalError):
    """服务错误"""
    pass


__all__ = [
    "RetrievalError",
    "ConfigurationError",
    "ModelError",
    "DataError",
    "ServiceError"
]