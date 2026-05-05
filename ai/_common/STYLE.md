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
├── notebooks/         # Jupyter notebooks（探索性分析）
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

## Git 规范（未来启用时）

- Commit message: 英文，动词开头，现在时（如 "Add momentum factor"）
- 每个 commit 做一件事
- data/ 和 outputs/ 加入 .gitignore
- 大文件使用 Git LFS
