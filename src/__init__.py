"""
QuantPro 主模块
"""

__version__ = "0.1.0"
__author__ = "QuantPro Team"

from src.data import Database, AkShareDataSource
from src.strategy import Strategy, Signal, DualMaStrategy
from src.backtest import BacktestEngine, PerformanceAnalyzer

__all__ = [
    "Database",
    "AkShareDataSource",
    "Strategy",
    "Signal",
    "DualMaStrategy",
    "BacktestEngine",
    "PerformanceAnalyzer",
]
