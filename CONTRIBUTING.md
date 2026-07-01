# 贡献指南

## 本地开发

```powershell
.\scripts\setup_dev.ps1
.\.venv\Scripts\python.exe app.py
```

## 冒烟测试

```powershell
.\.venv\Scripts\python.exe tools\smoke_test_core.py
```

## 目录约定

- `src/pdd_competitor_collector/core/`：采集、浏览器、图片、Excel、配置等业务逻辑。
- `src/pdd_competitor_collector/ui/`：PySide6 桌面界面。
- `src/pdd_competitor_collector/resources/`：默认配置和 Excel 模板。
- `tools/`：本地验证脚本，不参与用户安装。
- `scripts/`：开发、打包、安装包生成脚本。
- `packaging/`：PyInstaller / Inno Setup 配置。
- `docs/`：架构和发布说明。

运行时生成的数据不提交 GitHub，默认位于 `%APPDATA%/PddCompetitorCollector/`。

## 风控边界

本项目只做人工登录后的半自动采集，不绕过验证码、滑块、登录或平台风控。差评需要额外翻评价区，当前稳定版不采集差评。
