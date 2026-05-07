# 当前任务 (Current Task)

> Cowork 起草 → 用户审核 → CC 执行

---

## 任务状态：pending

`pending` → `in_progress` (CC 开始) → `done` (CC 完成) | `blocked`

---

## 任务标题

修复 notebook 编码问题和绘图色彩规范

---

## 背景

审查发现两个问题：

1. **`.ipynb` 文件中有字面量 `\n`**：cell 内容被写成 `"import sys\\nfrom pathlib..."` 而非真正的换行符。原因是 JSON 序列化时对 source 字段做了字符串逃逸，而没有写成 `["line1", "line2"]` 的数组格式。这导致 notebook 在 VS Code 中显示为一行长字符串而非多行代码。

2. **绘图色彩对比度不足**：多处使用 `#fdae61`（橙）和 `#d7191c`（红）做对比曲线，在色弱视角下几乎不可区分。

---

## 具体要求

### 修复 A：notebook 换行问题

- [ ] 检查所有 5 个 `.ipynb` 文件（`01_data_overview` 到 `05_value_factor`）
- [ ] 将 cell source 从逃逸字符串格式修复为正确格式
- [ ] 修复方式：用 Python 脚本读入 → 解析 → 将 `\n` 替换为真实换行 → 写回
- [ ] 或者：用 `nbformat` 库重新生成（`pip install nbformat`，读取→规范化→写回）
- [ ] 修复后验证：在终端用 `python -c "import json; d=json.load(open('xxx.ipynb')); print(repr(d['cells'][1]['source'][:80]))"` 确认内容含真实换行而非 `\n`

### 修复 B：色彩规范

- [ ] 在所有 `.py` 脚本和 `.ipynb` 的绘图中，统一替换为色弱友好配色
- [ ] **双线对比图**（如 IC 对比）：用 `#0072B2`（蓝） + `#D55E00`（橙红），两者在色弱视角下对比度最大
- [ ] **多组对比图**（如分层回测 5 组）：用 Wong 调色板
  ```
  #0072B2 (蓝)  #E69F00 (橙)  #009E73 (绿)  #CC79A7 (紫红)  #56B4E9 (天蓝)
  ```
- [ ] **正负值**：正用 `#009E73`（绿），负用 `#D55E00`（橙红），零线用 `#999999`（灰）
- [ ] 修改的文件包括：
  - `src/evaluation/ic_analysis.py`（IC 图、IC 对比）
  - `src/evaluation/regime_analysis.py`（市场状态图）
  - `src/factors/param_sweep.py`（参数扫描图）
  - `src/evaluation/factor_comparison.py`（因子对比图）
  - 5 个 `.ipynb` 文件

### 修复 C：记录规范

- [ ] 将配色规范写入 `ai/_common/STYLE.md`（新增「可视化配色」章节），后续所有 AI 遵守
- [ ] Commit 时说明修复了哪些文件

---

## 约束条件

1. 修复 A 用 `nbformat` 库是最干净的方式，避免手写 JSON 操作
2. 修复 B 中如果某个图只有一条曲线，可以保留现有配色，只修改多曲线对比图
3. CC 完全自主，无需逐项批准
4. 一个 commit 包含修复 A，另一个包含修复 B+C

---

*Cowork 起草于 2026-05-07 | 状态: 待用户审核*
