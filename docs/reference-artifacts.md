# 原会话 Rev A 附件索引

以下是 2026-12-08/09 会话生成并保存到 ChatGPT 文件库的非加工参考资料。2026-12-13已补齐原始字节归档，路径和校验值见materials清单。仓库内的 SVG、SCAD 和表格为本次整理的文本可维护版本，并非宣称与原附件逐字节相同。

| 原文件 | SHA-256 |
|---|---|
| M30C_measurement_model_RevA.pdf（独立七页图册） | 075c62fe7017c44bb611ebf019fc64dc0e2835fc309dc61dedc86bae6bace971 |
| M30C_interactive_model.html | a3ce726097dbc8bd23b16e7472297d78934769c6578b7d6044e0d3275ca8bd3a |
| M30C_model_and_measurements_RevA.zip | 4d7ee214037d5f051c324db9a4fe70549e858cc0760abcab2353f58d60b38bd2 |
| M30C_overview_RevA.png | 9aa65b350a377c51546f911fa3f31fd31a95d003820c07e6512badbde64dd093 |
| M30C_ring_parameters_RevA.png | 5d0021ab25f11f1c4bf3eadb78dce419af22d80a6f59cd427c0fe9b36a0dbf68 |

注意：ZIP 内的同名 PDF 与独立 PDF 哈希不同（ZIP内 SHA-256：8bb4985a3ef53212da20119b9c9cc793e8e6c2958b1a3364d8e3a55271139d32）。不假定二者内容完全相同；现场优先使用独立 PDF。全部仅用于测量说明。

## 2026-12-12 耳部造型参考

用户上传喇叭安装件正面图，文件名 image(1).webp。用途：仅指导耳部轮廓改为宽根、渐缩斜肩、外端圆弧。图片未标注具体适配车型/产品型号，不能确认是本车原件或 M30C 机械图；不从照片像素反推尺寸。

| 图中标注 | 视觉指向 | 使用限制 |
|---|---|---|
| 125 mm | 整体外轮廓横向长度 | 仅参考，未验证 |
| 98 mm–110 mm | 两侧安装孔间距的图示范围 | 不是已确认的本车孔距或允许公差 |
| 80 mm | 中部圆形区域上下外缘（含可见橙色泡棉附近） | 不是已确认的 M30C 法兰外径或环内径 |
| 83 mm–95 mm | 下部两处卡扣附近的图示间距范围 | 端点定义/功能待核对，不自动加入设计 |

Rev A.1 未复制图中下侧卡扣及凸筋。参考图原件已按用户统一归档要求保存在materials/reference/；通过新建 [ear-profile.svg](ear-profile.svg) 记录设计意图。原 Rev A 文件仅为历史参考，Rev A.1 宽根直肩为历史方案。

## Rev A.2 追加设计要求

历史误解：将用户所说的凹处理置于最外端圆头。Rev A.2 已撤销，不再作为设计依据。

## Rev A.3 造型确认

用户通过橙色标注明确凹处理位置为左上、左下、右上、右下四条斜肩边，并确认修订后的草案造型。当时确认的造型草案现归档于 [Rev A.3 历史图](history/ear-profile-rev-a3.svg)。该版及原会话 PNG、PDF、HTML/ZIP 均不作为当前设计源。

## Rev A.4 历史外形决定（当前 A.5 沿用）

Rev A.4确定四条直斜肩，厚度暂定3 mm，材料铝合金；这些外形和材料决定由A.5沿用。Rev A.3 原确认图已归档至 [历史图](history/ear-profile-rev-a3.svg)，不再作为当前轮廓。A.4图示保留为历史资料。

## Rev A.5 当前孔形与工作交付

当前CAD和交付为[Rev A.5 / D1](../deliverables/Rev_A5_D1/README.md)：四个原Ø3喇叭圆孔改为宽3的真实弧槽，沿R41.25从原孔基准点向两侧各延长0.5中心线弧长；其余名义几何沿用A.4。用户已结束本轮补测，按现有数据继续工作。2026-12-14[Audit 02](reviews/2026-12-14/source_audit.md)重新审查原始素材和实际STEP，未发现需要改动当前名义几何的证据；冻结交付保留原字节。

## 原始素材统一归档

[素材目录](../materials/README.md)及[SHA-256清单](../materials/manifest.json)覆盖16份原件与历史产物。原始字节已纳入本次提交。2026-12-13[深度复核](../measurements/records/2026-12-13-deep-review.md)区分照片读数、接触边界和设计候选：主体外径保持用户指定88.7；正面约76只是接触对象待核的一方向跨度，内径76.5仍为此前候选。所有历史版本只用于追溯。
