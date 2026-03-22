# 量化交易系统 - 项目启动文档

**项目名称**: QuantPro 量化交易系统  
**启动时间**: 2026-03-21  
**产品负责人**: AI 商业分析师

---

## 一、团队组建

### 1.1 虚拟开发团队

基于 Claude Code 的 Agent 系统，组建以下虚拟开发团队：

| 角色 | Agent | 职责 |
|------|-------|------|
| **产品负责人 (PM)** | Claude Code (主) | 需求管理、进度跟踪、决策 |
| **系统架构师** | Claude Code + wshobson/backend-development | 系统设计、技术选型 |
| **后端开发 A** | Claude Code + python-development | 核心框架、数据模块 |
| **后端开发 B** | Claude Code + python-development | 交易引擎、风控模块 |
| **前端开发** | Claude Code + javascript-typescript | Web 界面、可视化 |
| **量化研究员** | Claude Code + 金融分析技能 | 策略开发、回测验证 |
| **测试工程师** | Claude Code + 测试自动化 | 单元测试、集成测试 |

### 1.2 协作流程

```
需求分析 → 系统设计 → 任务分解 → 并行开发 → 代码审查 → 集成测试 → 发布
    │          │          │          │          │          │          │
    PM       架构师      PM        开发       架构师      测试       PM
```

---

## 二、技术选型决策

### 2.1 核心框架选择

基于 GitHub 调研结果（2026-03-21）：

| 框架 | Stars | 决策 | 理由 |
|------|-------|------|------|
| **Vn.py** | 38,110 | ✅ 参考集成 | 国内最成熟，支持券商多 |
| **Backtrader** | 20,862 | ✅ 回测引擎 | 回测功能强大，兼容性好 |
| **Zipline** | 19,533 | ⚠️ 参考 | Quantopian 已关闭，维护状态不明 |
| **je-suis-tm/quant-trading** | 9,490 | ✅ 策略参考 | 策略实现丰富 |

### 2.2 最终技术栈

| 层级 | 技术 | 版本 | 说明 |
|------|------|------|------|
| **语言** | Python | 3.11+ | 主开发语言 |
| **量化框架** | 自研 + Vn.py | 最新 | 核心自研，接口兼容 Vn.py |
| **回测引擎** | Backtrader | 最新 | 专业回测支持 |
| **数据源** | AkShare | 最新 | 免费、全面的金融数据 |
| **数据库** | SQLite → PostgreSQL | 3.x → 15+ | MVP 用 SQLite，生产用 PG |
| **API 框架** | FastAPI | 0.100+ | 高性能异步 API |
| **前端** | Vue3 + ECharts | 3.x | 管理后台 + 可视化 |
| **部署** | Docker | latest | 容器化部署 |

---

## 三、开发计划

### 3.1 12 周开发里程碑

```
Week 1-2:  ████████░░░░░░░░░░░░░░░░░░░░░░  Phase 1 - 基础框架
Week 3-4:  ░░░░░░░░████████░░░░░░░░░░░░░░  Phase 2 - 策略引擎
Week 5-6:  ░░░░░░░░░░░░░░░░████████░░░░░░  Phase 3 - 交易系统
Week 7-8:  ░░░░░░░░░░░░░░░░░░░░░░░░████████  Phase 4 - 风控系统
Week 9-10: ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  Phase 5 - 前端界面
Week 11-12:░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  Phase 6 - 集成测试
```

### 3.2 Phase 1 详细计划（周 1-2）

| 任务 | 负责人 | 工期 | 交付物 |
|------|--------|------|--------|
| 项目骨架搭建 | 架构师 | 1 天 | 目录结构、配置文件 |
| 数据接入模块 | 后端 A | 3 天 | AkShare 集成、数据下载 |
| 数据存储模块 | 后端 A | 2 天 | SQLite 存储、查询接口 |
| 基础策略框架 | 后端 B | 3 天 | 策略基类、信号生成 |
| 简单回测引擎 | 后端 B | 3 天 | 日线回测、绩效计算 |
| 单元测试 | 测试 | 2 天 | 测试用例、CI 配置 |

### 3.3 MVP 功能范围

**Phase 1-2 完成后交付 MVP**：

- ✅ A 股日线数据接入
- ✅ SQLite 数据存储
- ✅ 简单策略框架（双均线示例）
- ✅ 基础回测功能
- ✅ 绩效报告生成

---

