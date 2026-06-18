"""全局配置: 使用 pydantic-settings 从 .env / 环境变量加载。"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录 (src/quant/config.py -> 上溯两级)
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """平台配置。所有字段可通过 .env 或环境变量覆盖。"""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- 数据源凭证 ---
    tushare_token: str = Field(default="", alias="TUSHARE_TOKEN")

    # --- 数据湖路径 ---
    data_dir: Path = PROJECT_ROOT / "data"

    # --- 限频参数 (免费档保守值; 升级积分后可调高) ---
    # daily 接口: 50次/分钟; daily_basic/adj_factor: 1次/小时
    rate_per_min_default: int = 50
    rate_per_min_slow: int = 1  # 受 1次/小时限制的接口, 调用间隔由调度控制

    # --- 实时爬虫控频 (防止被新浪/东财封 IP) ---
    realtime_poll_seconds: int = 60  # 盘中轮询间隔

    # --- 回测成本假设 (A股) ---
    commission_rate: float = 0.0003  # 佣金 万三 (双边)
    stamp_duty_rate: float = 0.0005  # 印花税 (卖出单边)
    slippage_rate: float = 0.001  # 滑点假设

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def curated_dir(self) -> Path:
        return self.data_dir / "curated"

    @property
    def features_dir(self) -> Path:
        return self.data_dir / "features"

    @property
    def realtime_dir(self) -> Path:
        return self.data_dir / "realtime"

    def ensure_dirs(self) -> None:
        """创建数据湖各分区目录 (幂等)。"""
        for d in (self.raw_dir, self.curated_dir, self.features_dir, self.realtime_dir):
            d.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """单例配置访问入口。"""
    return Settings()
