"""
QuantPro 量化交易系统 - Phase 4: 风控系统
风控引擎主模块

功能：
- 整合所有风控模块
- 实时风险监控
- 风险预警推送
- 自动风控执行
- 风控日志记录
"""

import pandas as pd
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime, timedelta
from enum import Enum
import logging
import json
import os

from .risk_metrics import RiskMonitor, RiskMetrics, RiskExposure
from .stop_loss import StopLossManager, StopType, StopOrder
from .position_control import PositionSizer, PositionLimits, DynamicPositionAdjuster
from .compliance import ComplianceChecker

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    """风险等级"""
    LOW = "LOW"           # 低风险
    MEDIUM = "MEDIUM"     # 中风险
    HIGH = "HIGH"         # 高风险
    CRITICAL = "CRITICAL" # 严重风险


class RiskAction(Enum):
    """风控动作"""
    NONE = "none"                 # 无动作
    WARNING = "warning"           # 警告
    REDUCE_POSITION = "reduce"    # 减仓
    CLOSE_POSITION = "close"      # 平仓
    STOP_TRADING = "stop"         # 停止交易


class RiskEvent:
    """风险事件"""
    
    def __init__(self,
                 event_type: str,
                 risk_level: RiskLevel,
                 message: str,
                 stock_code: Optional[str] = None,
                 suggested_action: Optional[RiskAction] = None):
        self.timestamp = datetime.now()
        self.event_type = event_type
        self.risk_level = risk_level
        self.message = message
        self.stock_code = stock_code
        self.suggested_action = suggested_action
        self.is_handled = False
        self.handled_at: Optional[datetime] = None
        self.handled_by: Optional[str] = None
    
    def handle(self, handler: str = "system"):
        """标记事件已处理"""
        self.is_handled = True
        self.handled_at = datetime.now()
        self.handled_by = handler
    
    def to_dict(self) -> Dict:
        return {
            'timestamp': self.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'event_type': self.event_type,
            'risk_level': self.risk_level.value,
            'message': self.message,
            'stock_code': self.stock_code,
            'suggested_action': self.suggested_action.value if self.suggested_action else None,
            'is_handled': self.is_handled,
            'handled_at': self.handled_at.strftime('%Y-%m-%d %H:%M:%S') if self.handled_at else None,
            'handled_by': self.handled_by
        }