## 四、项目结构

```
quant_system/
├── README.md                 # 项目说明
├── PRD.md                    # 产品需求文档
├── ARCHITECTURE.md           # 架构设计文档
├── pyproject.toml            # 项目配置
├── requirements.txt          # 依赖列表
├── docker-compose.yml        # Docker 配置
│
├── src/
│   ├── __init__.py
│   ├── core/                 # 核心模块
│   │   ├── engine.py         # 交易引擎
│   │   ├── event.py          # 事件系统
│   │   └── clock.py          # 时钟系统
│   │
│   ├── data/                 # 数据模块
│   │   ├── __init__.py
│   │   ├── akshare_data.py   # AkShare 数据源
│   │   ├── database.py       # 数据库操作
│   │   └── downloader.py     # 数据下载器
│   │
│   ├── strategy/             # 策略模块
│   │   ├── __init__.py
│   │   ├── base.py           # 策略基类
│   │   ├── signal.py         # 信号生成
│   │   └── examples/         # 示例策略
│   │       ├── dual_ma.py    # 双均线策略
│   │       └── momentum.py   # 动量策略
│   │
│   ├── backtest/             # 回测模块
│   │   ├── __init__.py
│   │   ├── engine.py         # 回测引擎
│   │   ├── portfolio.py      # 组合管理
│   │   └── performance.py    # 绩效分析
│   │
│   ├── trading/              # 交易模块
│   │   ├── __init__.py
│   │   ├── order.py          # 订单管理
│   │   ├── position.py       # 持仓管理
│   │   └── execution.py      # 执行管理
│   │
│   ├── risk/                 # 风控模块
│   │   ├── __init__.py
│   │   ├── rules.py          # 风控规则
│   │   └── monitor.py        # 风险监控
│   │
│   └── api/                  # API 模块
│       ├── __init__.py
│       ├── app.py            # FastAPI 应用
│       └── routes/           # API 路由
│
├── tests/                    # 测试目录
│   ├── unit/                 # 单元测试
│   ├── integration/          # 集成测试
│   └── fixtures/             # 测试数据
│
├── scripts/                  # 脚本工具
│   ├── download_data.py      # 数据下载
│   └── run_backtest.py       # 运行回测
│
└── docs/                     # 文档目录
    ├── user_guide/           # 用户指南
    ├── api_reference/        # API 参考
    └── tutorials/            # 教程
```

---

## 五、立即执行任务

### Task 1: 创建项目骨架

```bash
# 由架构师执行
mkdir -p src/{core,data,strategy,backtest,trading,risk,api}
mkdir -p tests/{unit,integration,fixtures}
mkdir -p scripts
mkdir -p docs/{user_guide,api_reference,tutorials}
```

### Task 2: 初始化 Python 项目

```bash
# 创建 pyproject.toml
# 创建 requirements.txt
# 创建虚拟环境
```

### Task 3: 实现数据接入模块

```python
# 由后端开发 A 执行
# 集成 AkShare
# 实现数据下载和存储
```

---

## 六、沟通机制

### 6.1 每日站会

- 时间：每天 9:00
- 形式：Claude Code 会话
- 内容：昨日进展、今日计划、阻塞问题

### 6.2 代码审查

- 所有代码需经过架构师审查
- 使用 Claude Code 进行自动化审查
- 重点检查：安全性、性能、可维护性

### 6.3 进度报告

- 频率：每周五
- 形式：Markdown 报告
- 接收：项目干系人

---

## 七、风险管理

| 风险 | 应对措施 | 负责人 |
|------|---------|--------|
| AkShare 数据不稳定 | 多数据源冗余（Tushare 备选） | 后端 A |
| 回测性能不达标 | 优化算法、使用 numpy 向量化 | 后端 B |
| 实盘接口延迟 | 充分模拟测试、异步处理 | 后端 B |
| 策略过拟合 | 严格验证流程、样本外测试 | 量化研究员 |

---

## 八、成功标准

### Phase 1 完成标准（周 2 结束）

- [x] 项目骨架完成
- [ ] 数据接入模块测试通过
- [ ] 数据存储模块测试通过
- [ ] 策略框架可运行示例策略
- [ ] 回测引擎输出绩效报告
- [ ] 单元测试覆盖率 > 60%

---

**项目状态**: 🟢 已启动  
**当前阶段**: Phase 1 - 基础框架  
**下次更新**: 每日站会
