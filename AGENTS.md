# HazLoop_Nexus — 代理指令

## 技术栈

- **Python 3.10**（必须使用 `python3.10` 或 `.venv` — 系统默认是 3.13）

## 虚拟环境

```bash
source .venv/bin/activate
```

通过 `python3.10 -m venv .venv` 创建。运行 Python 命令前始终激活虚拟环境。

## 当前状态

全新项目 — 尚无应用程序代码。按需使用 `pip install`（在 venv 内）安装依赖。

## 命令

| 操作 | 命令 |
|------|------|
| 激活 venv | `source .venv/bin/activate` |
| 安装包 | `pip install <pkg>` |
| 冻结依赖 | `pip freeze > requirements.txt` |

## .gitignore

`.venv/` 已加入 gitignore。切勿提交虚拟环境或 pycache。
