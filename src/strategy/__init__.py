"""
QuantPro 策略模块

提供策略开发的基类和工具
"""

from .base import Strategy, Signal, SignalGenerator
from .examples.dual_ma import DualMaStrategy
from .examples.momentum import MomentumStrategy

__all__ = [
    "Strategy",
    "Signal",
    "SignalGenerator",
    "DualMaStrategy",
    "MomentumStrategy",
]
