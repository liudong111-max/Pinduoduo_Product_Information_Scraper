# 拼多多竞品资料采集助手

Windows 桌面端半自动采集工具。用户登录自己的拼多多账号后，工具通过真实 Chrome 读取商品详情页中的 `window.rawData`，下载主图、副图、详情图，并把 SKU、店铺名、榜单短周期成交文案等信息写入公司 Excel 模板。

当前稳定版不采集差评，避免额外翻评价区触发风控。

## 功能

- 商品详情链接采集
- 榜单链接采集，自动展开前 N 名商品
- 主图、副图、详情页素材下载
- 详情页长图拼接
- SKU 规格和拼单价写入 Excel
- 榜单短周期成交文案写入 Excel 日销列
- 批次内只生成一个 Excel
- 支持最多 4 个并发任务
- 复用用户真实 Chrome 登录态

## 项目结构

```text
.
├── app.py
├── src/pdd_competitor_collector/
│   ├── core/
│   ├── ui/
│   ├── resources/
│   └── version.py
├── tools/
├── scripts/
├── packaging/
│   ├── pyinstaller/
│   └── inno/
├── docs/
├── requirements.txt
└── pyproject.toml
```

## 开发运行

```powershell
.\scripts\setup_dev.ps1
.\.venv\Scripts\python.exe app.py
```

也可以双击项目根目录里的：

```text
拼多多竞品资料采集助手.exe
```

## 测试

```powershell
.\.venv\Scripts\python.exe -m compileall app.py src tools
.\.venv\Scripts\python.exe tools\smoke_test_core.py
```

## 打包发布

生成绿色版：

```powershell
.\scripts\build_windows.ps1
```

生成完整发布产物和更新清单：

```powershell
.\scripts\build_release.ps1 -Version 0.2.0
```

基于上一版清单生成增量更新包：

```powershell
.\scripts\build_release.ps1 -Version 0.2.1 -PreviousManifest .\release\update_manifest_0.2.0.json
```

生成安装向导包需要先安装 Inno Setup 6：

```powershell
.\scripts\build_installer.ps1
```

更多说明见：

```text
docs/RELEASE_WINDOWS.md
docs/UPDATE_STRATEGY.md
```

## 用户数据目录

程序运行时会把个人配置、日志和任务数据库写入：

```text
%APPDATA%/PddCompetitorCollector/
```

这样安装版可以放在 `Program Files`，不会因为写入安装目录失败而出问题。

## 拼多多数据位置

商品详情页主要数据来自：

```text
window.rawData.store.initDataObj
```

常用位置：

- 主图：`goods.topGallery`
- 详情图：`goods.detailGallery`
- SKU：`goods.skus`
- 商家名：`mall.mallName`
- 榜单短周期成交文案：`goods_list[n].ext.group_order_info.text`

差评通常不在 `window.rawData` 中完整预埋，当前稳定版不采集差评。

## 合规边界

- 不绕过登录
- 不破解验证码
- 不规避滑块或风控
- 不做代理池、批量注册等功能
- 遇到登录或验证页面时，等待用户人工处理后继续
