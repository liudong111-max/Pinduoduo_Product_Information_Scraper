# Windows 发布流程

## 1. 准备开发环境

```powershell
.\scripts\setup_dev.ps1
```

## 2. 本地验证

```powershell
.\.venv\Scripts\python.exe -m compileall app.py src tools
.\.venv\Scripts\python.exe tools\smoke_test_core.py
```

## 3. 生成绿色版

```powershell
.\scripts\build_windows.ps1
```

输出目录：

```text
dist/拼多多竞品资料采集助手/
```

## 4. 生成发布清单

```powershell
.\scripts\build_release.ps1 -Version 0.2.0
```

输出：

```text
dist/拼多多竞品资料采集助手/update_manifest.json
release/update_manifest_0.2.0.json
```

## 5. 生成安装包

先安装 Inno Setup 6，然后运行：

```powershell
.\scripts\build_installer.ps1
```

输出目录：

```text
release/
```

## 6. 生成增量更新包

假设上一版清单是 `release/update_manifest_0.2.0.json`，新版是 `0.2.1`：

```powershell
.\scripts\build_release.ps1 `
  -Version 0.2.1 `
  -PreviousManifest .\release\update_manifest_0.2.0.json
```

输出类似：

```text
release/update_0.2.0_to_0.2.1.zip
```

这个 zip 只包含新增或变更过的文件，以及更新计划。

## 注意

- 当前稳定版不采集差评，避免额外翻评价区触发风控。
- 用户配置、日志和任务数据库在 `%APPDATA%/PddCompetitorCollector/`。
- 安装目录只放程序文件，升级时不要覆盖用户数据目录。
- 真正在线自动更新时，需要独立 updater 进程替换正在运行的程序文件。
