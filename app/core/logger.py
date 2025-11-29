import sys
from pathlib import Path
from loguru import logger
from app.core.config import settings


def setup_logger():
    logger.remove()
    
    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<level>{message}</level>"
    )
    
    logger.add(sys.stdout, format=log_format, level="INFO", colorize=True)
    
    log_path = Path("logs")
    log_path.mkdir(exist_ok=True)
    
    logger.add(
        log_path / "bot_{time:YYYY-MM-DD}.log",
        format=log_format,
        level="DEBUG",
        rotation="00:00",
        retention="30 days",
        encoding="utf-8",
    )
    
    return logger


log = setup_logger()
