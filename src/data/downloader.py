"""
数据下载器模块

提供批量数据下载功能
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import List, Optional
from loguru import logger

from .akshare_data import AkShareDataSource
from .database import Database


class DataDownloader:
    """
    数据下载器类
    
    用于批量下载和更新股票数据
    """
    
    def __init__(self):
        self.data_source = AkShareDataSource()
        self.db = Database()
        logger.info("数据下载器初始化成功")
    
    def download_single(self, symbol: str, exchange: str,
                        start_date: str, end_date: str,
                        update: bool = True) -> bool:
        """
        下载单只股票数据
        
        Args:
            symbol: 股票代码
            exchange: 交易所
            start_date: 开始日期
            end_date: 结束日期
            update: 是否更新已有数据
            
        Returns:
            是否成功
        """
        try:
            logger.info(f"下载 {symbol}.{exchange} 数据...")
            
            # 获取数据
            data = self.data_source.get_daily_data(symbol, exchange, start_date, end_date)
            
            if len(data) == 0:
                logger.warning(f"未获取到 {symbol} 数据")
                return False
            
            # 保存到数据库
            self.db.save_kline(data, symbol, exchange)
            
            logger.info(f"下载完成 - {len(data)} 条数据")
            return True
            
        except Exception as e:
            logger.error(f"下载失败 {symbol}: {e}")
            return False
    
    def download_list(self, stock_list: List[dict],
                      start_date: str, end_date: str,
                      max_workers: int = 5) -> dict:
        """
        批量下载股票数据
        
        Args:
            stock_list: 股票列表 [{'symbol': '600519', 'exchange': 'SH'}, ...]
            start_date: 开始日期
            end_date: 结束日期
            max_workers: 最大并发数
            
        Returns:
            下载结果统计
        """
        logger.info(f"开始批量下载 - 共 {len(stock_list)} 只股票")
        
        success_count = 0
        fail_count = 0
        failed_symbols = []
        
        for i, stock in enumerate(stock_list, 1):
            symbol = stock.get('symbol')
            exchange = stock.get('exchange', 'SH')
            
            logger.info(f"[{i}/{len(stock_list)}] 下载 {symbol}.{exchange}")
            
            if self.download_single(symbol, exchange, start_date, end_date):
                success_count += 1
            else:
                fail_count += 1
                failed_symbols.append(symbol)
        
        result = {
            'total': len(stock_list),
            'success': success_count,
            'fail': fail_count,
            'failed_symbols': failed_symbols[:10],  # 只显示前 10 个失败的
        }
        
        logger.info(f"下载完成 - 成功：{success_count}, 失败：{fail_count}")
        
        return result
    
    def update_latest(self, symbol: str, exchange: str) -> bool:
        """
        更新最新数据
        
        Args:
            symbol: 股票代码
            exchange: 交易所
            
        Returns:
            是否成功
        """
        # 获取最后一条数据的日期
        # 简化实现：下载最近 30 天数据
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=30)).strftime('%Y%m%d')
        
        return self.download_single(symbol, exchange, start_date, end_date)


if __name__ == "__main__":
    # 测试代码
    logger.info("=== 数据下载器测试 ===")
    
    downloader = DataDownloader()
    
    # 测试下载单只股票
    logger.info("\n测试：下载贵州茅台数据")
    downloader.download_single('600519', 'SH', '20240101', '20241231')
