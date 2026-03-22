"""
QuantPro 量化交易系统 - Phase 4: 风控系统
合规检查模块

功能：
- 股票黑名单检查
- 交易时间检查
- 交易频率限制
- ST 股票检查
- 停牌股票检查
- 资金合规检查
"""

import pandas as pd
from typing import Dict, List, Set, Optional, Tuple
from datetime import datetime, time, timedelta
from enum import Enum
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ComplianceRule(Enum):
    """合规规则类型"""
    BLACKLIST = "blacklist"              # 黑名单检查
    ST_STOCK = "st_stock"                # ST 股票检查
    SUSPENDED = "suspended"              # 停牌检查
    TRADING_TIME = "trading_time"        # 交易时间检查
    TRADE_FREQUENCY = "trade_frequency"  # 交易频率限制
    CAPITAL_ADEQUACY = "capital_adequacy" # 资金充足性
    LEVERAGE_LIMIT = "leverage_limit"    # 杠杆限制


class ComplianceChecker:
    """合规检查器"""
    
    def __init__(self):
        # 黑名单股票池
        self.blacklist: Set[str] = set()
        
        # ST 股票池（简化版，实际需要实时数据）
        self.st_stocks: Set[str] = set()
        
        # 停牌股票池（需要实时数据）
        self.suspended_stocks: Set[str] = set()
        
        # 交易记录 {stock_code: [trade_times]}
        self.trade_history: Dict[str, List[datetime]] = {}
        
        # 交易时间配置
        self.trading_hours = {
            'morning_start': time(9, 30),
            'morning_end': time(11, 30),
            'afternoon_start': time(13, 0),
            'afternoon_end': time(15, 0)
        }
        
        # 交易频率限制
        self.max_daily_trades = 10  # 单只股票每日最多交易次数
        
        # 杠杆限制
        self.max_leverage = 1.0  # 最大杠杆倍数（1.0=无杠杆）
    
    def add_to_blacklist(self, stock_codes: List[str], reason: str = ""):
        """
        添加股票到黑名单
        
        Args:
            stock_codes: 股票代码列表
            reason: 加入黑名单原因
        """
        for code in stock_codes:
            self.blacklist.add(code)
        logger.info(f"添加{len(stock_codes)}只股票到黑名单：{reason}")
    
    def remove_from_blacklist(self, stock_codes: List[str]):
        """从黑名单移除股票"""
        for code in stock_codes:
            self.blacklist.discard(code)
        logger.info(f"从黑名单移除{len(stock_codes)}只股票")
    
    def update_st_stocks(self, st_codes: List[str]):
        """更新 ST 股票池"""
        self.st_stocks = set(st_codes)
        logger.info(f"更新 ST 股票池：{len(st_codes)}只")
    
    def update_suspended_stocks(self, suspended_codes: List[str]):
        """更新停牌股票池"""
        self.suspended_stocks = set(suspended_codes)
        logger.info(f"更新停牌股票池：{len(suspended_codes)}只")
    
    def check_blacklist(self, stock_code: str) -> Tuple[bool, str]:
        """
        检查股票是否在黑名单中
        
        Returns:
            (是否合规，提示信息)
        """
        if stock_code in self.blacklist:
            return False, f"❌ 股票{stock_code}在黑名单中，禁止交易"
        return True, f"✅ 股票{stock_code}不在黑名单"
    
    def check_st_stock(self, stock_code: str, allow_st: bool = False) -> Tuple[bool, str]:
        """
        检查是否为 ST 股票
        
        Args:
            allow_st: 是否允许交易 ST 股票
        
        Returns:
            (是否合规，提示信息)
        """
        # 简化判断：代码中包含 ST 标识
        is_st = 'ST' in stock_code.upper() or stock_code in self.st_stocks
        
        if is_st and not allow_st:
            return False, f"❌ 股票{stock_code}是 ST 股票，禁止交易"
        
        if is_st:
            return True, f"⚠️ 股票{stock_code}是 ST 股票，允许交易（已配置）"
        
        return True, f"✅ 股票{stock_code}非 ST 股票"
    
    def check_suspended(self, stock_code: str) -> Tuple[bool, str]:
        """
        检查股票是否停牌
        
        Returns:
            (是否合规，提示信息)
        """
        if stock_code in self.suspended_stocks:
            return False, f"❌ 股票{stock_code}已停牌，禁止交易"
        return True, f"✅ 股票{stock_code}正常交易"
    
    def check_trading_time(self, 
                          check_time: Optional[datetime] = None) -> Tuple[bool, str]:
        """
        检查是否在交易时间内
        
        Returns:
            (是否合规，提示信息)
        """
        if check_time is None:
            check_time = datetime.now()
        
        current_time = check_time.time()
        weekday = check_time.weekday()
        
        # 检查是否工作日
        if weekday >= 5:  # 周末
            return False, f"❌ 非交易日（周末）"
        
        # 检查是否在交易时段
        morning = self.trading_hours['morning_start'] <= current_time <= self.trading_hours['morning_end']
        afternoon = self.trading_hours['afternoon_start'] <= current_time <= self.trading_hours['afternoon_end']
        
        if morning or afternoon:
            return True, f"✅ 在交易时间内"
        else:
            return False, f"❌ 非交易时间（当前{current_time.strftime('%H:%M')}）"
    
    def record_trade(self, stock_code: str, trade_time: Optional[datetime] = None):
        """记录交易"""
        if trade_time is None:
            trade_time = datetime.now()
        
        if stock_code not in self.trade_history:
            self.trade_history[stock_code] = []
        self.trade_history[stock_code].append(trade_time)
        
        # 清理 7 天前的记录
        cutoff = datetime.now() - timedelta(days=7)
        self.trade_history[stock_code] = [
            t for t in self.trade_history[stock_code] if t > cutoff
        ]
    
    def check_trade_frequency(self, 
                             stock_code: str,
                             check_date: Optional[datetime] = None) -> Tuple[bool, str]:
        """
        检查交易频率
        
        Returns:
            (是否合规，提示信息)
        """
        if check_date is None:
            check_date = datetime.now()
        
        check_date_str = check_date.strftime('%Y-%m-%d')
        
        # 统计当日交易次数
        today_trades = [
            t for t in self.trade_history.get(stock_code, [])
            if t.strftime('%Y-%m-%d') == check_date_str
        ]
        
        trade_count = len(today_trades)
        
        if trade_count >= self.max_daily_trades:
            return False, f"❌ 股票{stock_code}今日已交易{trade_count}次，达到上限{self.max_daily_trades}"
        
        return True, f"✅ 股票{stock_code}今日交易{trade_count}/{self.max_daily_trades}次"
    
    def check_capital_adequacy(self,
                               order_value: float,
                               available_cash: float,
                               required_margin: float = 0.0) -> Tuple[bool, str]:
        """
        检查资金充足性
        
        Args:
            order_value: 订单金额
            available_cash: 可用现金
            required_margin: 所需保证金（融资融券）
        
        Returns:
            (是否合规，提示信息)
        """
        total_required = order_value + required_margin
        
        if available_cash < total_required:
            shortfall = total_required - available_cash
            return False, f"❌ 资金不足：需要¥{total_required:,.0f}, 可用¥{available_cash:,.0f}, 缺口¥{shortfall:,.0f}"
        
        return True, f"✅ 资金充足：需要¥{total_required:,.0f}, 可用¥{available_cash:,.0f}"
    
    def check_leverage(self,
                      total_assets: float,
                      equity: float) -> Tuple[bool, str]:
        """
        检查杠杆率
        
        Args:
            total_assets: 总资产
            equity: 净资产
        
        Returns:
            (是否合规，提示信息)
        """
        if equity <= 0:
            return False, "❌ 净资产为负或零"
        
        leverage = total_assets / equity
        
        if leverage > self.max_leverage:
            return False, f"❌ 杠杆率{leverage:.2f}x 超过上限{self.max_leverage:.1f}x"
        
        # 杠杆率预警
        if leverage > self.max_leverage * 0.8:
            return True, f"⚠️ 杠杆率{leverage:.2f}x 接近上限{self.max_leverage:.1f}x"
        
        return True, f"✅ 杠杆率{leverage:.2f}x 在安全范围内"
    
    def full_compliance_check(self,
                             stock_code: str,
                             order_value: float,
                             available_cash: float,
                             total_assets: float,
                             equity: float,
                             allow_st: bool = False,
                             check_time: Optional[datetime] = None) -> Dict:
        """
        完整合规检查
        
        Returns:
            检查结果字典
        """
        results = {
            'timestamp': datetime.now(),
            'stock_code': stock_code,
            'is_compliant': True,
            'checks': {}
        }
        
        # 1. 黑名单检查
        valid, msg = self.check_blacklist(stock_code)
        results['checks']['blacklist'] = {'valid': valid, 'message': msg}
        
        # 2. ST 股票检查
        valid, msg = self.check_st_stock(stock_code, allow_st)
        results['checks']['st_stock'] = {'valid': valid, 'message': msg}
        
        # 3. 停牌检查
        valid, msg = self.check_suspended(stock_code)
        results['checks']['suspended'] = {'valid': valid, 'message': msg}
        
        # 4. 交易时间检查
        valid, msg = self.check_trading_time(check_time)
        results['checks']['trading_time'] = {'valid': valid, 'message': msg}
        
        # 5. 交易频率检查
        valid, msg = self.check_trade_frequency(stock_code, check_time)
        results['checks']['trade_frequency'] = {'valid': valid, 'message': msg}
        
        # 6. 资金充足性检查
        valid, msg = self.check_capital_adequacy(order_value, available_cash)
        results['checks']['capital_adequacy'] = {'valid': valid, 'message': msg}
        
        # 7. 杠杆率检查
        valid, msg = self.check_leverage(total_assets, equity)
        results['checks']['leverage'] = {'valid': valid, 'message': msg}
        
        # 汇总结果
        all_valid = all(check['valid'] for check in results['checks'].values())
        results['is_compliant'] = all_valid
        
        # 生成警告列表
        warnings = [
            check['message'] for check in results['checks'].values()
            if not check['valid'] or check['message'].startswith('⚠️')
        ]
        results['warnings'] = warnings
        
        return results