class RiskControlEngine:
    """风控引擎"""
    
    def __init__(self,
                 initial_capital: float,
                 risk_config: Optional[Dict] = None):
        """
        初始化风控引擎
        
        Args:
            initial_capital: 初始资金
            risk_config: 风控配置字典
        """
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        
        # 风控配置
        self.config = risk_config or self._default_config()
        
        # 初始化各风控模块
        self.risk_monitor = RiskMonitor(initial_capital)
        self.stop_loss_manager = StopLossManager()
        self.position_limits = PositionLimits(
            single_stock_limit=self.config['single_stock_limit'],
            single_industry_limit=self.config['industry_limit'],
            total_position_limit=self.config['total_position_limit'],
            min_cash_ratio=self.config['min_cash_ratio'],
            max_positions=self.config['max_positions']
        )
        self.position_sizer = PositionSizer(initial_capital, self.position_limits)
        self.compliance_checker = ComplianceChecker()
        self.position_adjuster = DynamicPositionAdjuster()
        
        # 风险事件队列
        self.risk_events: List[RiskEvent] = []
        
        # 回调函数
        self.on_risk_alert: Optional[Callable[[RiskEvent], None]] = None
        self.on_auto_action: Optional[Callable[[RiskEvent, RiskAction], None]] = None
        
        # 风控日志
        self.log_file = self.config.get('log_file', 'risk_control.log')
        
        logger.info(f"风控引擎初始化完成 - 初始资金：¥{initial_capital:,.0f}")
    
    def _default_config(self) -> Dict:
        """默认风控配置"""
        return {
            'single_stock_limit': 0.2,       # 单只股票上限 20%
            'industry_limit': 0.4,           # 单一行业上限 40%
            'total_position_limit': 0.95,    # 总仓位上限 95%
            'min_cash_ratio': 0.05,          # 最低现金比例 5%
            'max_positions': 20,             # 最大持仓数量
            'max_daily_loss': 0.05,          # 单日最大亏损 5%
            'max_drawdown': 0.20,            # 最大回撤 20%
            'var_limit': 0.05,               # VaR 上限 5%
            'auto_stop_loss': True,          # 自动止损
            'auto_reduce_position': True,    # 自动减仓
            'log_file': 'risk_control.log'
        }
    
    def update_portfolio(self,
                        positions: Dict[str, Dict],
                        cash: float,
                        prices: pd.DataFrame):
        """
        更新组合数据
        
        Args:
            positions: 持仓字典
            cash: 现金
            prices: 价格 DataFrame
        """
        self.current_capital = cash + sum(
            pos['quantity'] * pos['price'] for pos in positions.values()
        )
        
        # 更新各模块
        self.position_sizer.update_portfolio(positions, cash)
        self.risk_monitor.portfolio_value = self.current_capital
    
    def pre_trade_check(self,
                       stock_code: str,
                       action: str,
                       quantity: int,
                       price: float,
                       industry: Optional[str] = None) -> Dict:
        """
        交易前合规检查
        
        Args:
            stock_code: 股票代码
            action: 动作 (buy/sell)
            quantity: 数量
            price: 价格
            industry: 行业
        
        Returns:
            检查结果
        """
        order_value = quantity * price
        
        # 合规检查
        compliance_result = self.compliance_checker.full_compliance_check(
            stock_code=stock_code,
            order_value=order_value,
            available_cash=self.position_sizer.get_available_cash(),
            total_assets=self.current_capital,
            equity=self.current_capital
        )
        
        # 仓位检查（仅买入）
        position_result = {'valid': True, 'message': 'N/A'}
        if action == 'buy':
            valid, messages = self.position_sizer.check_buy_order(
                stock_code=stock_code,
                quantity=quantity,
                price=price,
                industry=industry
            )
            position_result = {
                'valid': valid,
                'message': '; '.join(messages)
            }
        
        is_allowed = compliance_result['is_compliant'] and position_result['valid']
        
        result = {
            'is_allowed': is_allowed,
            'compliance': compliance_result,
            'position_check': position_result,
            'timestamp': datetime.now()
        }
        
        if not is_allowed:
            self._log_risk_event(
                event_type='pre_trade_reject',
                risk_level=RiskLevel.MEDIUM,
                message=f"交易前检查未通过：{stock_code} {action} {quantity}@{price}",
                stock_code=stock_code,
                suggested_action=RiskAction.NONE
            )
        
        return result
    
    def check_risk_metrics(self,
                          positions: Dict[str, Dict],
                          prices: pd.DataFrame) -> Dict:
        """
        检查风险指标
        
        Returns:
            风险指标报告
        """
        # 更新组合
        self.update_portfolio(positions, self.position_sizer.get_available_cash(), prices)
        
        # 获取风险报告
        returns = prices['return'] if 'return' in prices.columns else prices['close'].pct_change().dropna()
        
        # 简化：使用单只股票数据代表组合
        if len(prices['code'].unique()) > 0:
            first_code = prices['code'].unique()[0]
            stock_prices = prices[prices['code'] == first_code]['close']
            stock_returns = stock_prices.pct_change().dropna()
        else:
            stock_returns = returns
        
        risk_report = self.risk_monitor.update_portfolio(positions, prices)
        
        # 检查各项风险指标
        alerts = []
        
        # 1. VaR 检查
        if risk_report['var_95'] > self.config['var_limit']:
            alerts.append({
                'type': 'var_exceeded',
                'level': RiskLevel.HIGH,
                'message': f"VaR(95%) {risk_report['var_95']:.2%} > 上限 {self.config['var_limit']:.0%}"
            })
        
        # 2. 最大回撤检查
        if risk_report['max_drawdown'] > self.config['max_drawdown']:
            alerts.append({
                'type': 'drawdown_exceeded',
                'level': RiskLevel.CRITICAL,
                'message': f"最大回撤 {risk_report['max_drawdown']:.2%} > 上限 {self.config['max_drawdown']:.0%}"
            })
        
        # 3. 风险等级评估
        risk_level = self.risk_monitor.get_risk_level(risk_report)
        if risk_level in [RiskLevel.HIGH.value, RiskLevel.CRITICAL.value]:
            alerts.append({
                'type': 'high_risk_level',
                'level': RiskLevel(risk_level),
                'message': f"风险等级：{risk_level}"
            })
        
        # 生成风险事件
        for alert in alerts:
            self._log_risk_event(
                event_type=alert['type'],
                risk_level=alert['level'],
                message=alert['message'],
                suggested_action=self._get_suggested_action(alert['level'])
            )
        
        return {
            'risk_report': risk_report,
            'risk_level': risk_level,
            'alerts': alerts,
            'timestamp': datetime.now()
        }
    
    def check_stop_loss(self,
                       positions: Dict[str, Dict],
                       current_prices: Dict[str, float]) -> List[StopOrder]:
        """
        检查止损止盈
        
        Returns:
            触发的止损订单列表
        """
        triggered = self.stop_loss_manager.check_all_stops(current_prices)
        
        for order in triggered:
            self._log_risk_event(
                event_type='stop_loss_triggered',
                risk_level=RiskLevel.MEDIUM,
                message=f"止损/止盈触发：{order.stock_code} {order.stop_type.value} @ {order.triggered_price:.2f}",
                stock_code=order.stock_code,
                suggested_action=RiskAction.CLOSE_POSITION if order.stop_type == StopType.FIXED_STOP_LOSS else RiskAction.NONE
            )
        
        return triggered
    
    def set_stop_loss(self,
                     stock_code: str,
                     position_quantity: int,
                     entry_price: float,
                     stop_loss_type: str,
                     stop_loss_percent: float,
                     take_profit_percent: Optional[float] = None):
        """
        设置止损止盈
        
        Args:
            stock_code: 股票代码
            position_quantity: 持仓数量
            entry_price: 入场价格
            stop_loss_type: 止损类型 (fixed/trailing/time)
            stop_loss_percent: 止损百分比
            take_profit_percent: 止盈百分比（可选）
        """
        if stop_loss_type == 'fixed':
            self.stop_loss_manager.add_fixed_stop_loss(
                stock_code, position_quantity, entry_price, stop_loss_percent
            )
        elif stop_loss_type == 'trailing':
            self.stop_loss_manager.add_trailing_stop(
                stock_code, position_quantity, entry_price, stop_loss_percent
            )
        elif stop_loss_type == 'time':
            self.stop_loss_manager.add_time_stop(
                stock_code, position_quantity, entry_price, 
                target_days=30,
                stop_loss_percent=stop_loss_percent
            )
        
        if take_profit_percent:
            self.stop_loss_manager.add_fixed_take_profit(
                stock_code, position_quantity, entry_price, take_profit_percent
            )
        
        logger.info(f"设置止损：{stock_code} 类型{stop_loss_type} 止损{stop_loss_percent}%")
    
    def _get_suggested_action(self, risk_level: RiskLevel) -> RiskAction:
        """根据风险等级建议动作"""
        if risk_level == RiskLevel.CRITICAL:
            return RiskAction.CLOSE_POSITION
        elif risk_level == RiskLevel.HIGH:
            return RiskAction.REDUCE_POSITION
        elif risk_level == RiskLevel.MEDIUM:
            return RiskAction.WARNING
        else:
            return RiskAction.NONE
    
    def _log_risk_event(self,
                       event_type: str,
                       risk_level: RiskLevel,
                       message: str,
                       stock_code: Optional[str] = None,
                       suggested_action: Optional[RiskAction] = None):
        """记录风险事件"""
        event = RiskEvent(
            event_type=event_type,
            risk_level=risk_level,
            message=message,
            stock_code=stock_code,
            suggested_action=suggested_action
        )
        
        self.risk_events.append(event)
        
        # 触发回调
        if self.on_risk_alert:
            self.on_risk_alert(event)
        
        # 写入日志
        self._write_log(event)
        
        logger.warning(f"风险事件：{risk_level.value} - {message}")
    
    def _write_log(self, event: RiskEvent):
        """写入风控日志"""
        log_entry = event.to_dict()
        
        log_dir = os.path.dirname(self.log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
    
    def get_risk_summary(self) -> Dict:
        """获取风控汇总"""
        # 未处理事件
        pending_events = [e for e in self.risk_events if not e.is_handled]
        
        # 各等级事件统计
        event_stats = {
            level.value: len([e for e in self.risk_events if e.risk_level == level])
            for level in RiskLevel
        }
        
        # 止损止盈统计
        stop_summary = self.stop_loss_manager.get_summary()
        
        # 仓位汇总
        position_summary = self.position_sizer.get_summary()
        
        return {
            'timestamp': datetime.now(),
            'current_capital': self.current_capital,
            'total_return': (self.current_capital - self.initial_capital) / self.initial_capital,
            'pending_events': len(pending_events),
            'event_stats': event_stats,
            'stop_loss_summary': stop_summary,
            'position_summary': position_summary,
            'config': self.config
        }
    
    def handle_event(self, event_index: int, handler: str = "manual"):
        """处理风险事件"""
        if 0 <= event_index < len(self.risk_events):
            self.risk_events[event_index].handle(handler)
            logger.info(f"风险事件已处理：{self.risk_events[event_index].message}")
    
    def export_report(self, filepath: str):
        """导出风控报告"""
        summary = self.get_risk_summary()
        
        # 序列化汇总（处理 datetime 对象）
        summary_serializable = summary.copy()
        summary_serializable['timestamp'] = summary['timestamp'].strftime('%Y-%m-%d %H:%M:%S')
        
        report = {
            'report_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'summary': summary_serializable,
            'recent_events': [e.to_dict() for e in self.risk_events[-20:]]
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2, default=str)
        
        logger.info(f"风控报告已导出：{filepath}")


if __name__ == '__main__':
    # 测试
    print("=" * 60)
    print("风控引擎测试")
    print("=" * 60)
    
    # 初始化风控引擎
    engine = RiskControlEngine(initial_capital=100000)
    
    print("\n1. 风控配置")
    print(f"   单只股票上限：{engine.config['single_stock_limit']:.0%}")
    print(f"   最大回撤：{engine.config['max_drawdown']:.0%}")
    print(f"   VaR 上限：{engine.config['var_limit']:.0%}")
    
    print("\n2. 交易前检查")
    result = engine.pre_trade_check(
        stock_code='600519',
        action='buy',
        quantity=100,
        price=1800,
        industry='食品饮料'
    )
    print(f"   检查结果：{'✅ 允许' if result['is_allowed'] else '❌ 拒绝'}")
    print(f"   合规检查：{'✅' if result['compliance']['is_compliant'] else '❌'}")
    
    print("\n3. 设置止损止盈")
    engine.set_stop_loss(
        stock_code='600519',
        position_quantity=100,
        entry_price=1800.0,
        stop_loss_type='fixed',
        stop_loss_percent=5.0,
        take_profit_percent=10.0
    )
    
    print("\n4. 止损检查")
    current_prices = {'600519': 1700.0}  # 跌破止损价
    triggered = engine.check_stop_loss({}, current_prices)
    print(f"   触发止损订单：{len(triggered)}")
    for order in triggered:
        print(f"   - {order.stock_code} @ {order.triggered_price:.2f}")
    
    print("\n5. 风控汇总")
    summary = engine.get_risk_summary()
    print(f"   当前资金：¥{summary['current_capital']:,.0f}")
    print(f"   总收益：{summary['total_return']:.2%}")
    print(f"   未处理事件：{summary['pending_events']}")
    print(f"   事件统计：{summary['event_stats']}")
    
    print("\n6. 导出报告")
    engine.export_report('/Users/miao/.copaw/quant_system/reports/risk_report_test.json')
    print("   ✅ 报告已导出")
    
    print("\n✅ 风控引擎测试完成")
