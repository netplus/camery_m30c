# Rev A.5 / D1 重建说明

A.5把四个喇叭圆孔改为3 mm等宽弧槽，中心线沿R41.25分布圆、从原孔基准点向两侧各延伸0.5 mm。其他几何沿用A.4。现有A.4交付与源码继续保留。

## 输入与输出

从仓库根目录运行；ZIP的source/是精简重建工程，也作为根目录运行。

- 冻结输入：`deliverables/Rev_A5_D1/parameters.json`。
- 当前工作参数另存：`cad/fit-parameters.json`。历史构建脚本读取各自冻结快照。
- CAD与网格：`tools/build_delivery_cad_a5.py`。
- PDF：`tools/build_delivery_pdf_a5.py`。
- WebGL：`tools/build_delivery_webgl_a5.py`，模板`webgl/viewer_template_a5.html`。
- GLB：`tools/export_delivery_glb_a5.py`。
- 输出目录：`deliverables/Rev_A5_D1/`。

## 重建命令

本版使用Python 3.12、CadQuery 2.7.0。Python依赖见requirements-delivery-a5.txt。PDF还需中文TrueType字体和系统DejaVu Sans字体；成品PDF已嵌入字体。

```bash
python3 -m pip install -r tools/requirements-delivery-a5.txt
python3 tools/build_delivery_cad_a5.py
python3 tools/build_delivery_pdf_a5.py --font /path/to/ChineseFont.ttf
python3 tools/build_delivery_webgl_a5.py
```

PDF亦支持M30C_CJK_FONT环境变量。GLB导出与官方校验还需要Node.js和Khronos gltf-validator：

```bash
npm install --prefix .build-tools gltf-validator@2.0.0-dev.3.10
python3 tools/export_delivery_glb_a5.py --validator-module ./.build-tools/node_modules/gltf-validator
```

查看交付的HTML不需要上述开发环境，也不需要网络或服务器。

## 几何与版本

四个弧槽的名义中点仍为(±41.25,0)/(0,±41.25)，槽宽3，端圆R1.5，内外边为R39.75/R42.75的解析圆弧。绘图与显示应使用同一轮廓；不要只改尺寸文字而保留旧圆孔网格。

STP与PDF单位为mm，圈底Z=0、圈顶Z=3。GLB按glTF惯例转为米制Y-up：[x,y,z]mm映射为[x,z,-y]×0.001m，原始mm参数保存于附加数据。WebGL保留工程坐标与mm标注。

显示网格离散设置0.008 mm，仅控制显示，不是加工公差。后续修订请创建新版本、同步参数与标注并重建所有格式。检查记录说明本版的实际校核结果；文件元数据可能使重复构建哈希不同，应同时核对参数与几何。

原始照片、用户决定和完整历史保存在：https://github.com/netplus/camery_m30c