if __name__ == '__main__':
    # 测试
    print("=" * 60)
    print("合规检查模块测试")
    print("=" * 60)
    
    checker = ComplianceChecker()
    
    print("\n1. 黑名单管理")
    checker.add_to_blacklist(['600123', '000456'], reason="财务造假")
    print(f"   黑名单股票：{checker.blacklist}")
    
    valid, msg = checker.check_blacklist('600519')
    print(f"   检查 600519: {msg}")
    
    valid, msg = checker.check_blacklist('600123')
    print(f"   检查 600123: {msg}")
    
    print("\n2. ST 股票检查")
    checker.update_st_stocks(['ST 康美', 'ST 庞大'])
    
    valid, msg = checker.check_st_stock('600519')
    print(f"   检查 600519: {msg}")
    
    valid, msg = checker.check_st_stock('ST 康美')
    print(f"   检查 ST 康美：{msg}")
    
    print("\n3. 停牌股票检查")
    checker.update_suspended_stocks(['000789'])
    
    valid, msg = checker.check_suspended('600519')
    print(f"   检查 600519: {msg}")
    
    valid, msg = checker.check_suspended('000789')
    print(f"   检查 000789: {msg}")
    
    print("\n4. 交易时间检查")
    # 模拟交易时间
    trading_time = datetime(2026, 3, 24, 10, 30)  # 周二上午
    valid, msg = checker.check_trading_time(trading_time)
    print(f"   检查{trading_time.strftime('%Y-%m-%d %H:%M')}: {msg}")
    
    # 模拟非交易时间
    non_trading_time = datetime(2026, 3, 22, 20, 0)  # 周日晚间
    valid, msg = checker.check_trading_time(non_trading_time)
    print(f"   检查{non_trading_time.strftime('%Y-%m-%d %H:%M')}: {msg}")
    
    print("\n5. 交易频率检查")
    # 模拟交易记录
    for i in range(5):
        checker.record_trade('600519', datetime.now() - timedelta(hours=i))
    
    valid, msg = checker.check_trade_frequency('600519')
    print(f"   检查 600519: {msg}")
    
    print("\n6. 资金充足性检查")
    valid, msg = checker.check_capital_adequacy(
        order_value=50000,
        available_cash=70000
    )
    print(f"   订单 5 万，可用 7 万：{msg}")
    
    valid, msg = checker.check_capital_adequacy(
        order_value=100000,
        available_cash=70000
    )
    print(f"   订单 10 万，可用 7 万：{msg}")
    
    print("\n7. 杠杆率检查")
    valid, msg = checker.check_leverage(
        total_assets=150000,
        equity=100000
    )
    print(f"   总资产 15 万，净资产 10 万：{msg}")
    
    valid, msg = checker.check_leverage(
        total_assets=250000,
        equity=100000
    )
    print(f"   总资产 25 万，净资产 10 万：{msg}")
    
    print("\n8. 完整合规检查")
    result = checker.full_compliance_check(
        stock_code='600519',
        order_value=50000,
        available_cash=70000,
        total_assets=150000,
        equity=100000,
        check_time=datetime(2026, 3, 24, 10, 30)
    )
    
    print(f"   检查结果：{'✅ 合规' if result['is_compliant'] else '❌ 不合规'}")
    print(f"   警告数量：{len(result['warnings'])}")
    for check_name, check_result in result['checks'].items():
        status = '✅' if check_result['valid'] else '❌'
        print(f"   {status} {check_name}: {check_result['message'][:50]}")
    
    print("\n✅ 合规检查模块测试完成")
