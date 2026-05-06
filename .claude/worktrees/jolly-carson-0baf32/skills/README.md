# Skills

> 本文件夹存储量化项目中使用的技能文件（Skills）。
> Skills 是 AI 执行特定任务的"操作手册"，可以被所有协作 AI 使用。

---

## 什么是 Skill？

Skill 是一个包含 `SKILL.md` 的文件夹（或 zip 包），其中定义了完成某类任务的详细步骤和最佳实践。例如：
- 创建专业 PowerPoint 演示文稿
- 生成特定格式的回测报告
- 数据清洗的标准流程
- 因子回测的标准化步骤

## 目录结构

```
skills/
├── README.md           # 本文件
├── backtest-report/    # 回测报告生成 skill（示例）
│   └── SKILL.md
├── factor-analysis/    # 因子分析 skill（示例）
│   └── SKILL.md
└── ...
```

## 如何添加 Skills

1. **官方 Skills**：Claude 官方提供的基础 skills（pptx, docx, xlsx, pdf 等）
2. **社区 Skills**：从社区收集的量化相关 skills
3. **自定义 Skills**：在项目过程中根据需求自行开发

## 当前状态 (2026-05-06)

- [ ] 确认 Cowork 模式下可用的官方 Skills
- [ ] 收集量化相关的社区/自定义 Skills
- [ ] 为第一个项目开发必要的 Skills

---

## 开发 Skill 的注意事项

- 每个 skill 必须是自包含的（不依赖当前会话上下文）
- 描述应该精确到另一个 AI 能直接理解并执行
- 包含常见边界情况的处理方式
