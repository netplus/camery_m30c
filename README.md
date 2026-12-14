# 九代凯美瑞 M30C 双耳转接圈

**项目状态：工作版交付（WORKING_DESIGN_DELIVERY）｜Rev A.5｜2026-12-14 原始素材复核**

**最终目标：** 设计一套适配九代凯美瑞原仪表台安装位与 RS Audio Neo M30C 的转接圈，形成经过实物验证、能够交付 CNC 加工的完整图纸和三维模型。

> 2026-12-13用户决定：接受约0.2 mm量级的估读偏差，结束本轮补测，按现有数据继续设计。现有试配参数作为工作输入；原图与此前复核保留追溯。约0.2 mm没有被自动写成加工公差。

## 背景与已确认需求

原车音响改装效果良好，遗留问题为 M30C 体积偏大，安装方式需优化。仅优化安装接口，不改变喇叭本体及原车安装孔。

- 定制圆环位于上方，M30C 位于下方，通过四颗螺丝连接。
- 圆环外缘有两个对向外伸耳朵，各有一个原车固定孔，使用原装螺丝固定于仪表台原支座。
- 2026-12-12：耳部改为原车风格的宽根渐缩双耳，整体近似梭形（圆环两侧宽根斜边过渡、外端圆弧收口）；不再采用窄条胶囊形耳朵。具体轮廓与尺寸待实物标定。
- Rev A.4确定、Rev A.5沿用的外形：四条圆环至安装耳的斜肩采用直线，与中央外圆及耳端凸圆相切；保留左右凸圆端和六孔布局。厚度暂定3 mm，材料为铝合金（具体牌号及表面处理待定）。Rev A.3 为历史版本。
- 喇叭侧四个弧槽的基准点每隔90°；左右两个基准点与两个耳槽中心共线，且直线经过圆心。各弧槽宽3 mm，沿R41.25分布圆从原孔基准点向两侧各延伸0.5 mm中心线弧长。
- 喇叭侧孔与车侧孔是两组独立孔，共六孔。
- 内孔必须避开振膜、悬边、高音等禁压区域；承压仅作用在固定法兰。
- 是否保留原喇叭网罩、是否使用密封垫、铝合金牌号/状态、紧固形式、厚度验证及数量待确认。

## 当前交付：Rev A.5 / D1

四个喇叭圆孔按用户请求更新为真实弧形槽。每槽保留原孔位置作为中心线弧长中点，槽宽3 mm，沿R41.25分布圆向两端各延伸0.5 mm；两端圆弧R1.5，内/外边R39.75/R42.75。其余尺寸沿用A.4。

**直接用鼠标查看：** 下载 [M30C_Rev_A5_D1_WebGL.html](deliverables/Rev_A5_D1/M30C_Rev_A5_D1_WebGL.html)，在本地浏览器打开。左键旋转、滚轮缩放、右键平移，可查看弧槽尺寸和剖切。

- [完整交付包 ZIP](deliverables/M30C_Rev_A5_D1_Package.zip)
- [中文PDF尺寸图册](deliverables/Rev_A5_D1/M30C_Rev_A5_D1_Drawings.pdf)
- [CAD实体 STEP / .stp](deliverables/Rev_A5_D1/M30C_Adapter_Rev_A5_D1.stp)
- [通用GLB模型](deliverables/Rev_A5_D1/M30C_Rev_A5_D1.glb)
- [交付说明与参数](deliverables/Rev_A5_D1/README.md)
- [弧槽修订依据](measurements/records/2026-12-13-arc-slot-revision.md)

新增余量作用于周向对孔；径向配合仍由3 mm槽宽和螺杆直径决定。PDF、解析STEP及同源WebGL/GLB保持一致。本轮沿用现有测量，不再补测。

历史文件继续保留：[A.4 / D1材料](deliverables/Rev_A4_D1/README.md)、[A.4完整3D包](deliverables/Rev_A4_3D/README.md)。

## 2026-12-14 原始素材深度复核（Audit 02）

已独立复看原始照片、核对用户历次更正、重新读取交付STP的实际曲面，并比对当前PDF、WebGL、GLB及ZIP。未发现需要改动A.5名义几何的证据；原始素材和A.5冻结交付均保留原字节。

- [图文复核PDF](docs/reviews/2026-12-14/M30C_Rev_A5_Source_Audit_2026-12-14.pdf)
- [完整复核正文与来源](docs/reviews/2026-12-14/source_audit.md)
- [尺寸证据映射CSV](docs/reviews/2026-12-14/evidence_matrix.csv)
- [独立STEP检查](docs/reviews/2026-12-14/geometry_checks.json)、[文件一致性检查](docs/reviews/2026-12-14/trace_artifact_checks.json)

约74.7、88.7、82.5、76.0的照片估读未被本次复核推翻；76.5内径和两轴均取82.5仍是工作输入，不能升格为独立实测。两份外径图片来自同一拍摄画面；原车尺寸链6+4+104+3.5+6.5=124闭合。四个弧槽沿R41.25每侧0.5、宽3的实体落实正确，主要增加周向余量。本轮仅修正陈旧文档状态及说明，不安排补测，不新增通用±0.2加工公差。

## 工作入口

