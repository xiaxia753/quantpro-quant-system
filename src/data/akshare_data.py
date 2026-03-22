"""
AkShare 数据源模块

使用 AkShare 获取 A 股、港股、美股等金融市场数据
文档：https://akshare.akfamily.xyz/
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from loguru import logger

try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    logger.warning("AkShare 未安装，请运行：pip install akshare")


class AkShareDataSource:
    """AkShare 数据源类"""
    
    def __init__(self):
        if not AKSHARE_AVAILABLE:
            raise ImportError("AkShare 未安装")
        
        logger.info("AkShare 数据源初始化成功")
    
    def get_stock_list(self, market: str = 'A') -> pd.DataFrame:
        """
        获取股票列表
        
        Args:
            market: 市场类型 ('A', 'HK', 'US')
            
        Returns:
            DataFrame 包含股票列表
        """
        try:
            if market == 'A':
                # A 股股票列表
                df = ak.stock_info_a_code_name()
                df.columns = ['symbol', 'name']
                df['exchange'] = df['symbol'].apply(lambda x: 'SZ' if x.startswith(('0', '3')) else 'SH')
            elif market == 'HK':
                # 港股股票列表
                df = ak.stock_hk_spot()
                df = df[['symbol', 'name']]
                df['exchange'] = 'HK'
            elif market == 'US':
                # 美股股票列表
                df = ak.stock_us_spot()
                df = df[['symbol', 'name']]
                df['exchange'] = 'US'
            else:
                raise ValueError(f"不支持的市场类型：{market}")
            
            logger.info(f"获取 {market} 股列表成功，共 {len(df)} 只股票")
            return df
            
        except Exception as e:
            logger.error(f"获取股票列表失败：{e}")
            return pd.DataFrame()
    
    def get_daily_data(self, symbol: str, exchange: str, 
                       start_date: str, end_date: str) -> pd.DataFrame:
        """
        获取日线数据
        
        Args:
            symbol: 股票代码
            exchange: 交易所 (SH, SZ, HK, US)
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)
            
        Returns:
            DataFrame 包含日线数据
        """
        try:
            # 格式化股票代码
            if exchange in ['SH', 'SZ']:
                symbol_id = f"{exchange.lower()}{symbol}"
                df = ak.stock_zh_a_hist(symbol=symbol, period="daily", 
                                        start_date=start_date, end_date=end_date,
                                        adjust="qfq")
            elif exchange == 'HK':
                symbol_id = f"HK{symbol}"
                df = ak.stock_hk_daily(symbol=symbol, adjust="qfq")
            elif exchange == 'US':
                symbol_id = f"US{symbol}"
                df = ak.stock_us_hist(symbol=symbol, period="daily",
                                      start_date=start_date, end_date=end_date,
                                      adjust="qfq")
            else:
                raise ValueError(f"不支持的交易所：{exchange}")
            
            # 标准化列名
            df = self._standardize_columns(df)
            
            logger.info(f"获取 {symbol_id} 日线数据成功，共 {len(df)} 条")
            return df
            
        except Exception as e:
            logger.error(f"获取日线数据失败 {symbol}: {e}")
            return pd.DataFrame()
    
    def get_minute_data(self, symbol: str, exchange: str, 
                        period: str = '1', start_date: str = '', 
                        end_date: str = '') -> pd.DataFrame:
        """
        获取分钟线数据
        
        Args:
            symbol: 股票代码
            exchange: 交易所
            period: 周期 ('1', '5', '15', '30', '60')
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            DataFrame 包含分钟线数据
        """
        try:
            if exchange in ['SH', 'SZ']:
                df = ak.stock_zh_a_hist_min_em(symbol=symbol, period=period,
                                               start_date=start_date, end_date=end_date)
            else:
                raise ValueError(f"分钟线数据仅支持 A 股")
            
            df = self._standardize_columns(df)
            
            logger.info(f"获取 {symbol} 分钟线数据成功，共 {len(df)} 条")
            return df
            
        except Exception as e:
            logger.error(f"获取分钟线数据失败 {symbol}: {e}")
            return pd.DataFrame()
    
    def get_stock_info(self, symbol: str, exchange: str) -> Dict:
        """
        获取股票基本信息
        
        Args:
            symbol: 股票代码
            exchange: 交易所
            
        Returns:
            股票信息字典
        """
        try:
            if exchange in ['SH', 'SZ']:
                df = ak.stock_individual_info_em(symbol=symbol)
                info = {
                    'symbol': symbol,
                    'exchange': exchange,
                    'name': df[df['item'] == '股票简称']['value'].values[0] if len(df) > 0 else '',
                }
            else:
                info = {'symbol': symbol, 'exchange': exchange}
            
            return info
            
        except Exception as e:
            logger.error(f"获取股票信息失败 {symbol}: {e}")
            return {}
    
    def _standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化 DataFrame 列名"""
        # 列名映射
        column_map = {
            '日期': 'date',
            '开盘': 'open',
            '最高': 'high',
            '最低': 'low',
            '收盘': 'close',
            '成交量': 'volume',
            '成交额': 'amount',
            '振幅': 'amplitude',
            '涨跌幅': 'pct_change',
            '涨跌额': 'change',
            '换手率': 'turnover_rate',
        }
        
        df = df.rename(columns=column_map)
        
        # 确保日期列存在
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
        
        return df


def download_stock_data(symbol: str, exchange: str, 
                        start_date: str, end_date: str,
                        save_path: Optional[str] = None) -> pd.DataFrame:
    """
    下载股票数据并保存
    
    Args:
        symbol: 股票代码
        exchange: 交易所
        start_date: 开始日期 (YYYYMMDD)
        end_date: 结束日期 (YYYYMMDD)
        save_path: 保存路径 (CSV)
        
    Returns:
        DataFrame 包含股票数据
    """
    data_source = AkShareDataSource()
    df = data_source.get_daily_data(symbol, exchange, start_date, end_date)
    
    if save_path and len(df) > 0:
        df.to_csv(save_path, index=False)
        logger.info(f"数据已保存到：{save_path}")
    
    return df


if __name__ == "__main__":
    # 测试代码
    logger.info("=== AkShare 数据源测试 ===")
    
    data_source = AkShareDataSource()
    
    # 测试获取股票列表
    logger.info("\n测试 1: 获取 A 股列表")
    stock_list = data_source.get_stock_list('A')
    print(f"股票数量：{len(stock_list)}")
    print(stock_list.head())
    
    # 测试获取日线数据
    logger.info("\n测试 2: 获取贵州茅台日线数据")
    df = data_source.get_daily_data('600519', 'SH', '20240101', '20241231')
    print(f"数据条数：{len(df)}")
    print(df.head())
    
    # 测试保存数据
    logger.info("\n测试 3: 保存数据到 CSV")
    download_stock_data('600519', 'SH', '20240101', '20241231', 
                        '/tmp/600519_2024.csv')
