#!/usr/bin/env python3
"""
数据下载脚本

使用方法:
    python scripts/download_data.py --symbol 600519 --start 20240101 --end 20241231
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


def setup_logger():
    """配置日志"""
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
        level="INFO",
    )


def download_stock_data(symbol: str, exchange: str, start_date: str, end_date: str):
    """
    下载股票数据并保存到数据库
    
    Args:
        symbol: 股票代码
        exchange: 交易所
        start_date: 开始日期
        end_date: 结束日期
    """
    logger.info(f"开始下载 {symbol}.{exchange} 数据...")
    
    # 获取数据
    data_source = AkShareDataSource()
    data = data_source.get_daily_data(symbol, exchange, start_date, end_date)
    
    if len(data) == 0:
        logger.warning("未获取到数据")
        return False
    
    logger.info(f"获取到 {len(data)} 条数据")
    
    # 保存到数据库
    db = Database()
    db.save_kline(data, symbol, exchange)
    
    logger.info("数据已保存到数据库")
    
    # 获取股票信息
    stock_info = data_source.get_stock_info(symbol, exchange)
    if stock_info:
        db.save_stock_info(stock_info)
        logger.info("股票信息已保存")
    
    return True


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='QuantPro 数据下载脚本')
    parser.add_argument('--symbol', type=str, required=True,
                        help='股票代码')
    parser.add_argument('--exchange', type=str, default='auto',
                        choices=['auto', 'SH', 'SZ', 'HK', 'US'],
                        help='交易所')
    parser.add_argument('--start', type=str, default='20240101',
                        help='开始日期 (YYYYMMDD)')
    parser.add_argument('--end', type=str, default='20241231',
                        help='结束日期 (YYYYMMDD)')
    parser.add_argument('--all', action='store_true',
                        help='下载全部 A 股数据')
    
    args = parser.parse_args()
    
    # 配置日志
    setup_logger()
    
    logger.info("=" * 60)
    logger.info("QuantPro 数据下载工具")
    logger.info("=" * 60)
    
    if args.all:
        # 下载全部 A 股数据
        logger.info("获取 A 股列表...")
        data_source = AkShareDataSource()
        stock_list = data_source.get_stock_list('A')
        
        logger.info(f"共 {len(stock_list)} 只股票")
        
        success_count = 0
        for _, row in stock_list.iterrows():
            symbol = row['symbol']
            exchange = row['exchange']
            try:
                if download_stock_data(symbol, exchange, args.start, args.end):
                    success_count += 1
            except Exception as e:
                logger.error(f"下载 {symbol} 失败：{e}")
        
        logger.info(f"下载完成 - 成功：{success_count}, 失败：{len(stock_list) - success_count}")
    else:
        # 下载单只股票
        if args.exchange == 'auto':
            if args.symbol.startswith('6'):
                exchange = 'SH'
            elif args.symbol.startswith(('0', '3')):
                exchange = 'SZ'
            else:
                logger.error("无法自动判断交易所，请指定 --exchange 参数")
                return 1
        else:
            exchange = args.exchange
        
        success = download_stock_data(args.symbol, exchange, args.start, args.end)
        return 0 if success else 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
