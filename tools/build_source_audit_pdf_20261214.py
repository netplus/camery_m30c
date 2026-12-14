#!/usr/bin/env python3
"""Build the 2026-12-14 source audit PDF; never edit the Rev A.5 deliverables.

Final narrative source: docs/reviews/2026-12-14/source_audit.md.
All photographic crops are observation aids, not dimensional measurements.
Run with --preview to inspect the original-photo page framework only.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import io
import math
import os
import re
from pathlib import Path

from PIL import Image as PILImage
from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/reviews/2026-12-14'
TMP = ROOT / 'tmp/audit-20261214/pdf'
PHOTOS = ROOT / 'materials/measurements'
MD = OUT / 'source_audit.md'
PDF = OUT / 'M30C_Rev_A5_Source_Audit_2026-12-14.pdf'
DEFAULT_FONT = Path(os.environ.get('M30C_CJK_FONT', str(ROOT.parent / 'm30c_project/tmp/CJK.ttf')))

PW, PH = landscape(A4)
M = 35
CW = PW - 2 * M
NAVY = '#15364B'
TEAL = '#087D87'
GREY = '#5B6C79'
PALE = '#EDF4F6'
LINE = '#D4E1E7'
ORANGE = '#A9592D'


def inline(text: str) -> str:
    text = text.replace('\u2011', '-').replace('\u2013', '-').replace('\u2014', '-').replace('\u2212', '-')
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1', text)
    text = html.escape(text, quote=False)
    text = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'`([^`]+)`', r'\1', text)
    return text.replace('\n', '<br/>')


def md_sections(text: str) -> list[dict]:
    sections = []
    current = {'title': '', 'lines': []}
    for line in text.splitlines():
        if line.startswith('## '):
            if current['title'] or current['lines']:
                sections.append(current)
            current = {'title': line[3:].strip(), 'lines': []}
        else:
            current['lines'].append(line)
    sections.append(current)
    return sections


def blocks(lines: list[str]) -> list[dict]:
    result = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith('### '):
            result.append({'kind':'h3', 'text':line[4:]})
            i += 1
        elif line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                cells = [cell.strip() for cell in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', cell.replace(' ', '')) for cell in cells):
                    rows.append(cells)
                i += 1
            result.append({'kind':'table', 'rows':rows})
        elif line.startswith('- ') or re.match(r'^\d+\. ', line):
            result.append({'kind':'li', 'text':re.sub(r'^(?:- |\d+\. )','',line)})
            i += 1
        else:
            parts = [line]
            i += 1
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(('### ','|','- ')) and not re.match(r'^\d+\. ',lines[i]):
                parts.append(lines[i].strip())
                i += 1
            result.append({'kind':'p', 'text':' '.join(parts)})
    return result


def section_data(text):
    found = {}
    for section in md_sections(text):
        match = re.match(r'^(\d+)\.', section['title'])
        if match:
            found[int(match.group(1))] = blocks(section['lines'])
    if set(found) != set(range(1,10)):
        raise ValueError('Expected all nine source-audit sections.')
    return found


def subsection(section, number):
    selected = []
    active = False
    for block in section:
        if block['kind'] == 'h3':
            if active:
                break
            active = block['text'].startswith(number+' ')
        elif active:
            selected.append(block)
    return selected


def paragraphs(section):
    return [block['text'] for block in section if block['kind'] == 'p']


def list_items(section):
    return [block['text'] for block in section if block['kind'] == 'li']


def first_table(section):
    return next(block['rows'] for block in section if block['kind'] == 'table')


class AuditPDF:
    def __init__(self, path: Path, font: Path, source_hash: str = ''):
        path.parent.mkdir(parents=True, exist_ok=True)
        # Binary image streams avoid ASCII85's 25% size overhead without
        # changing JPEG pixels or lossless linework compression.
        rl_config.useA85 = False
        pdfmetrics.registerFont(TTFont('AuditCJK', str(font)))
        pdfmetrics.registerFontFamily('AuditCJK', normal='AuditCJK', bold='AuditCJK', italic='AuditCJK', boldItalic='AuditCJK')
        self.c = canvas.Canvas(str(path), pagesize=(PW, PH), pageCompression=1)
        self.c.setTitle('M30C Rev A.5 原始素材、参数来源与几何复核 - 2026-12-14')
        self.c.setAuthor('M30C adapter project')
        self.c.setSubject('Existing-source review; no new measurements or manufacturing tolerances')
        self.page = 0
        self.source_hash = source_hash
        base = dict(fontName='AuditCJK', textColor=colors.HexColor(NAVY), wordWrap='CJK', splitLongWords=True)
        self.styles = {
            'body': ParagraphStyle('body', fontSize=10.1, leading=15.8, **base),
            'small': ParagraphStyle('small', fontSize=8.5, leading=12.3, **{**base, 'textColor': colors.HexColor(GREY)}),
            'tiny': ParagraphStyle('tiny', fontSize=7.4, leading=10.3, **{**base, 'textColor': colors.HexColor(GREY)}),
            'h2': ParagraphStyle('h2', fontSize=13.3, leading=20, **{**base, 'textColor': colors.HexColor(TEAL)}),
            'big': ParagraphStyle('big', fontSize=17, leading=26, **base),
            'cell': ParagraphStyle('cell', fontSize=9.2, leading=13.4, **base),
            'head': ParagraphStyle('head', fontSize=9.2, leading=13.4, **{**base, 'textColor': colors.white}),
        }

    def new_page(self, title: str, subtitle: str = '', kicker: str = 'SOURCE AUDIT / 2026-12-14') -> float:
        if self.page:
            self.footer()
            self.c.showPage()
        self.page += 1
        c = self.c
        c.setFillColor(colors.HexColor(TEAL))
        c.rect(M, PH-38, 31, 3, fill=1, stroke=0)
        c.setFont('AuditCJK', 8.4)
        c.setFillColor(colors.HexColor(GREY))
        c.drawString(M+43, PH-39, kicker)
        c.setFont('AuditCJK', 21)
        c.setFillColor(colors.HexColor(NAVY))
        c.drawString(M, PH-74, title)
        if subtitle:
            self.para(subtitle, M, PH-87, CW, 'small', 30)
        return PH - 119

    def footer(self):
        c = self.c
        c.setStrokeColor(colors.HexColor(LINE))
        c.setLineWidth(.55)
        c.line(M, 35, PW-M, 35)
        c.setFillColor(colors.HexColor(GREY))
        c.setFont('AuditCJK', 7.6)
        c.drawString(M, 22, 'M30C / Rev A.5 / 现有素材复核 / 不新增实测或加工公差')
        c.drawRightString(PW-M, 22, f'{self.page:02d}')

    def para(self, text, x, top, width, style='body', max_h=None):
        p = Paragraph(inline(str(text)), self.styles[style])
        _, height = p.wrap(width, PH)
        if max_h is not None and height > max_h + .1:
            raise ValueError(f'Page {self.page}: text exceeds box ({height:.1f}>{max_h:.1f}): {str(text)[:100]}')
        if top-height < 44:
            raise ValueError(f'Page {self.page}: text overlaps footer: {str(text)[:100]}')
        p.drawOn(self.c, x, top-height)
        return top-height

    def paras(self, texts, x, top, width, style='body', gap=9):
        for text in texts:
            top = self.para(text, x, top, width, style) - gap
        return top

    def table(self, rows, x, top, widths, header=True, font_size=None, pad=7):
        cell = self.styles['cell']
        head = self.styles['head']
        if font_size:
            cell = ParagraphStyle('compact-cell', parent=cell, fontSize=font_size, leading=font_size*1.45)
            head = ParagraphStyle('compact-head', parent=head, fontSize=font_size, leading=font_size*1.45)
        data = [[Paragraph(inline(str(value)), head if header and row_index == 0 else cell)
                 for value in row] for row_index, row in enumerate(rows)]
        table = Table(data, colWidths=widths, hAlign='LEFT')
        commands = [('VALIGN',(0,0),(-1,-1),'TOP'),
                    ('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
                    ('TOPPADDING',(0,0),(-1,-1),pad),('BOTTOMPADDING',(0,0),(-1,-1),pad),
                    ('LINEBELOW',(0,0),(-1,-1),.4,colors.HexColor(LINE)),
                    ('ROWBACKGROUNDS',(0,1 if header else 0),(-1,-1),[colors.white,colors.HexColor(PALE)])]
        if header:
            commands.append(('BACKGROUND',(0,0),(-1,0),colors.HexColor(NAVY)))
        table.setStyle(TableStyle(commands))
        _, height = table.wrap(sum(widths), PH)
        if top-height < 44:
            raise ValueError(f'Page {self.page}: table overlaps footer; height={height:.1f}, top={top:.1f}')
        table.drawOn(self.c, x, top-height)
        return top-height

    def image(self, path, x, top, width, height, panel=False):
        path = Path(path)
        im = PILImage.open(path).convert('RGB')
        iw, ih = im.size
        scale = min(width/iw, height/ih)
        dw, dh = iw*scale, ih*scale
        if panel:
            self.c.setFillColor(colors.HexColor('#F3F6F7'))
            self.c.roundRect(x, top-height, width, height, 5, stroke=0, fill=1)
        # Preserve source bytes and pixel dimensions. Only photographic PDF
        # embeds use JPEG; scale crops and CAD/reference linework stay lossless.
        is_photo = path.parent == PHOTOS or path == ROOT/'materials/reference/image(1).webp'
        if is_photo:
            display = io.BytesIO()
            im.save(display, format='JPEG', quality=94, subsampling=0, optimize=True)
            display.seek(0)
            reader = ImageReader(display)
        else:
            reader = ImageReader(im)
        self.c.drawImage(reader, x+(width-dw)/2, top-height+(height-dh)/2,
                         width=dw, height=dh, preserveAspectRatio=True, mask='auto')
        return top-height

    def callout(self, text, x, top, width, height, accent=TEAL):
        self.c.setFillColor(colors.HexColor(PALE))
        self.c.roundRect(x, top-height, width, height, 6, stroke=0, fill=1)
        self.c.setFillColor(colors.HexColor(accent))
        self.c.rect(x, top-height, 3, height, fill=1, stroke=0)
        self.para(text, x+14, top-11, width-28, 'body', height-20)
        return top-height

    def finish(self):
        self.footer()
        self.c.save()


def make_observation_crops():
    TMP.mkdir(parents=True, exist_ok=True)
    specs = [
        ('1000013756', (735,1110,935,1536), 90),
        ('1000013757', (0,475,660,675), 180),
        ('1000013758', (320,0,505,565), -90),
        ('1000013781', (590,545,1152,727), 0),
    ]
    out = {}
    for stem, box, angle in specs:
        im = PILImage.open(PHOTOS/f'{stem}.jpg').convert('RGB').crop(box)
        if angle:
            im = im.rotate(angle, expand=True)
        path = TMP/f'{stem}_scale_observation.png'
        im.save(path)
        out[stem] = path
    return out


def photo_page(doc, title, subtitle, items, crops):
    top = doc.new_page(title, subtitle)
    gap = 24
    colw = (CW-gap)/2
    for n, item in enumerate(items):
        stem, label, caption = item
        x = M+n*(colw+gap)
        doc.para(label, x, top, colw, 'h2', 24)
        image_top = top-30
        doc.image(PHOTOS/f'{stem}.jpg', x, image_top, colw, 226, panel=True)
        doc.para('原图保持构图；下方为观察裁剪，非测量。', x, image_top-231, colw, 'tiny', 13)
        doc.image(crops[stem], x, image_top-248, colw, 67)
        doc.para(caption, x, image_top-324, colw, 'small', 55)
        doc.para(f'原件：materials/measurements/{stem}.jpg', x, image_top-385, colw, 'tiny', 13)


def photo_pages(doc, crops):
    photo_page(doc, '原始照片 01 / 背部外跨与前法兰外跨',
               '保留约数及原始构图。主尺读数、卡爪落点与设计参数分别记录。', [
        ('1000013756', 'P1 / 约 74.7 mm / 背面局部外跨',
         '外测量大爪夹背侧灰色结构。具体台阶与轴向高度部分被遮挡；它不是完整后部通过包络，也不能直接称圈内径。'),
        ('1000013757', 'P2 / 约 88.7 mm / 前安装法兰外跨',
         '左右大爪靠近灰色最外法兰边缘，量的定义较清楚。长文件名JPEG为同一画面的另一版本，不增加独立测量次数。'),
    ], crops)
    photo_page(doc, '原始照片 02 / 孔附近开距与正面边界',
               '照片可复现读数量级，但遮挡使接触定义仍有边界。', [
        ('1000013758', 'P3 / 约 82.5 mm / 孔附近卡尺开距',
         '两爪尖各遮住部分安装孔。照片未证明定位于孔中心，也不能确认是哪侧孔壁接触。孔距输入继续沿用原决定。'),
        ('1000013781', 'P4 / 约 76.0 mm / 正面一方向外跨',
         '测量面靠近法兰内侧深色圆形前缘。接触层、高度及固定/运动属性未由照片确认；不能直接当完整避空直径。'),
    ], crops)


def build_preview(font: Path):
    crops = make_observation_crops()
    out = TMP/'photo_layout_preview.pdf'
    doc = AuditPDF(out, font)
    photo_pages(doc, crops)
    doc.finish()
    return out


def arrow(doc, x1, y1, x2, y2, color, both=False):
    c = doc.c
    c.setStrokeColor(colors.HexColor(color))
    c.setFillColor(colors.HexColor(color))
    c.setLineWidth(1.6)
    c.line(x1,y1,x2,y2)
    a = math.atan2(y2-y1, x2-x1)
    def end(x,y,angle):
        p = c.beginPath()
        p.moveTo(x,y)
        p.lineTo(x-7*math.cos(angle-.35),y-7*math.sin(angle-.35))
        p.lineTo(x-7*math.cos(angle+.35),y-7*math.sin(angle+.35))
        p.close()
        c.drawPath(p,fill=1,stroke=0)
    end(x2,y2,a)
    if both:
        end(x1,y1,a+math.pi)


def direction_diagram(doc, x, top, width, height):
    """A vector direction diagram only; no dimensional scale or generated imagery."""
    c = doc.c
    c.setFillColor(colors.HexColor(PALE))
    c.roundRect(x,top-height,width,height,6,stroke=0,fill=1)
    cx, cy, radius = x+width*.40, top-height*.53, min(width,height)*.28
    c.setStrokeColor(colors.HexColor('#91A5B2'))
    c.setLineWidth(1)
    c.setDash(4,4)
    c.circle(cx,cy,radius,stroke=1,fill=0)
    c.setDash()
    c.setFillColor(colors.HexColor(NAVY))
    c.circle(cx,cy,2.4,stroke=0,fill=1)
    c.circle(cx+radius,cy,3.2,stroke=0,fill=1)
    arrow(doc,cx+radius,cy-57,cx+radius,cy+57,TEAL,True)
    arrow(doc,cx+radius-49,cy,cx+radius+49,cy,ORANGE,True)
    doc.para('周向 / 切向', cx+radius-40,cy+83,100,'small',15)
    doc.para('径向',cx+radius+16,cy-11,60,'small',15)
    doc.para('O',cx-12,cy-8,24,'small',15)
    doc.para('绕圆心的方向', x+14, top-13,width-28,'small',16)
    doc.para('方向示意，非比例；不用于加工定位。',x+14,top-height+29,width-28,'tiny',14)


def build_final(font: Path):
    source = MD.read_text(encoding='utf-8')
    source_hash = hashlib.sha256(source.encode('utf-8')).hexdigest()
    sec = section_data(source)
    crops = make_observation_crops()
    doc = AuditPDF(PDF, font, source_hash)

    # 1: decision and scope; exact source paragraphs and bullet decisions.
    top = doc.new_page('M30C 双耳转接圈 / 原始素材深度复核',
        'Audit 02 / 2026-12-14 / 审查对象 Rev A.5 / D1 / 长度单位 mm，角度另标')
    p = paragraphs(sec[1])
    top = doc.callout(p[0],M,top,CW,71)-18
    left, right = 489, CW-489-26
    y = doc.para(p[1],M,top,left,'body')-13
    y = doc.para('本轮处理',M,y,left,'h2')-5
    for n,item in enumerate(list_items(sec[1]),1):
        y = doc.para(f'{n}. {item}',M,y,left,'body')-9
    doc.para(p[-1],M,y,left,'body')
    rx=M+left+26
    doc.image(ROOT/'deliverables/Rev_A5_D1/render_top.png',rx,top,right,130)
    ry=doc.para('Rev A.5 既有俯视图\n尺寸与孔形保持原值',rx,top-136,right,'small')-10
    ry=doc.table([['复核分层','本轮结论'],['需求落实','四个真实弧槽已建成'],['尺寸逻辑','原车更正尺寸链闭合'],['文件一致','未发现旧几何混入'],['原始证据','不新增实测或精度']],rx,ry,[80,right-80],font_size=8.2,pad=3.5)-8
    doc.para('基线提交\n7cc0be49b526862256cc803be74bb10cf35f9559',rx,ry,right,'tiny')

    # 2: all source-image evidence definitions.
    top = doc.new_page('原始素材 / 完整性与四个参考读数',
        '5 个测量文件 = 4 种独立摆位；同一画面的副本不增加测量次数。[M1，V1，P1-P4]')
    integrity = paragraphs(subsection(sec[2],'2.1'))
    y=doc.paras(integrity,M,top,CW,'body',7)-7
    s22=subsection(sec[2],'2.2')
    y=doc.table(first_table(s22),M,y,[143,78,284,CW-505],font_size=8.9,pad=6)-13
    doc.paras(paragraphs(s22),M,y,CW,'small',8)

    # 3 and 4: preserved originals plus unmeasured observation crops.
    photo_pages(doc,crops)

    # 5: reference images and limits, without deriving dimensions from pixels.
    top = doc.new_page('参考图 / 图上标注与本件数据分开使用',
        '参考图支持形态与来源追溯；当前参数使用用户更正与既定设计输入。[R1，R2，W1]')
    gap=28; lw=347; rw=CW-lw-gap; rx=M+lw+gap
    doc.image(ROOT/'materials/reference/image(1).webp',M,top,lw,340,panel=True)
    doc.para('R1 / materials/reference/image(1).webp\n保留原图标注；红色 80 不作为净孔尺寸。',M,top-350,lw,'small')
    doc.image(ROOT/'materials/reference/image(2).webp',rx,top,rw,157,panel=True)
    y=doc.para('R2 / materials/reference/image(2).webp',rx,top-164,rw,'tiny')-12
    y=doc.paras(paragraphs(subsection(sec[2],'2.3')),rx,y,rw,'body',12)-5
    doc.para('官方产品页：https://rsaudio.de/produkt/rs-neo-30c/\n访问日期：2026-12-14',rx,y,rw,'tiny')

    # 6: complete parameter evidence table, directly extracted from the MD.
    top=doc.new_page('当前参数 / 照片、用户报告与设计选择分开登记',
        '采用值保持不变。表中“依据性质”决定每一个数字能被怎样解释。[U1-U4，C1]')
    y=doc.table(first_table(sec[3]),M,top,[161,99,252,CW-512],font_size=8.7,pad=4.6)-13
    doc.paras(paragraphs(sec[3]),M,y,CW,'small',6)

    # 7: original-ear chain and current-slot end margins.
    top=doc.new_page('双耳尺寸链 / 原圆孔边距与当前槽边距',
        '原件报告值闭合；耳孔拉长后，最终端部净材料随之减少。[U1，C1]')
    lw=427; gap=30; rw=CW-lw-gap; rx=M+lw+gap
    s41=subsection(sec[4],'4.1'); p41=paragraphs(s41)
    y=doc.para('更正后的原车尺寸闭合',M,top,lw,'h2')-7
    y=doc.para(p41[0],M,y,lw,'body')-9
    y=doc.callout(p41[1],M,y,lw,51)-11
    y=doc.paras(p41[2:],M,y,lw,'body',9)-7
    y=doc.para('耳孔拉长后的最终边距',M,y,lw,'h2')-6
    s42=subsection(sec[4],'4.2')
    y=doc.table(first_table(s42),M,y,[72,98,85,lw-255],font_size=8.9,pad=6)-11
    doc.paras(paragraphs(s42),M,y,lw,'small',7)
    doc.image(ROOT/'deliverables/Rev_A5_D1/render_top.png',rx,top,rw,229,panel=True)
    ry=doc.para('88.7 是中央构造圆直径',rx,top-243,rw,'h2')-7
    ry=doc.paras(paragraphs(subsection(sec[4],'4.3')),rx,ry,rw,'body',12)
    doc.para('既有 A.5 俯视图；本页不按比例加工。',rx,ry-3,rw,'tiny')

    # 8: exact existing arc-slot detail and actual STEP check values.
    top=doc.new_page('弧形长孔 / 已核对实际 STEP 曲面',
        '保持原孔基准点；圆弧中心线的弧长中点与原孔中心重合。[G1，C2]')
    p5=paragraphs(sec[5])
    y=doc.para(p5[0],M,top,CW,'body')-12
    arc=PILImage.open(ROOT/'deliverables/Rev_A5_D1/M30C_Rev_A5_D1_ArcSlot_Detail.png').convert('RGB')
    # Crop the existing exact-geometry diagram only; no geometric redraw or estimation.
    arc.crop((0,170,1460,1255)).save(TMP/'a5_arc_detail_excerpt.png')
    lw=383; gap=23; rw=CW-lw-gap; rx=M+lw+gap
    doc.image(TMP/'a5_arc_detail_excerpt.png',M,y,lw,233)
    doc.para('既有 A.5 详图缩放摘录；原图 20:1 不适用于本页。',M,y-239,lw,'tiny')
    bottom=doc.table(first_table(sec[5]),rx,y,[132,rw-132],font_size=8.8,pad=4.5)
    text_top=min(y-263,bottom-12)
    doc.paras(p5[1:],M,text_top,CW,'small',8)

    # 9: conditional gap calculations; explicitly not new tolerances.
    top=doc.new_page('约 0.2 mm / 误差位置不同，影响也不同',
        '本页所有数值变化均为假设算例，不是本件实测误差、允收范围或建议加工公差。')
    s61=subsection(sec[6],'6.1'); p61=paragraphs(s61)
    lw=492; gap=28; rw=CW-lw-gap; rx=M+lw+gap
    y=doc.para(p61[0],M,top,lw,'body')-12
    y=doc.callout(p61[1],M,y,lw,48)-14
    y=doc.para(p61[2],M,y,lw,'body')-12
    y=doc.callout(p61[3],M,y,lw,48)-17
    y=doc.table(first_table(s61),M,y,[365,lw-365],font_size=9.2,pad=7)-15
    doc.para(p61[4],M,y,lw,'body')
    doc.para('同一个“0.2”\n对应不同几何作用',rx,top,rw,'big')
    yy=top-72
    for label,value,note in [
        ('直径变化','0.2 → 0.1','一个直径的 0.2 变化\n消耗单边余量 0.1。'),
        ('平面偏心','0.2 → 0.2','偏心 0.2 可以直接消耗\n最紧一侧余量 0.2。')]:
        yy=doc.para(label,rx,yy,rw,'h2')-8
        yy=doc.para(value,rx,yy,rw,'big')-10
        yy=doc.para(note,rx,yy,rw,'small')-33
    doc.callout('继续采用既有 ID76.5。\n用户接受估读量级，不改变照片证据，也不自动给全部尺寸附加 ±0.2 公差。',rx,yy+5,rw,93,ORANGE)

    # 10: adjustment is circumferential, not arbitrary planar freedom.
    top=doc.new_page('各延长 0.5 / 主要增加周向调整余量',
        '弧槽径向宽度仍为 3；沿圆弧延长不等于任意方向 ±0.5。[U4，G1]')
    p62=paragraphs(subsection(sec[6],'6.2'))
    lw=474; gap=30; rw=CW-lw-gap; rx=M+lw+gap
    y=doc.paras(p62[:2],M,top,lw,'body',14)
    y=doc.callout(p62[2],M,y,lw,48)-15
    y=doc.paras(p62[3:],M,y,lw,'body',14)
    direction_diagram(doc,rx,top,rw,235)
    ry=doc.para('方向是关键',rx,top-254,rw,'h2')-8
    ry=doc.paras([
        '孔位绕圆心转动：主要对应周向分量。',
        '分度直径改变：直接产生径向分量。',
        'X/Y 平移：在四个槽位置分别分解，不能由一个方向的延长全部吸收。',
    ],rx,ry,rw,'small',12)
    doc.para('螺杆 2.8 / 3.0 的算例只解释间隙方向，不是选型建议。',M,y-5,lw,'small')

    # 11: complete machine-checked output evidence from current report.
    top=doc.new_page('数字文件核对 / 原字节与模型数据保持一致',
        '本轮新执行的是来源审查、实际 STEP 读取和文件数据比对。[V1，G1]')
    s71=subsection(sec[7],'7.1')
    y=doc.table(first_table(s71),M,top,[183,CW-183],font_size=9.2,pad=7)-16
    doc.paras(paragraphs(s71),M,y,CW,'body',7)

    # 12: documentary changes, current use, and complete source identifiers.
    top=doc.new_page('使用结论 / 文档修正与来源索引',
        '现行设计继续采用 Rev A.5 / D1；本报告作为数据来源和设计取值的解释附件。')
    lw=386; gap=28; rw=CW-lw-gap; rx=M+lw+gap
    y=doc.para('本轮说明修正',M,top,lw,'h2')-6
    s72=subsection(sec[7],'7.2')
    for n,item in enumerate(list_items(s72),1):
        y=doc.para(f'{n}. {item}',M,y,lw,'small')-8
    y=doc.paras(paragraphs(s72),M,y,lw,'small',8)-4
    y=doc.para('后续使用',M,y,lw,'h2')-7
    y=doc.paras(paragraphs(sec[8]),M,y,lw,'small',9)
    ry=doc.para('来源代码与文件',rx,top,rw,'h2')-7
    refs=[
        ('P1 / P2 / P3 / P4','materials/measurements/\n1000013756.jpg / 1000013757.jpg\n1000013758.jpg / 1000013781.jpg'),
        ('P2b','同一外径照片的长文件名 JPEG 副本'),
        ('R1 / R2','materials/reference/image(1).webp\nmaterials/reference/image(2).webp'),
        ('U1 / U2','2026-12-12-preliminary.md；当前参数'),
        ('U3','2026-12-13-continue-with-existing-data.md'),
        ('U4','2026-12-13-arc-slot-revision.md'),
        ('M1 / H1','materials/manifest.json；12-13 历史深度复核'),
        ('C1 / C2','A.5 parameters.json；实际交付 STP'),
        ('V1 / G1','trace_artifact_checks.json；geometry_checks.json'),
        ('W1','https://rsaudio.de/produkt/rs-neo-30c/\n访问 2026-12-14'),
    ]
    ry=doc.table([['代码','来源'],*refs],rx,ry,[79,rw-79],font_size=7.9,pad=3.5)-10
    doc.para('完整链接及逐项映射：同目录 source_audit.md、evidence_matrix.csv。\n原照和 A.5 交付文件均保持原字节。',rx,ry,rw,'tiny')
    doc.finish()
    (TMP/'source_md_sha256.txt').write_text(source_hash+'\n',encoding='utf-8')
    return PDF


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--font', type=Path, default=DEFAULT_FONT)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args()
    print(build_preview(args.font) if args.preview else build_final(args.font))


if __name__ == '__main__':
    main()
