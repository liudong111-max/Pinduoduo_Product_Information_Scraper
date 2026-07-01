# 拼多多竞品资料采集助手

这是一个 Windows 桌面工具，用来采集拼多多竞品资料：商品图、详情图、SKU、店铺名、榜单日销文案，并写入公司 Excel 模板。

当前稳定版不采集差评，避免额外翻评价区触发风控。

## 普通用户怎么用

第一次下载项目后，双击：

```text
1_首次运行_先点我.bat
```

以后打开工具，双击：

```text
2_打开采集助手.bat
```

## 我要发安装包给别人

双击：

```text
3_生成安装包_发给别人.bat
```

生成好的安装包在：

```text
release/
```

别人拿到安装包后，只需要双击、下一步、下一步、完成。

注意：生成安装包前，你电脑要先安装 Inno Setup 6。

下载地址：

```text
https://jrsoftware.org/isdl.php
```

## 我要发新版更新包

双击：

```text
4_生成更新包_发新版.bat
```

按提示输入版本号，例如：

```text
0.2.1
```

如果之前已经发过旧版本，它会让你选择旧版本清单，然后生成“小更新包”。小更新包只包含变化的文件。

## 你只需要记住

```text
第一次运行：点 1
平时打开：点 2
发完整安装包：点 3
发新版更新包：点 4
```

## 开发者命令

准备环境：

```powershell
.\scripts\setup_dev.ps1
```

启动：

```powershell
.\.venv\Scripts\python.exe app.py
```

测试：

```powershell
.\.venv\Scripts\python.exe -m compileall app.py src tools
.\.venv\Scripts\python.exe tools\smoke_test_core.py
.\.venv\Scripts\python.exe tools\smoke_test_update.py
```

生成绿色版：

```powershell
.\scripts\build_windows.ps1
```

生成安装包：

```powershell
.\scripts\build_installer.ps1
```

生成发布清单和增量包：

```powershell
.\scripts\build_release.ps1 -Version 0.2.1 -PreviousManifest .\release\update_manifest_0.2.0.json
```

## 项目结构

```text
.
├── app.py
├── src/pdd_competitor_collector/
│   ├── core/
│   ├── ui/
│   ├── resources/
│   └── version.py
├── scripts/
├── tools/
├── packaging/
└── docs/
```

## 数据来源

商品详情页主要读取：

```text
window.rawData.store.initDataObj
```

常用位置：

- 主图：`goods.topGallery`
- 详情图：`goods.detailGallery`
- SKU：`goods.skus`
- 商家名：`mall.mallName`
- 榜单短周期成交文案：`goods_list[n].ext.group_order_info.text`

## 合规边界

- 不绕过登录
- 不破解验证码
- 不规避滑块或风控
- 不做代理池
- 遇到登录或验证页面时，等待用户人工处理后继续
