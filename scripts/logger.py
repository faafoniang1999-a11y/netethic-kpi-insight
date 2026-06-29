"""
logger.py — Configuration du logging pour le pipeline School Analytics
"""

import logging
import os
from datetime import datetime
from config import PIPELINE

def get_logger(name: str) -> logging.Logger:
    """
    Retourner un logger configure avec handler fichier + console.
    
    Args:
        name: Nom du module (ex: 'extract', 'transform', 'load')
    
    Returns:
        logging.Logger configure
    """
    os.makedirs(PIPELINE['log_dir'], exist_ok=True)

    log_file = os.path.join(
        PIPELINE['log_dir'],
        f"pipeline_{datetime.now().strftime('%Y%m%d')}.log"
    )

    level = getattr(logging, PIPELINE['log_level'], logging.INFO)

    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Eviter les handlers en double si le logger existe deja
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(name)-15s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Handler console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Handler fichier
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
