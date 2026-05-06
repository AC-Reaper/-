# Git 环境设置指南

> 收录日期：2026-05-06

---

## 当前状态

- ✅ 本地 Git 仓库已初始化（`/Users/vegtbk/Documents/量化/`）
- ✅ 分支：`main`
- ✅ 用户配置：`vegtbk` / `vegtbk@users.noreply.github.com`
- ✅ 首次提交已完成（2 commits）
- ❌ 远程仓库未配置（待用户决定托管平台）

---

## Cowork 模式下的 Git 限制

当前 Cowork VM 存在网络限制（仅允许 `api.deepseek.com`），因此：
- ✅ `git add / commit / status / log / diff` — 本地操作完全正常
- ❌ `git push / fetch / pull` — 无法在 VM 内推送到 GitHub/Gitee/GitLab
- ❌ GitHub 域名被网络策略阻止

**解决方案**：AI 在 VM 内完成 commit，用户从宿主机终端执行 push。

---

## 推荐工作流

### 每次协作的标准流程

```
1. AI 完成工作 → git add + git commit（在 VM 内）
2. AI 告知用户本次 commit 的内容
3. 用户打开终端（macOS Terminal），执行：
   cd ~/Documents/量化
   git remote add origin <你的远程仓库URL>   # 首次只需执行一次
   git push -u origin main                   # 推送到远程
```

### 首次设置远程仓库

用户需要先在你选择的平台上创建空仓库，然后：

```bash
# 在 macOS 终端中执行
cd ~/Documents/量化

# 如果已有远程仓库（GitHub 示例）
git remote add origin git@github.com:vegtbk/quant.git
# 或 HTTPS（Gitee 示例）
git remote add origin https://gitee.com/vegtbk/quant.git

# 首次推送
git push -u origin main
```

---

## 托管平台选择建议

| 平台 | 优势 | 注意 |
|------|------|------|
| **GitHub** | 国际通用，Actions CI 免费，社区活跃 | 国内访问可能较慢 |
| **Gitee（码云）** | 国内速度快，中文界面 | 仓库大小有限制 |
| **GitLab** | 自建部署，CI/CD 强大 | 需要自己维护 |

---

## Commit Message 规范

详见 `ai/_common/RULES.md` 中的 Git 规范章节。

核心规则：
- 标题英文，动词开头，现在时
- 必须包含「已完成」和「待完成」列表
- 每个 commit 做一件事

---

## 注意事项

- `.gitignore` 已配置，数据文件（`data/`、`*.csv` 等）不会被提交
- 如有大文件（>100MB），建议使用 Git LFS
- Cowork VM 内的 git proxy 有已知 bug（403 / 静默失败），因此 **必须从宿主机 push**
