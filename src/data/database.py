"""
数据库模块 - 使用 SQLite 存储金融数据

支持：
- K 线数据（日线、分钟线）
- 股票基本信息
- 财务数据
- 回测结果
"""

import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import contextmanager

import pandas as pd


class Database:
    """量化交易数据库管理类"""
    
    def __init__(self, db_path: Optional[str] = None):
        """
        初始化数据库
        
        Args:
            db_path: 数据库文件路径，默认为 data/quant_system.db
        """
        if db_path is None:
            db_dir = Path(__file__).parent.parent.parent / "data"
            db_dir.mkdir(exist_ok=True)
            db_path = db_dir / "quant_system.db"
        
        self.db_path = Path(db_path)
        self._init_tables()
    
    @contextmanager
    def get_connection(self):
        """获取数据库连接上下文管理器"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def _init_tables(self):
        """初始化数据表"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # K 线数据表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS kline (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    exchange TEXT NOT NULL,
                    date TEXT NOT NULL,
                    time TEXT,
                    period TEXT DEFAULT '1d',
                    open REAL,
                    high REAL,
                    low REAL,
                    close REAL,
                    volume REAL,
                    amount REAL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, exchange, date, time, period)
                )
            """)
            
            # 股票信息表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS stock_info (
                    symbol TEXT PRIMARY KEY,
                    name TEXT,
                    exchange TEXT,
                    list_date TEXT,
                    delist_date TEXT,
                    status TEXT,
                    industry TEXT,
                    market_cap REAL,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 回测结果表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS backtest_result (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    strategy_name TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    initial_capital REAL,
                    final_capital REAL,
                    total_return REAL,
                    annual_return REAL,
                    sharpe_ratio REAL,
                    max_drawdown REAL,
                    total_trades INTEGER,
                    win_rate REAL,
                    result_data TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 交易记录表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trade_record (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    strategy_name TEXT,
                    symbol TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    price REAL NOT NULL,
                    volume REAL NOT NULL,
                    amount REAL,
                    commission REAL,
                    trade_time TEXT NOT NULL,
                    order_id TEXT,
                    remark TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
    
    def save_kline(self, df: pd.DataFrame, symbol: str, exchange: str, period: str = '1d'):
        """
        保存 K 线数据
        
        Args:
            df: DataFrame，包含 open, high, low, close, volume 等列
            symbol: 股票代码
            exchange: 交易所
            period: 周期 (1d, 1h, 1m 等)
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            for _, row in df.iterrows():
                date_str = str(row.get('date', ''))
                time_str = str(row.get('time', ''))
                
                cursor.execute("""
                    INSERT OR REPLACE INTO kline 
                    (symbol, exchange, date, time, period, open, high, low, close, volume, amount)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    symbol, exchange, date_str, time_str, period,
                    row.get('open'), row.get('high'), row.get('low'),
                    row.get('close'), row.get('volume'), row.get('amount')
                ))
            
            conn.commit()
    
    def get_kline(self, symbol: str, exchange: str, start_date: str, 
                  end_date: str, period: str = '1d') -> pd.DataFrame:
        """
        获取 K 线数据
        
        Args:
            symbol: 股票代码
            exchange: 交易所
            start_date: 开始日期
            end_date: 结束日期
            period: 周期
            
        Returns:
            DataFrame 包含 K 线数据
        """
        with self.get_connection() as conn:
            query = """
                SELECT date, time, open, high, low, close, volume, amount
                FROM kline
                WHERE symbol = ? AND exchange = ? AND period = ?
                AND date >= ? AND date <= ?
                ORDER BY date, time
            """
            df = pd.read_sql_query(query, conn, params=(symbol, exchange, period, start_date, end_date))
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            return df
    
    def save_stock_info(self, stock_info: Dict[str, Any]):
        """保存股票信息"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO stock_info 
                (symbol, name, exchange, list_date, status, industry, market_cap)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                stock_info.get('symbol'),
                stock_info.get('name'),
                stock_info.get('exchange'),
                stock_info.get('list_date'),
                stock_info.get('status'),
                stock_info.get('industry'),
                stock_info.get('market_cap')
            ))
            conn.commit()
    
    def save_backtest_result(self, result: Dict[str, Any]):
        """保存回测结果"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO backtest_result 
                (strategy_name, symbol, start_date, end_date, initial_capital,
                 final_capital, total_return, annual_return, sharpe_ratio,
                 max_drawdown, total_trades, win_rate, result_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                result.get('strategy_name'),
                result.get('symbol'),
                result.get('start_date'),
                result.get('end_date'),
                result.get('initial_capital'),
                result.get('final_capital'),
                result.get('total_return'),
                result.get('annual_return'),
                result.get('sharpe_ratio'),
                result.get('max_drawdown'),
                result.get('total_trades'),
                result.get('win_rate'),
                str(result.get('result_data', {}))
            ))
            conn.commit()
    
    def get_backtest_results(self, strategy_name: Optional[str] = None) -> List[Dict]:
        """获取回测结果"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if strategy_name:
                cursor.execute("SELECT * FROM backtest_result WHERE strategy_name = ? ORDER BY created_at DESC",
                             (strategy_name,))
            else:
                cursor.execute("SELECT * FROM backtest_result ORDER BY created_at DESC")
            return [dict(row) for row in cursor.fetchall()]
    
    def save_trade_record(self, record: Dict[str, Any]):
        """保存交易记录"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO trade_record 
                (strategy_name, symbol, direction, price, volume, amount, commission, trade_time, order_id, remark)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                record.get('strategy_name'),
                record.get('symbol'),
                record.get('direction'),
                record.get('price'),
                record.get('volume'),
                record.get('amount'),
                record.get('commission'),
                record.get('trade_time'),
                record.get('order_id'),
                record.get('remark')
            ))
            conn.commit()


def init_db(db_path: Optional[str] = None) -> Database:
    """初始化数据库"""
    return Database(db_path)
