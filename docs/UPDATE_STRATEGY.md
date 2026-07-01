# 安装包和增量升级方案

## 目标

这个项目按桌面软件方式发布：

1. 首次安装使用安装向导，像常见 Windows 软件一样一步步安装。
2. 程序版本号统一管理。
3. 每次发布生成完整绿色版、安装包和更新清单。
4. 小版本升级只下载变化文件，不要求用户重新下载完整安装包。
5. 用户数据放在 `%APPDATA%/PddCompetitorCollector/`，升级不会覆盖采集结果和个人配置。

## 发布产物

```text
release/
├── 拼多多竞品资料采集助手_Setup_0.2.0.exe
├── update_manifest_0.2.0.json
└── update_0.2.0_to_0.2.1.zip
```

## 完整安装

完整安装使用 Inno Setup：

```powershell
.\scripts\build_windows.ps1
.\scripts\build_installer.ps1
```

安装包配置在：

```text
packaging/inno/pdd_competitor_collector.iss
```

## 更新清单

每个绿色版目录都会生成：

```text
update_manifest.json
```

清单内容包括：

- 版本号
- 文件相对路径
- 文件大小
- SHA256
- 可选下载 URL

生成命令：

```powershell
.\scripts\build_release.ps1 -Version 0.2.0
```

## 增量更新包

有上一版清单时，可以生成只包含变化文件的 zip：

```powershell
.\scripts\build_release.ps1 `
  -Version 0.2.1 `
  -PreviousManifest .\release\update_manifest_0.2.0.json
```

内部逻辑：

1. 生成新版绿色版。
2. 生成新版 `update_manifest.json`。
3. 对比上一版和新版清单。
4. 只复制新增或 SHA256 变化的文件。
5. 记录需要删除的旧文件。
6. 打包为 `update_旧版本_to_新版本.zip`。

## 后续接在线升级

现在已经具备离线生成增量包的能力。下一步可以在 UI 中接入：

1. 启动时读取配置项 `update_manifest_url`。
2. 下载远端 `update_manifest.json`。
3. 和本地安装目录中的清单对比。
4. 下载增量 zip。
5. 启动独立 updater 进程。
6. 主程序退出后替换文件。
7. 重新启动主程序。

注意：Windows 正在运行的 exe 不能直接覆盖，所以真正在线更新时需要一个独立的小 updater 程序负责替换文件。

## 版本号位置

```text
src/pdd_competitor_collector/version.py
pyproject.toml
packaging/inno/pdd_competitor_collector.iss
```

发布前需要保持三处版本一致。后续可以再做一个 `bump_version.ps1` 脚本统一修改。
