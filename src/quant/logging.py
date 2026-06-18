"""统一日志配置: 基于 loguru。"""
from __future__ import annotations

import sys
from functools import lru_cache

from loguru import logger

from quant.config import PROJECT_ROOT

_LOG_FORMAT = (
    "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>"
)


@lru_cache
def setup_logging(level: str = "INFO") -> None:
    """初始化日志: 控制台 + 文件 (按天滚动)。lru_cache 保证只配置一次。"""
    logger.remove()
    logger.add(sys.stderr, format=_LOG_FORMAT, level=level, colorize=True)
    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    logger.add(
        log_dir / "quant_{time:YYYYMMDD}.log",
        rotation="00:00",
        retention="30 days",
        level=level,
        encoding="utf-8",
    )


def get_logger():
    """获取已配置的 logger。"""
    setup_logging()
    return logger
