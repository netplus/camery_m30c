# Audit 02：原始素材与 Rev A.5 交付复核

日期：2026-12-14。审查基线：`7cc0be49b526862256cc803be74bb10cf35f9559`。

本轮没有改动原件、当前工作参数或 Rev A.5 / D1 冻结交付。原车尺寸链与四个真实弧槽的数字几何核对一致；照片估读和设计选择分别保留来源身份。用户已结束本轮补测。

## 阅读文件

- [图文复核 PDF](M30C_Rev_A5_Source_Audit_2026-12-14.pdf)：含四种原始卡尺摆位、观察裁剪、当前模型及尺寸解释。
- [完整报告](source_audit.md)：逐项结论、条件公式及原始来源链接。
- [尺寸证据映射](evidence_matrix.csv)：30 项中文记录，UTF-8 BOM，便于表格软件打开；不是加工尺寸表。
- [审核摘要](audit_summary.json)：本轮范围、保持不变的主要文件哈希与文档修订。
- [独立 STEP 提取](geometry_checks.json)：直接读取实际曲面、端圆轴心、内外轮廓，不依赖建模生成器。
- [文件核对结果](trace_artifact_checks.json)：素材、冻结交付、ZIP 与显示网格的逐项检查。
- [本次文件清单](manifest.json)：本目录与复核脚本的字节长度、SHA-256。

原始素材仍位于仓库 `materials/`，本轮不重编码、不覆盖。当前加工沟通模型继续采用 `deliverables/Rev_A5_D1/`；本审核目录没有另建一个尺寸不同的模型。

## 可复算方法

在仓库根目录执行，先安装原 A.5 交付所列的运行依赖；几何检查用 CadQuery/OCP，文件检查用 Python、NumPy、Pillow、PyMuPDF，PDF 排版用 ReportLab 和中文 TrueType 字体。

```bash
python tools/audit_source_geometry_20261214.py --root . --output tmp/source-audit/geometry_checks.json
python tools/audit_source_artifacts_20261214.py --root . --output tmp/source-audit/trace_artifact_checks.json
python tools/build_source_audit_pdf_20261214.py --font /path/to/chinese-font.ttf
```

前两项仅读取当前资料并向指定路径写审核结果，不写回参数或模型。第三项由正文与已有原照重新生成图文报告；原照裁剪由构建脚本生成，仅辅助观察，不构成测量。

报告中的 0.2 mm 场景仅解释误差方向，不分配加工公差。本次只核对已有证据和数字文件；先前浏览器交互、剖切和 GLB 格式测试保留原记录，没有将它们计作本轮新增的实物验证。
