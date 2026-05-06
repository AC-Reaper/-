# 当前任务 (Current Task)

> Cowork 起草 → 用户审核 → CC 执行

---

## 任务状态：done ✅

`pending` → `in_progress` (CC 开始) → `done` (CC 完成) | `blocked`

---

## 任务标题

复刻经典动量因子回测（A股市场）—— 跑通协作流程的第一个项目

---

## 背景

这是量化项目的第一个实战演练。目标不是追求策略收益，而是：
1. 验证用户 + Cowork + CC 三角色协作流程是否顺畅
2. 跑通量化研究的完整链路：数据获取 → 因子计算 → 回测 → 评估
3. 产出可复用的代码模板，后续项目可在此基础上扩展

动量因子是量化领域最经典的因子之一：过去表现好的股票在未来一段时间倾向于继续表现好（Jegadeesh & Titman, 1993）。在中国A股市场，动量效应是否存在一直有争议，这本身就是一个有趣的研究起点。

---

## 具体要求

### 项目设置
- [x] 在 `量化/` 下创建项目文件夹 `momentum-backtest/`
- [x] 按项目结构规范创建子目录：`data/`, `notebooks/`, `src/`, `outputs/`
- [x] 在项目根目录创建 `README.md`（包含项目目标、核心概念解释、运行方法）

### 环境准备
- [x] 确保 `.venv` 中安装了必要依赖：`pandas`, `numpy`, `matplotlib`, `akshare`, `scipy`
- [x] 如果 akShare 安装有问题，用 `pip install akshare --break-system-packages` 或直接用宿主机的 pip

### 数据获取（`src/data/fetch_data.py`）
- [x] 用 akShare 获取沪深300成分股列表
- [x] 获取这些股票过去3年的日线数据（复权收盘价）
- [x] 保存原始数据到 `data/raw/`
- [x] 做基础数据清洗：处理停牌缺失值、剔除上市不足1年的股票

### 因子计算（`src/factors/momentum.py`）
- [x] 计算动量因子：过去6个月（跳过最近1个月）的累计收益
- [x] 每月月末计算一次（月度调仓）
- [x] 因子值做去极值（winsorize 1%/99%）和标准化处理

### 回测（`src/backtest/backtest_engine.py`）
- [x] **分层回测**：每月按动量因子值将股票分为5组
- [x] 计算每组的等权月度收益
- [x] **多空组合**：做多第5组（高动量），做空第1组（低动量）
- [x] 不考虑交易成本（简化处理，后续项目再考虑）

### 绩效评估（`src/evaluation/metrics.py`）
- [x] 年化收益率
- [x] 年化波动率
- [x] Sharpe Ratio
- [x] 最大回撤 (Max Drawdown)
- [x] 多空组合的累计收益曲线
- [x] 分层回测的各组收益柱状图

### 输出
- [x] 一张多空组合累计收益曲线图 → `outputs/long_short_curve.png`
- [x] 一张分层回测收益对比图 → `outputs/stratified_returns.png`
- [x] 一份简洁的结果总结写入 `outputs/summary.md`（包含各项指标数值和一句话结论）

---

## 约束条件

1. **代码风格**：遵循 `ai/_common/STYLE.md`（type hints、docstring、关键逻辑中文注释）
2. **可复现**：使用固定随机种子（如果有随机性）
3. **简洁优先**：每个文件尽量控制在 200 行以内，一个文件做一件事
4. **不要过度设计**：这是第一个项目，目的是跑通流程。不要引入数据库、配置文件、复杂的类继承等
5. **commit 规范**：遵循 `ai/_common/RULES.md` 中的 Git 规范，项目每完成一个模块就提交一次
6. **不要提交 data/ 和 outputs/ 中的大文件**（.gitignore 已配置）

---

## 参考资料

- 知识星球：`知识星球/因子研究/因子投资基础概念.md` — 因子检验方法
- 知识星球：`知识星球/工具与数据/Python量化工具链.md` — akShare 使用
- Jegadeesh & Titman (1993), "Returns to Buying Winners and Selling Losers"

---

## 执行结果 (CC, 2026-05-07)

### 数据
- HS300 成分股: 280 只（去重后）
- 日线数据: 201,731 行, 2023-05-08 ~ 2026-05-06
- 数据源: Sina API (stock_zh_a_daily)，East Money API 在 VM 环境受限

### 回测结果
- 调仓次数: 18 个月
- 多空组合年化收益: -3.98%
- Sharpe Ratio: -0.37
- 最大回撤: 13.21%

### 关键发现
A股在回测期内呈现**反转效应**而非动量效应：低动量组(Q1)年化 22.31% > 高动量组(Q5)年化 19.00%。
这是 A 股市场的已知特征，与 Jegadeesh & Titman (1993) 在美国市场发现的动量效应形成对比。

### 遇到的问题
1. `.gitignore` 中 `data/` 模式误拦了 `src/data/`，通过项目级 .gitignore negate 解决
2. `pandas groupby().apply()` 会消费分组键列，需用 `group.name` 手动恢复
3. `pyarrow` 未预装，已补充安装用于 parquet 格式存储

### Git 提交记录
1. `6180488` — feat: Add momentum-backtest project scaffold
2. `88045a8` — feat: Add data fetching module
3. `16b381c` — feat: Add momentum factor calculation module
4. `ed74269` — feat: Add stratified backtest engine
5. `ad55478` — feat: Add performance evaluation and visualization module
6. `a9774e2` — fix: Fix pandas groupby().apply() column loss and parquet dependency

---
*Cowork 起草于 2026-05-06 | CC 执行完成于 2026-05-07*
