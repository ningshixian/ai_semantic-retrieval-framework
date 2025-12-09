import json
import time
import signal
import threading
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional
from pathlib import Path

from kafka import KafkaConsumer as KPConsumer
from kafka.structs import TopicPartition
import redis
import requests
import logging

"""
通用 Kafka 消费架构（含快照 + 本地文件 + 下游刷新触发）
"""

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


@dataclass
class KafkaConfig:
    bootstrap_servers: str
    group_id: str
    client_id: str
    topic_name: str
    auto_offset_reset: str = "latest"  # or "earliest"
    # 业务侧可选过滤条件
    filter_key_prefix: Optional[str] = None


@dataclass
class SnapshotConfig:
    redis_url: str                 # e.g. "redis://host:6379/0"
    snapshot_key: str              # e.g. "my_service:kafka_snapshot"
    snapshot_interval_seconds: int = 3600


@dataclass
class FilePaths:
    # 业务侧实际文件路径：用于下游检索、调试等
    state_json: Path               # 全量状态备份
    increment_json: Path           # 本次增量数据
    raw_kafka_log: Path            # 调试用，原始 kafka 消息


class KafkaStateConsumer:
    """
    通用 Kafka 消费 + 内存状态 + Redis 快照 + 本地 JSON + 下游刷新接口
    """

    def __init__(
        self,
        kafka_conf: KafkaConfig,
        snapshot_conf: SnapshotConfig,
        file_paths: FilePaths,
        state_handler: Callable[[Dict[str, Any], Dict[str, Any]], None],
        deploy_event_detector: Optional[Callable[[Dict[str, Any]], bool]] = None,
        refresh_url: Optional[str] = None,
    ):
        """
        :param state_handler: (payload, state) -> None，纯业务逻辑，更新内存 state
        :param deploy_event_detector: (payload) -> bool，用于判断“全量发布/部署事件”
        :param refresh_url: 部署事件后触发的下游刷新接口（可选）
        """
        self.kafka_conf = kafka_conf
        self.snapshot_conf = snapshot_conf
        self.file_paths = file_paths
        self.state_handler = state_handler
        self.deploy_event_detector = deploy_event_detector or (lambda payload: False)
        self.refresh_url = refresh_url

        self.consumer: Optional[KPConsumer] = None
        self.state: Dict[str, Any] = {}          # 业务内存状态
        self.increment_state: Dict[str, Any] = {}  # 本轮增量（用于写增量文件）

        self.last_snapshot_time: float = 0.0
        self.redis_client = redis.from_url(snapshot_conf.redis_url)

    # ----------------- 启动 & 信号处理 -----------------
    def run(self) -> None:
        self._setup_signal_handlers()
        self._init_consumer()
        try:
            self._consume_loop()
        finally:
            self._cleanup()

    def _setup_signal_handlers(self) -> None:
        def shutdown(sig, frame):
            logger.info("Received signal, saving snapshot and closing consumer...")
            self._save_snapshot()
            self._cleanup()
            raise SystemExit

        signal.signal(signal.SIGTERM, shutdown)
        signal.signal(signal.SIGINT, shutdown)

    # ----------------- Kafka 初始化 & 快照恢复 -----------------
    def _init_consumer(self) -> None:
        self.consumer = KPConsumer(
            bootstrap_servers=self.kafka_conf.bootstrap_servers,
            group_id=self.kafka_conf.group_id,
            client_id=self.kafka_conf.client_id,
            auto_offset_reset=self.kafka_conf.auto_offset_reset,
            enable_auto_commit=False,  # 手动管理 offset
            value_deserializer=lambda v: v.decode("utf-8", "ignore"),
            key_deserializer=lambda k: k.decode("utf-8", "ignore"),
            max_poll_records=500,
        )

        logger.info("Kafka consumer initialized, topic=%s", self.kafka_conf.topic_name)

        if not self._load_snapshot():
            self.consumer.subscribe([self.kafka_conf.topic_name])
            logger.info("No snapshot, subscribe from %s", self.kafka_conf.auto_offset_reset)

        self.last_snapshot_time = time.time()

    def _load_snapshot(self) -> bool:
        """
        从 Redis 恢复内存状态 + 消费位点
        """
        try:
            raw = self.redis_client.get(self.snapshot_conf.snapshot_key)
            if not raw:
                logger.info("No snapshot in Redis")
                return False

            snap = json.loads(raw)
            self.state = snap.get("data", {})
            offsets = snap.get("offsets", {})

            if not offsets or not self.consumer:
                return False

            # 简化：单 topic，多分区
            partitions = []
            for p_str, offset in offsets.items():
                tp = TopicPartition(self.kafka_conf.topic_name, int(p_str))
                partitions.append(tp)

            self.consumer.assign(partitions)
            for tp in partitions:
                offset = offsets.get(str(tp.partition))
                if offset is not None:
                    self.consumer.seek(tp, offset)
                    logger.info("Seek partition %s to offset %s", tp.partition, offset)

            # 也可以在这里立即写一份本地 state JSON，保持一致
            self._dump_full_state()
            return True

        except Exception as e:
            logger.exception("Failed to load snapshot: %s", e)
            return False

    # ----------------- 主消费循环 -----------------
    def _consume_loop(self) -> None:
        assert self.consumer is not None
        logger.info("Start consuming loop...")

        while True:
            # 定时保存快照
            if time.time() - self.last_snapshot_time > self.snapshot_conf.snapshot_interval_seconds:
                self._save_snapshot()

            msg_pack = self.consumer.poll(timeout_ms=60_000)
            if not msg_pack:
                continue

            for tp, messages in msg_pack.items():
                logger.info("Partition %s: %d messages", tp.partition, len(messages))
                for msg in messages:
                    self._process_message(msg)

    def _process_message(self, msg) -> None:
        try:
            payload = json.loads(msg.value)

            # 过滤：比如根据 key 前缀 / 某些字段过滤掉无关消息
            if self.kafka_conf.filter_key_prefix and msg.key:
                if not msg.key.startswith(self.kafka_conf.filter_key_prefix):
                    return

            # 记录原始消息（调试可关掉）
            self._append_raw_kafka_log(payload)

            # 调用业务处理函数更新 state
            self.state_handler(payload, self.state)

            # 记录增量（这里假设 payload 有 id 字段，仅示例）
            entity_id = payload.get("id")
            if entity_id is not None:
                self.increment_state[entity_id] = payload

            # 如果是“部署/发布”类型消息，则：
            # 1. 立刻存快照
            # 2. 更新本地 JSON 文件
            # 3. 触发下游刷新接口
            if self.deploy_event_detector(payload):
                logger.info("Detected deploy event, flush state & trigger refresh")
                self._save_snapshot()
                self._dump_full_state()
                self._dump_increment_state()
                self._trigger_refresh()

        except Exception as e:
            logger.exception("Error processing message: %s", e)

    # ----------------- 快照 & 本地 JSON -----------------
    def _save_snapshot(self) -> None:
        if not self.consumer:
            return

        try:
            offsets = {
                str(tp.partition): self.consumer.position(tp)
                for tp in self.consumer.assignment()
            }
            if not offsets:
                logger.warning("No partitions assigned, skip snapshot")
                return

            snap = {
                "data": self.state,
                "offsets": offsets,
                "timestamp": time.time(),
            }
            self.redis_client.set(self.snapshot_conf.snapshot_key, json.dumps(snap))
            self.last_snapshot_time = time.time()
            logger.info("Snapshot saved: %s", offsets)
        except Exception as e:
            logger.exception("Failed to save snapshot: %s", e)

    def _dump_full_state(self) -> None:
        self._write_json(self.state, self.file_paths.state_json)

    def _dump_increment_state(self) -> None:
        self._write_json(self.increment_state, self.file_paths.increment_json)
        self.increment_state = {}

    def _append_raw_kafka_log(self, payload: Dict[str, Any]) -> None:
        self.file_paths.raw_kafka_log.parent.mkdir(parents=True, exist_ok=True)
        with self.file_paths.raw_kafka_log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")

    @staticmethod
    def _write_json(data: Any, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    # ----------------- 下游刷新 -----------------
    def _trigger_refresh(self) -> None:
        if not self.refresh_url:
            return

        def _task():
            try:
                resp = requests.get(self.refresh_url, timeout=30)
                resp.raise_for_status()
                logger.info("Refresh triggered -> %s, status=%s", self.refresh_url, resp.status_code)
            except Exception as e:
                logger.exception("Failed to trigger refresh: %s", e)

        t = threading.Thread(target=_task, name="trigger-refresh", daemon=True)
        t.start()

    # ----------------- 清理 -----------------
    def _cleanup(self) -> None:
        if self.consumer:
            self.consumer.close()
            logger.info("Kafka consumer closed")


# ================== 使用示例（业务只改 handler 和配置） ==================
def example_state_handler(payload: Dict[str, Any], state: Dict[str, Any]) -> None:
    """
    这里放“如何把一条 Kafka 消息合并进内存结构”的业务逻辑。
    示例：按 type 分发、自定义字段更新等。
    """
    entity_type = payload.get("type")
    entity_id = payload.get("id")

    if not entity_type or entity_id is None:
        return

    bucket = state.setdefault(entity_type, {})
    bucket[entity_id] = payload


def example_deploy_detector(payload: Dict[str, Any]) -> bool:
    # 例如：某个字段标记为 “DEPLOY” 代表一次集体发布
    return payload.get("event") == "DEPLOY"


if __name__ == "__main__":
    kafka_conf = KafkaConfig(
        bootstrap_servers="KAFKA_BOOTSTRAP",
        group_id="my_group",
        client_id="my_client",
        topic_name="my_topic",
        auto_offset_reset="earliest",
    )
    snapshot_conf = SnapshotConfig(
        redis_url="redis://localhost:6379/0",
        snapshot_key="my_service:kafka_snapshot",
        snapshot_interval_seconds=3600,
    )
    file_paths = FilePaths(
        state_json=Path("./data/state_full.json"),
        increment_json=Path("./data/state_increment.json"),
        raw_kafka_log=Path("./data/raw_kafka.log"),
    )

    consumer = KafkaStateConsumer(
        kafka_conf=kafka_conf,
        snapshot_conf=snapshot_conf,
        file_paths=file_paths,
        state_handler=example_state_handler,
        deploy_event_detector=example_deploy_detector,
        refresh_url="http://your-service/refresh-index",
    )
    consumer.run()