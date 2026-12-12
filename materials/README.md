# 原始素材归档（2026-12-12）

[manifest.json](manifest.json) 为本次会话收集到的 15 个不同原始附件及历史生成文件的路径、字节长度和 SHA-256 校验清单。原文件内容不重编码、不缩图、不修改。图纸、指南和照片区分存放；旧版图纸仅供追溯，不作为当前加工依据。

当前上传状态：清单已提交，Rev A.3 原始 SVG 已按 Git blob SHA 核对并入库；其余14个文件未上传。当前连接器不支持从本地原始附件直接传输二进制内容，已在会话生成 `camery_m30c_original_materials_2026-12-12.zip`（15个文件全部逐项校验通过），待将该包解压至仓库根目录后提交 `materials/`。不要把此清单视为已上传原始照片。

## 内容分类

- reference/：用户提供的原始安装件参考图及四边橙色标注图。
- measurements/：M30C 背面尺寸、正面外径、孔距照片及正面内径复测位置参考原图（4张）。
- history/rev-a/：原 PDF、HTML、ZIP 和两张 PNG（旧版本）。
- history/rev-a3/：两个不同字节版本的 PNG 及原 SVG；仅历史。
- guides/：正面测量位置标注指南，AI 生成标注图仅作定位，刻度读数必须以未改动原照为准。

其中三个原名 .jpg 文件实际为 WebP 格式，保持收到的原始字节及文件名。仓库公开，上传前请核对是否有需要保护的品牌防伪码或其他信息。

在本地 Git 仓库根目录解压后执行 `git add materials/ && git commit -m "archive: preserve original M30C measurement and design assets" && git push`。上传后用清单核验；Windows 可使用 Expand-Archive 解压。项目当前仍为 Rev A.4，等待正面内径复测。
