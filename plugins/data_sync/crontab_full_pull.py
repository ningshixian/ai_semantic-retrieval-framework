import subprocess
import requests
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from zoneinfo import ZoneInfo
from datetime import datetime

"""
一个任务拉取全量数据（可以是子进程或内部函数），后两个任务依次触发全量向量/索引更新接口。
"""

# ================== 配置 ==================
TIMEZONE = ZoneInfo("Asia/Shanghai")

FULL_DATA_SCRIPT = "fetch_full_data.py"  # 你自己的全量拉取脚本或换成函数
FULL_UPDATE_URL = "http://your-service/full-update"
FULL_UPDATE_RECOMMEND_URL = "http://your-service/full-update-recommend"


def now_str() -> str:
    return datetime.now(TIMEZONE).strftime("%Y-%m-%d %H:%M:%S")


# ================== 任务 1：拉取全量数据 ==================
def job_fetch_full_data():
    print(f"{now_str()} [job_fetch_full_data] start")
    proc = subprocess.Popen(["python", FULL_DATA_SCRIPT])
    rc = proc.wait()
    if rc == 0:
        print(f"{now_str()} [job_fetch_full_data] success")
    else:
        print(f"{now_str()} [job_fetch_full_data] failed, returncode={rc}")


# ================== 任务 2：触发主索引全量更新 ==================
def job_full_update():
    print(f"{now_str()} [job_full_update] start")
    try:
        resp = requests.get(FULL_UPDATE_URL, timeout=300)
        if resp.status_code == 200:
            print(f"{now_str()} [job_full_update] success")
        else:
            print(f"{now_str()} [job_full_update] failed, status={resp.status_code}")
    except Exception as e:
        print(f"{now_str()} [job_full_update] error: {e}")


def main():
    print(f"Scheduler timezone: {TIMEZONE}")
    print(f"Local time now: {datetime.now()}")
    print(f"Timezone time: {datetime.now(TIMEZONE)}")

    scheduler = BlockingScheduler(timezone=TIMEZONE)

    # 示例：每天 00:30 拉取全量数据
    scheduler.add_job(
        job_fetch_full_data,
        trigger=CronTrigger.from_crontab("30 0 * * *", timezone=TIMEZONE),
        id="full_data_fetch",
    )

    # 00:35 触发主索引全量更新
    scheduler.add_job(
        job_full_update,
        trigger=CronTrigger.from_crontab("35 0 * * *", timezone=TIMEZONE),
        id="full_update",
    )

    scheduler.start()


if __name__ == "__main__":
    main()