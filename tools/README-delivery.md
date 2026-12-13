# Rev A.4 / D1 重建说明

本说明对应历史Rev A.4 / D1。当前Rev A.5重建说明见README-delivery-a5.md。A4构建脚本读取自身交付目录中冻结的parameters.json，避免后续工作参数改变旧版。STEP 保留解析曲面；WebGL 使用该实体导出的显示网格；PDF 使用参数快照及 CAD 校核数据。

## 目录

仓库中从项目根目录运行。ZIP 的 `source/` 是一个精简重建工程，在该目录运行相同命令即可。

- `cad/fit-parameters.json`：当前工作参数。
- `deliverables/Rev_A4_D1/parameters.json`：本次交付参数快照。
- `tools/build_delivery_cad.py`：构造实体，生成 STP、网格、尺寸校核及三视渲染。
- `tools/build_delivery_pdf.py`：生成 7 页中文矢量尺寸图册。
- `tools/build_delivery_webgl.py`：把网格、校核数据和交互代码嵌入独立 HTML。
- `webgl/viewer_template.html`：WebGL2 交互模板，无外部脚本依赖。

## 重建

本次使用 Python 3.12、CadQuery 2.7.0。依赖版本见 `tools/requirements-delivery.txt`，Open CASCADE 绑定随 CadQuery 安装。PDF 构建还需一款包含中文的 TrueType 字体，以及系统 DejaVu Sans 字体；PDF 成品已嵌入所需字体，阅读时无需安装。

```bash
python3 -m pip install -r tools/requirements-delivery.txt
python3 tools/build_delivery_cad.py
python3 tools/build_delivery_pdf.py --font /path/to/ChineseFont.ttf
python3 tools/build_delivery_webgl.py
```

也可通过 `M30C_CJK_FONT` 环境变量指定中文字体。构建输出位于 `deliverables/Rev_A4_D1/`。查看 HTML 只需本地浏览器，无需 Python、Node、开发服务器或网络。

这些构建脚本固定服务于 Rev A.4 / D1，内含当前尺寸的一致性断言。后续修改设计时，应共同更新版本、参数、断言与图纸标注，再重新生成三种交付文件。改变源参数后，不要只替换 STEP 而继续使用旧图册或旧 HTML。

## 数值与图形

坐标单位为 mm。圈底 Z=0，圈顶 Z=3。X 轴沿两耳中心连线，图示 A 侧槽中心为 X=-52，B 侧为 X=+52；该方向不是新增的车辆实际左右认定。

实体由平面和圆柱面组成。显示网格的绝对离散偏差设置为 0.008 mm，此值只控制网格显示精度，不是加工公差。WebGL 截面、边线和尺寸显示不改变 STEP 实体。

脚本会验证实体有效性、贯通孔、包围尺寸、解析体积与 STEP 回读。PDF 和 STEP 的日期、生成器等元数据可能使重复构建的文件哈希不同；应比较几何和参数一致性。交付版本的文件校验值见 `manifest.json`。

原始照片、历史复核及用户决定继续保存在项目仓库：https://github.com/netplus/camery_m30c
