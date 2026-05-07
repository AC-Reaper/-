# 风格指南 (Style Guide)

> 本项目代码与文档的统一风格规范。

---

## Python 代码风格

### 基本规范
- 遵循 [PEP 8](https://peps.python.org/pep-0008/)
- 使用 4 空格缩进（不用 tab）
- 行宽上限 100 字符
- 使用 `black` 或 `ruff` 作为格式化工具（可选，非强制）

### 类型标注
```python
# ✅ 推荐：所有公开函数使用 type hints
def calculate_sharpe(returns: pd.Series, risk_free_rate: float = 0.02) -> float:
    """Calculate annualized Sharpe ratio.

    Args:
        returns: Daily return series.
        risk_free_rate: Annual risk-free rate, default 2%.

    Returns:
        Annualized Sharpe ratio.
    """
    excess = returns - risk_free_rate / 252
    return (excess.mean() / excess.std()) * np.sqrt(252)
```

### 常量定义
```python
# ✅ 推荐：模块级常量，全大写，带注释
TRADING_DAYS_PER_YEAR = 252  # A-share market
RISK_FREE_RATE = 0.02        # 2% annual risk-free rate
```

### 文件头注释
```python
"""
Module: factor_builder.py
Description: 构建基础量化因子（动量、反转、波动率等）
Created: 2026-05-06
"""
```

---

## 项目结构规范

```
project-name/
├── README.md          # 项目概述、使用方法、关键概念
├── data/              # 原始数据 & 中间数据（git ignore）
├── notebooks/         # Jupyter notebooks — .py percent 格式（# %% 标记）
├── src/               # 核心代码
│   ├── __init__.py
│   ├── data/          # 数据获取 & 清洗
│   ├── factors/       # 因子计算
│   ├── backtest/      # 回测引擎
│   └── utils/         # 工具函数
├── tests/             # 单元测试
├── config/            # 配置文件
└── outputs/           # 回测结果、图表
```

---

## Notebook 规范

### 格式：`.py` percent script（非 `.ipynb` JSON）

CLI 直接手写 `.ipynb` JSON 容易产生编码问题（转义字符、换行逃逸等）。本项目统一使用 `.py` percent 格式：

- 文件扩展名：`.py`（在 notebooks/ 目录下）
- 代码 cell：以 `# %%` 标记（独占一行）
- Markdown cell：以 `# %% [markdown]` 标记，内容用 `# ` 前缀
- VS Code 原生支持：打开后自动识别为 notebook 界面

示例：

```python
# %% [markdown]
# # 标题
# 
# 这是 markdown 内容。

# %%
import pandas as pd

df = pd.read_parquet("data/interim/factor.parquet")
print(f"shape: {df.shape}")
print(f"head(3):\n{df.head(3)}")
```

### 约束

- `# %%` 必须在行首（不能有缩进）
- 每个 cell 输出 shape/dtypes/head 信息
- 用 jupytext 在两种格式间转换：`jupytext --to ipynb notebook.py`

---

## 文档风格

### Markdown 文档
- 使用层级标题（# ## ###）
- 代码块标注语言：```python
- 重要概念使用 **加粗**
- 技术术语首次出现标注英文
- 表格用于对比性内容

### README 模板
```markdown
# 项目名称

## 目标
简要说明项目要解决什么问题

## 核心概念
列出需要理解的关键量化概念（附学习资源链接）

## 运行方法
1. 环境配置
2. 数据获取
3. 运行步骤

## 结果解读
如何理解和评估回测结果

## 参考资料
相关论文、文章、书籍
```

---

## 数据处理风格

遵循「三步验证法」：样本探查 → 一致性检查 → 小样本测试 → 全量处理。
详见 `知识星球/工具与数据/数据处理最佳实践.md`

---

## 可视化配色 (Color Palette)

> 所有绘图必须使用色弱友好 (colorblind-friendly) 配色，确保红绿色盲用户也能区分。

### Wong 调色板（Nature 2011, Wong B. *Points of view: Color blindness*）

| 色值 | 名称 | 用途 |
|------|------|------|
| `#0072B2` | Blue（蓝） | 双线对比的主线、单系列图 |
| `#D55E00` | Vermillion（橙红）| 双线对比的副线 |
| `#E69F00` | Orange（橙） | 多组对比第三色 |
| `#009E73` | Bluish Green（绿）| 正值、上涨 |
| `#CC79A7` | Reddish Purple（紫红）| 多组对比第四色 |
| `#56B4E9` | Sky Blue（天蓝）| 多组对比第五色 |
| `#999999` | Gray（灰） | 零线、参考线 |

### 使用规则

1. **双线对比图**（如 IC 对比、因子对比）：`#0072B2` + `#D55E00`
2. **多组对比图**（如分层回测 5 组）：按上表顺序，蓝→橙→绿→紫红→天蓝
3. **正负值**：正用 `#009E73`（绿），负用 `#D55E00`（橙红）
4. **零线/参考线**：`#999999`（灰），`linestyle='--'`
5. **单系列图**：`#0072B2`（蓝）

### 已废弃的旧配色

以下配色在色弱视角下对比度不足，**不再使用**：

- `#d7191c`（红）→ 用 `#D55E00`
- `#1a9641`（绿）→ 用 `#009E73`
- `#2c7bb6`（蓝）→ 用 `#0072B2`
- `#fdae61`（橙）→ 用 `#E69F00`

---

## Git 规范

详见 `ai/_common/RULES.md` 中的 Git 规范章节。
