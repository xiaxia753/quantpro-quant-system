"""
模拟交易引擎

提供模拟交易功能，验证策略实盘可行性
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from loguru import logger

from .order import Order, OrderType, OrderSide, OrderStatus, OrderManager
from .portfolio import TradingPortfolio


class ExecutionEngine:
    """
    执行引擎
    
    负责订单的执行和成交
    """
    
    def __init__(self, portfolio: TradingPortfolio,
                 commission_rate: float = 0.0003,
                 slippage: float = 0.001):
        """
        初始化执行引擎
        
        Args:
            portfolio: 交易组合
            commission_rate: 手续费率
            slippage: 滑点
        """
        self.portfolio = portfolio
        self.commission_rate = commission_rate
        self.slippage = slippage
        
        # 订单管理器
        self.order_manager = OrderManager()
        
        # 成交记录
        self.executions: List[Dict] = []
        
        logger.info("执行引擎初始化成功")
    
    def submit_order(self, order: Order) -> Dict[str, Any]:
        """
        提交订单
        
        Args:
            order: 订单对象
            
        Returns:
            提交结果
        """
        # 验证订单
        validation = self._validate_order(order)
        if not validation['valid']:
            order.reject(validation['reason'])
            return {'success': False, 'reason': validation['reason']}
        
        # 更新订单状态
        order.status = OrderStatus.SUBMITTED
        self.order_manager.update_order(order)
        
        # 执行订单
        result = self._execute_order(order)
        
        return result
    
    def _validate_order(self, order: Order) -> Dict[str, Any]:
        """
        验证订单
        
        Args:
            order: 订单对象
            
        Returns:
            验证结果
        """
        # 检查数量
        if order.quantity <= 0:
            return {'valid': False, 'reason': 'invalid_quantity'}
        
        # 检查价格
        if order.order_type in [OrderType.LIMIT, OrderType.STOP_LIMIT]:
            if order.price is None or order.price <= 0:
                return {'valid': False, 'reason': 'invalid_price'}
        
        # 检查资金/持仓
        if order.side == OrderSide.BUY:
            estimated_cost = order.quantity * (order.price or 0) * (1 + self.commission_rate + self.slippage)
            if estimated_cost > self.portfolio.cash:
                return {'valid': False, 'reason': 'insufficient_cash'}
        else:
            position = self.portfolio.get_position(order.symbol)
            if not position or position.quantity < order.quantity:
                return {'valid': False, 'reason': 'insufficient_position'}
        
        return {'valid': True}
    
    def _execute_order(self, order: Order) -> Dict[str, Any]:
        """
        执行订单
        
        Args:
            order: 订单对象
            
        Returns:
            执行结果
        """
        # 模拟成交价格（加入滑点）
        if order.side == OrderSide.BUY:
            exec_price = (order.price or 0) * (1 + self.slippage)
        else:
            exec_price = (order.price or 0) * (1 - self.slippage)
        
        # 执行交易
        if order.side == OrderSide.BUY:
            result = self.portfolio.buy(order.symbol, order.quantity, exec_price)
        else:
            result = self.portfolio.sell(order.symbol, order.quantity, exec_price)
        
        if result['success']:
            # 更新订单状态
            order.fill(
                price=exec_price,
                quantity=order.quantity,
                commission=order.quantity * exec_price * self.commission_rate
            )
            
            # 记录成交
            execution = {
                'time': datetime.now(),
                'order_id': order.order_id,
                'symbol': order.symbol,
                'side': order.side.value,
                'quantity': order.quantity,
                'price': exec_price,
                'commission': order.commission,
            }
            self.executions.append(execution)
            
            logger.debug(f"订单成交：{order}")
            
            return {
                'success': True,
                'order_id': order.order_id,
                'executed_price': exec_price,
                'executed_quantity': order.quantity,
            }
        else:
            order.reject(result.get('reason', 'unknown'))
            return result
    
    def create_market_order(self, symbol: str, side: OrderSide,
                           quantity: float, current_price: float,
                           strategy_name: Optional[str] = None) -> Order:
        """
        创建市价单
        
        Args:
            symbol: 股票代码
            side: 买卖方向
            quantity: 数量
            current_price: 当前价格
            strategy_name: 策略名称
            
        Returns:
            订单对象
        """
        order = Order(
            symbol=symbol,
            side=side,
            order_type=OrderType.MARKET,
            quantity=quantity,
            price=current_price,
            strategy_name=strategy_name
        )
        return order
    
    def create_limit_order(self, symbol: str, side: OrderSide,
                          quantity: float, limit_price: float,
                          strategy_name: Optional[str] = None) -> Order:
        """
        创建限价单
        
        Args:
            symbol: 股票代码
            side: 买卖方向
            quantity: 数量
            limit_price: 限价
            strategy_name: 策略名称
            
        Returns:
            订单对象
        """
        order = Order(
            symbol=symbol,
            side=side,
            order_type=OrderType.LIMIT,
            quantity=quantity,
            price=limit_price,
            strategy_name=strategy_name
        )
        return order
    
    def get_order(self, order_id: str) -> Optional[Order]:
        """获取订单"""
        return self.order_manager.get_order(order_id)
    
    def get_active_orders(self) -> List[Order]:
        """获取活跃订单"""
        return self.order_manager.get_active_orders()
    
    def cancel_order(self, order_id: str) -> bool:
        """取消订单"""
        return self.order_manager.cancel_order(order_id)
    
    def cancel_all_orders(self, symbol: Optional[str] = None) -> int:
        """
        取消所有订单
        
        Args:
            symbol: 股票代码（可选，None 表示取消所有）
            
        Returns:
            取消的订单数量
        """
        cancelled = 0
        for order in self.get_active_orders():
            if symbol is None or order.symbol == symbol:
                if self.cancel_order(order.order_id):
                    cancelled += 1
        return cancelled
    
    def get_execution_history(self) -> List[Dict]:
        """获取成交历史"""
        return self.executions
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取执行统计"""
        order_stats = self.order_manager.get_statistics()
        
        total_commission = sum(e.get('commission', 0) for e in self.executions)
        
        return {
            **order_stats,
            'total_executions': len(self.executions),
            'total_commission': total_commission,
        }