| 文件 | 用途 |
|---|---|
| [docs/design.md](docs/design.md) | 结构、约束、参数映射与设计决策 |
| [docs/measurement.md](docs/measurement.md) | 实物测量说明、基准和照片清单 |
| [docs/measurement-layout.svg](docs/measurement-layout.svg) | 历史六孔测量基准示意（A.5孔形见当前PDF） |
| [docs/ear-profile.svg](docs/ear-profile.svg) | A.4外形历史示意；A.5沿用该外形、四小孔已改弧槽 |
| [cad/fit-parameters.json](cad/fit-parameters.json) | 最新试配参数及证据等级（外径88.7，内径76.5仍为候选） |
| [materials/README.md](materials/README.md) | 原始素材归档状态、文件清单与校验方法 |
| [measurements/template.csv](measurements/template.csv) | 现场测量填写表，S/V/D 数据全部留空 |
| [measurements/template.json](measurements/template.json) | 机器可读模板，数值均为 null |
| [tools/build_delivery_cad_a5.py](tools/build_delivery_cad_a5.py) | 当前A.5精确CAD工作源、STEP及WebGL网格生成 |
| [cad/M30C_adapter_parametric.scad](cad/M30C_adapter_parametric.scad) | 前序SCAD预览源，当前实体交付采用上列CAD源 |
| [docs/release-checklist.md](docs/release-checklist.md) | CNC 发布条件与最终交付要求 |
| [AGENTS.md](AGENTS.md) | 后续协作和数据治理约定 |

## 最新推进决定

**按现有数据继续设计，本轮不再安排补测/复测。** 用户接受约0.2 mm量级偏差作为继续工作的假设，详见[本次决定](measurements/records/2026-12-13-continue-with-existing-data.md)。外径88.7、内径76.5、原四孔基准距82.5、耳槽中心距104、总长124及10×8/9×7耳槽继续作为当前工作参数；四个喇叭圆孔已按后续指令改为3 mm宽弧槽，各端中心线延伸0.5 mm。3 mm厚度仍为暂定，材料铝合金。

此前8页图册和26项复测表作为历史审查资料保留，不再是当前要求完成的补测任务。照片估读来源等级保留，不冒写成新增实物校准；内径76.5沿用现有试配值，无需为本轮继续建模再次请求确认。

## 前序测量与复核记录

**2026-12-13原始照片深度复核发生于Rev A.4阶段，以下为历史记录。** 详见[深度复核报告](measurements/records/2026-12-13-deep-review.md)、[复测填写表](measurements/records/2026-12-13-remeasurement.csv)及[复核图册](docs/reviews/M30C_measurement_deep_review_2026-12-13.pdf)。

主体外径保持用户指定88.7 mm。背面约74.7应称后部轮廓外跨；对孔照片约82.5只是一次开度估读，两组孔心距均未标定；新照片约76.0的具体接触边界、高度及固定/运动属性仍待实物确认。内径76.5继续保留为此前试配候选，不能凭本次照片复看直接定型。现有照片未出现足以大幅改写读数的证据，但读数名称和证据等级已修正。

原车报告的总长124、中心距104、孔宽8/7及端部净距6/6.5在沿X测量的条件下闭合。端圆R10、零偏心、两轴孔距均暂取82.5及槽总长10/9仍是模型假设或候选值。两个槽各比原圆孔新增X向±1 mm范围，不能把102至106 mm视为保证的实际装配孔距范围。直斜肩、铝合金、厚3 mm（暂定）及六孔拓扑保持。

原始估读与历次文字测量保留在[初步记录](measurements/records/2026-12-12-preliminary.md)中追溯；证据来源与几何演算保留深度复核记录；工作安排以本次用户决定为准。模板与复测表保留空白，不再要求本轮填写。

## 阶段与验收

| 阶段 | 状态 | 完成条件 |
|---|---|---|
| 结构方案 | 已确认 | 上置圈/下置 M30C、双耳六孔共线关系 |
| Rev A.5结构 | 四个喇叭孔更新为弧槽 | 槽宽3、中心线各侧0.5；外形及其他名义尺寸沿用 |
| 本轮测量收集 | **按用户决定收束** | 采用现有读数继续工作；不安排重复补测 |
| PDF / STEP / WebGL / GLB工作版 | **Rev A.5 / D1** | 按现有输入交付文件并检查数字、实体及显示一致性 |
| 样件与装车验证 | 未开始 | 无干涉/异响/松动，原装螺丝可靠夹紧，安全审查 |
| CNC 正式发布 | 未开始 | 审核通过的 STEP、PDF 加工图、DXF（适用时）、BOM 与版本记录 |

当前按弧槽修订形成A.5 / D1工作版；本轮不再补测。保留原始估读与工作选择，不自动给全部尺寸套用±0.2 mm加工公差。导出授权见[本轮请求](measurements/records/2026-12-13-delivery-request.md)。

## 参考资料与边界

原厂产品页：https://rsaudio.de/produkt/rs-neo-30c/

2026-12-08 会话资料检索未获得该型号可核实的完整机械尺寸图；官网 Neo 系列规格书中其他型号（如 M70）的尺寸不得代用。原会话曾生成七页 PDF、交互 HTML 和 ZIP 测量资料包；仓库中的文本、示意图与参数模型以本工程维护版本为准，原会话二进制附件另存，未把其当作已发布加工资料。

2026-12-12 新附件仅用于耳部形态参考，图示数字及原件卡扣均不直接移植；详见 [参考图解读](docs/reference-artifacts.md#2026-12-12-耳部造型参考)。原 Rev A PDF/HTML/ZIP 为历史版本，耳部外形由Rev A.4确定、Rev A.5沿用（历史版本见[原始素材索引](docs/reference-artifacts.md)）。

当前文件按用户请求提供用于设计沟通、CAD交换与演示；正式生产批准与工作文件交付分别记录。原始来源、参数、CAD源和验证记录随项目保留。
