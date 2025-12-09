"""
数据同步抽象接口
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime


class BaseDataSync(ABC):
    """数据同步基类"""

    @abstractmethod
    def sync_from_source(
        self,
        source_config: Dict[str, Any],
        full_sync: bool = True
    ) -> List[Dict[str, Any]]:
        """
        从数据源同步数据

        Args:
            source_config: 数据源配置
            full_sync: 是否全量同步

        Returns:
            同步的数据列表
        """
        pass

    @abstractmethod
    def incremental_update(
        self,
        last_sync_time: datetime,
        source_config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        增量更新

        Args:
            last_sync_time: 上次同步时间
            source_config: 数据源配置

        Returns:
            更新的数据列表
        """
        pass

    @abstractmethod
    def validate_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """验证数据格式"""
        pass

    @abstractmethod
    def transform_data(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """转换数据格式"""
        pass


class BaseDataSource(ABC):
    """数据源基类"""

    @abstractmethod
    def connect(self, config: Dict[str, Any]) -> bool:
        """连接数据源"""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """断开连接"""
        pass

    @abstractmethod
    def fetch_data(
        self,
        query: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """获取数据"""
        pass

    @abstractmethod
    def get_schema(self) -> Dict[str, Any]:
        """获取数据模式"""
        pass