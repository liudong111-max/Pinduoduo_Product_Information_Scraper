# 项目架构

## 分层

```text
app.py
└── pdd_competitor_collector
    ├── ui
    ├── core
    ├── resources
    └── version.py
```

## UI 层

目录：

```text
src/pdd_competitor_collector/ui/
```

职责：

- 展示主窗口和设置窗口
- 接收用户输入的竞品名称、商品链接、榜单链接
- 调度后台 Worker
- 展示采集进度和错误信息

UI 层不直接解析拼多多页面，也不直接写 Excel。

## Core 层

目录：

```text
src/pdd_competitor_collector/core/
```

职责：

- `browser_manager.py`：管理真实 Chrome 和登录态
- `extractor.py`：从 `window.rawData` 提取商品详情数据
- `rank_extractor.py`：从榜单页提取前 N 名商品和短周期成交文案
- `image_downloader.py`：下载图片素材
- `image_stitcher.py`：拼接详情页长图
- `folder_manager.py`：创建批次和商品资料目录
- `excel_writer.py`：复制模板并写入 Excel
- `task_manager.py`：串起完整采集流程
- `updater.py`：生成更新清单并计算增量更新计划
- `config_manager.py`：管理默认配置和用户配置

## Resources

目录：

```text
src/pdd_competitor_collector/resources/
```

职责：

- 保存默认配置
- 保存 Excel 模板
- 随 PyInstaller 一起打包进程序

运行时配置会复制到：

```text
%APPDATA%/PddCompetitorCollector/
```

## 发布层

```text
scripts/
packaging/
tools/
```

职责：

- `scripts/setup_dev.ps1`：准备开发环境
- `scripts/build_windows.ps1`：生成绿色版
- `scripts/build_installer.ps1`：生成安装向导包
- `scripts/build_release.ps1`：生成发布清单和增量更新包
- `tools/generate_update_manifest.py`：生成文件清单
- `tools/make_update_package.py`：生成增量 zip
- `packaging/pyinstaller/`：PyInstaller 配置
- `packaging/inno/`：Inno Setup 配置

## 采集流程

```text
用户输入
  ↓
链接识别与去重
  ↓
如果是榜单链接，展开前 N 名商品链接
  ↓
真实 Chrome 打开详情页
  ↓
读取 window.rawData
  ↓
下载素材
  ↓
复制 Excel 模板
  ↓
写入商品行
  ↓
保存批次资料
```

## 风控边界

当前稳定版不采集差评。差评通常不在 `window.rawData` 中完整预埋，需要滚动评价区或额外接口加载，容易增加风控触发面。

工具只复用用户自己的真实 Chrome 登录态，不做验证码破解、滑块绕过、代理池或批量账号能力。
