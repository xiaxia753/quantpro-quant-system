#!/usr/bin/env python3
"""
回测运行脚本

使用方法:
    python scripts/run_backtest.py --strategy dual_ma --symbol 600519 --start 20240101 --end 20241231
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime
from loguru import logger

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data.database import Database
from src.data.akshare_data import AkShareDataSource
from src.backtest.engine import BacktestEngine
from src.strategy.examples.dual_ma import DualMaStrategy
from src.strategy.examples.momentum import MomentumStrategy


def setup_logger():
    """配置日志"""
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
        level="INFO",
    )
    logger.add(
        "logs/backtest_{time:YYYYMMDD}.log",
        rotation="1 day",
        retention="7 days",
        level="DEBUG",
    )


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='QuantPro 回测运行脚本')
    parser.add_argument('--strategy', type=str, default='dual_ma',
                        choices=['dual_ma', 'momentum'],
                        help='策略名称')
    parser.add_argument('--symbol', type=str, default='600519',
                        help='股票代码')
    parser.add_argument('--start', type=str, default='20240101',
                        help='开始日期 (YYYYMMDD)')
    parser.add_argument('--end', type=str, default='20241231',
                        help='结束日期 (YYYYMMDD)')
    parser.add_argument('--capital', type=float, default=100000,
                        help='初始资金')
    parser.add_argument('--short-window', type=int, default=5,
                        help='短期均线周期 (双均线策略)')
    parser.add_argument('--long-window', type=int, default=20,
                        help='长期均线周期 (双均线策略)')
    
    args = parser.parse_args()
    
    # 配置日志
    setup_logger()
    
    logger.info("=" * 60)
    logger.info("QuantPro 回测系统")
    logger.info("=" * 60)
    
    # 确定交易所
    if args.symbol.startswith('6'):
        exchange = 'SH'
    elif args.symbol.startswith(('0', '3')):
        exchange = 'SZ'
    else:
        exchange = 'SH'  # 默认
    
    logger.info(f"股票代码：{args.symbol}.{exchange}")
    logger.info(f"回测区间：{args.start} 至 {args.end}")
    
    # 尝试从数据库加载数据
    db = Database()
    data = db.get_kline(args.symbol, exchange, args.start, args.end)
    
    if len(data) == 0:
        logger.info("数据库无数据，从 AkShare 获取...")
        try:
            data_source = AkShareDataSource()
            data = data_source.get_daily_data(args.symbol, exchange, args.start, args.end)
            if len(data) > 0:
                data.set_index('date', inplace=True)
                # 保存到数据库
                db.save_kline(data, args.symbol, exchange)
                logger.info("数据已保存到数据库")
        except Exception as e:
            logger.error(f"获取数据失败：{e}")
            return 1
    
    if len(data) == 0:
        logger.error("未获取到数据")
        return 1
    
    logger.info(f"数据条数：{len(data)}")
    
    # 创建策略
    if args.strategy == 'dual_ma':
        strategy = DualMaStrategy(
            short_window=args.short_window,
            long_window=args.long_window
        )
    elif args.strategy == 'momentum':
        strategy = MomentumStrategy()
    else:
        logger.error(f"未知策略：{args.strategy}")
        return 1
    
    logger.info(f"策略：{strategy.name}")
    logger.info(f"策略参数：{strategy.params}")
    
    # 创建回测引擎
    engine = BacktestEngine(initial_capital=args.capital)
    engine.set_strategy(strategy)
    engine.set_data(data, f"{args.symbol}.{exchange}")
    
    # 运行回测
    results = engine.run()
    
    # 保存结果
    output_path = Path(__file__).parent.parent / "results" / f"backtest_{args.symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    output_path.parent.mkdir(exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("QuantPro 回测结果\n")
        f.write("=" * 60 + "\n\n")
        for key, value in results.items():
            if isinstance(value, float):
                f.write(f"{key}: {value:.4f}\n")
            else:
                f.write(f"{key}: {value}\n")
    
    logger.info(f"结果已保存到：{output_path}")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
