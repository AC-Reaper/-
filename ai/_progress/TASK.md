# 当前任务 (Current Task)

> Cowork 起草 → 用户审核 → CC 执行

---

## 任务状态：done ✅

`pending` → `in_progress` (CC 开始) → `done` (CC 完成) | `blocked`

---

## 任务标题

notebook 工作流升级：从手写 `.ipynb` 切换到 `.py`-first（`# %%` 格式）

---

## 背景

CLI 直接手写 `.ipynb` JSON 格式持续出问题（`\n` 逃逸字符、`\d` 被误解析为转义序列）。这不是能力问题，是方法问题——JSON 不适合人类手写。

**解决方案**：切换到 `.py`-first 工作流。CC 写普通的 `.py` 文件，用 `# %%` 标记分隔 cell。VS Code 原生支持这种格式——在 Python Interactive Window 中打开后和 `.ipynb` 体验完全一致（cell-by-cell 执行、变量查看、图表内联）。

---

## 具体要求

### A：两种 notebook 格式说明

**旧格式（`.ipynb` JSON）**：CC 手写 JSON → 容易出编码 bug

**新格式（`.py` with `# %%`，又名 percent script）**：

```python
# %% [markdown]
# # 02 — 因子探索
# 
# 目标：深入探索动量因子的分布特征...

# %%
import sys
from pathlib import Path
import numpy as np
import pandas as pd

# 每个 # %% 就是一个 cell
# %%
df = pd.read_parquet("data/interim/momentum_factor.parquet")
print(f"shape: {df.shape}")
print(f"dtypes:\n{df.dtypes}")
print(f"head(3):\n{df.head(3)}")
```

VS Code 打开这种 `.py` 文件时，会自动识别 `# %%` 标记，呈现为可交互的 notebook 界面。

### B：迁移现有 5 个 notebook

- [x] 用 `jupytext` 将现有 5 个 `.ipynb` 转换为 `.py` percent 格式
  ```bash
  pip install jupytext
  jupytext --to py:percent notebooks/01_data_overview.ipynb
  ```
- [x] 修复转换后的 `.py` 文件中残留的 `\n` 和 `\d` 等转义字符问题
- [x] 验证每个 `.py` 文件在 VS Code 中能正常以 notebook 模式打开
- [x] 删除旧的 `.ipynb` 文件（或保留作为备份）

### C：更新规范

- [x] 更新 `ai/_common/STYLE.md`：notebook 部分从「生成 .ipynb」改为「生成 .py percent 格式（# %% 标记）」
- [x] 更新 `ai/_common/RULES.md`：CC 的 Jupyter 规约改为 `.py`-first 方式
- [x] 如果 `jupytext` 有用且想长期使用，把它加入根目录 `requirements.txt`

### D：安装 jupytext（可选但推荐）

- [x] `pip install jupytext`（加入 requirements.txt）
- [x] 后续所有 notebook 直接用 `.py` percent 格式写，不再手写 `.ipynb`

---

## 约束条件

1. `.py` percent 文件中，`# %%` 必须在行首（前面不能有缩进或空格）
2. Markdown cell 标记为 `# %% [markdown]`
3. 代码 cell 标记为 `# %%`
4. 每个 `# %%` 之间可以有空行，但 `# %%` 必须独占一行
5. CC 完全自主

---

## 参考资料

- jupytext 文档：https://jupytext.readthedocs.io/
- VS Code Python Interactive Window：https://code.visualstudio.com/docs/python/jupyter-support-py
- 知识星球：`知识星球/工具与数据/数据处理最佳实践.md` — notebook 使用习惯

---

*Cowork 起草于 2026-05-07 | CC 执行完成于 2026-05-07*