class SimulatedTradingEngine:
    """
    模拟交易引擎
    
    整合策略、订单和组合的完整模拟交易系统
    """
    
    def __init__(self, initial_cash: float = 100000.0,
                 commission_rate: float = 0.0003,
                 slippage: float = 0.001):
        """
        初始化模拟交易引擎
        
        Args:
            initial_cash: 初始资金
            commission_rate: 手续费率
            slippage: 滑点
        """
        # 创建交易组合
        self.portfolio = TradingPortfolio(
            initial_cash=initial_cash,
            commission_rate=commission_rate,
            slippage=slippage
        )
        
        # 创建执行引擎
        self.execution_engine = ExecutionEngine(
            portfolio=self.portfolio,
            commission_rate=commission_rate,
            slippage=slippage
        )
        
        # 市场数据
        self.current_prices: Dict[str, float] = {}
        
        logger.info(f"模拟交易引擎初始化 - 初始资金：¥{initial_cash:,.2f}")
    
    def update_price(self, symbol: str, price: float):
        """
        更新市场价格
        
        Args:
            symbol: 股票代码
            price: 最新价格
        """
        self.current_prices[symbol] = price
        self.portfolio.update_price(symbol, price)
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """获取当前价格"""
        return self.current_prices.get(symbol)
    
    def buy(self, symbol: str, quantity: float,
            order_type: OrderType = OrderType.MARKET,
            limit_price: Optional[float] = None,
            strategy_name: Optional[str] = None) -> Dict[str, Any]:
        """
        买入
        
        Args:
            symbol: 股票代码
            quantity: 数量
            order_type: 订单类型
            limit_price: 限价
            strategy_name: 策略名称
            
        Returns:
            执行结果
        """
        current_price = limit_price or self.get_current_price(symbol)
        if current_price is None:
            return {'success': False, 'reason': 'no_price_data'}
        
        # 创建订单
        if order_type == OrderType.MARKET:
            order = self.execution_engine.create_market_order(
                symbol, OrderSide.BUY, quantity, current_price, strategy_name
            )
        else:
            order = self.execution_engine.create_limit_order(
                symbol, OrderSide.BUY, quantity, limit_price, strategy_name
            )
        
        # 提交订单
        return self.execution_engine.submit_order(order)
    
    def sell(self, symbol: str, quantity: float,
             order_type: OrderType = OrderType.MARKET,
             limit_price: Optional[float] = None,
             strategy_name: Optional[str] = None) -> Dict[str, Any]:
        """
        卖出
        
        Args:
            symbol: 股票代码
            quantity: 数量
            order_type: 订单类型
            limit_price: 限价
            strategy_name: 策略名称
            
        Returns:
            执行结果
        """
        current_price = limit_price or self.get_current_price(symbol)
        if current_price is None:
            return {'success': False, 'reason': 'no_price_data'}
        
        # 创建订单
        if order_type == OrderType.MARKET:
            order = self.execution_engine.create_market_order(
                symbol, OrderSide.SELL, quantity, current_price, strategy_name
            )
        else:
            order = self.execution_engine.create_limit_order(
                symbol, OrderSide.SELL, quantity, limit_price, strategy_name
            )
        
        # 提交订单
        return self.execution_engine.submit_order(order)
    
    def get_portfolio_summary(self) -> Dict[str, Any]:
        """获取组合摘要"""
        return self.portfolio.get_summary()
    
    def get_positions(self) -> List:
        """获取持仓"""
        return self.portfolio.get_active_positions()
    
    def get_orders(self) -> List[Order]:
        """获取订单"""
        return self.execution_engine.get_active_orders()
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            'portfolio': self.portfolio.get_summary(),
            'executions': self.execution_engine.get_statistics(),
        }
    
    def record_equity(self):
        """记录权益曲线"""
        self.portfolio.record_equity()


if __name__ == "__main__":
    # 测试代码
    print("=== 模拟交易引擎测试 ===\n")
    
    # 创建引擎
    engine = SimulatedTradingEngine(initial_cash=100000)
    
    # 更新价格
    engine.update_price("600519", 1800.0)
    engine.update_price("000001", 12.5)
    
    # 买入测试
    print("买入测试:")
    result = engine.buy("600519", 100, strategy_name="test")
    print(f"  贵州茅台 100 股：{result}")
    
    result = engine.buy("000001", 200, strategy_name="test")
    print(f"  平安银行 200 股：{result}")
    
    # 更新价格
    engine.update_price("600519", 1850.0)
    engine.update_price("000001", 12.8)
    
    # 组合摘要
    print("\n组合摘要:")
    summary = engine.get_portfolio_summary()
    print(f"  现金：¥{summary['cash']:,.2f}")
    print(f"  市值：¥{summary['total_market_value']:,.2f}")
    print(f"  总值：¥{summary['total_value']:,.2f}")
    print(f"  收益：{summary['total_return']:.2%}")
    
    # 卖出测试
    print("\n卖出测试:")
    result = engine.sell("600519", 50, strategy_name="test")
    print(f"  贵州茅台 50 股：{result}")
    
    # 最终统计
    print("\n最终统计:")
    stats = engine.get_statistics()
    print(f"  交易次数：{stats['executions']['total_executions']}")
    print(f"  总手续费：¥{stats['executions']['total_commission']:.2f}")
