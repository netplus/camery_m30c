#!/usr/bin/env python3
"""Build the Rev_A5_D1 Chinese dimensioned drawing set.

Input: the delivery parameter snapshot and CAD-generated metrics/render.
Output: one A4 landscape PDF, with native vector dimension drawings.
Run after build_delivery_cad_a5.py. Pass --font to a Chinese TrueType font,
or set M30C_CJK_FONT to that font path. Requires reportlab, Pillow, and PyMuPDF (fitz).
"""
from pathlib import Path
import argparse, json, math, os
import fitz
from PIL import Image as PILImage, ImageChops
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'deliverables/Rev_A5_D1'
TMP=ROOT/'tmp/delivery-pdf-a5'
W,H=landscape(A4)
NAVY=colors.HexColor('#193447')
TEAL=colors.HexColor('#007F88')
LIGHT=colors.HexColor('#E9F1F5')
GREY=colors.HexColor('#647989')
LINE=colors.HexColor('#B9CAD4')
ORANGE=colors.HexColor('#9F4F20')
BLACK=colors.HexColor('#202E38')

def speaker_slot_path(c):
    """H1 arcuate capsule; exact circle-arc construction in model mm.

    Sweep a radius-1.5 disk along R41.25, from -0.5 to +0.5 mm
    centerline arc length about the original hole datum.
    """
    r=41.25;half_width=1.5;delta=.5/r;ang=math.degrees(delta)
    ro=r+half_width;rn=r-half_width
    xe=r*math.cos(delta);ye=r*math.sin(delta)
    path=c.beginPath();path.moveTo(ro*math.cos(delta),-ro*math.sin(delta))
    path.arcTo(-ro,-ro,ro,ro,-ang,2*ang)
    path.arcTo(xe-half_width,ye-half_width,xe+half_width,ye+half_width,ang,180)
    path.arcTo(-rn,-rn,rn,rn,ang,-2*ang)
    path.arcTo(xe-half_width,-ye-half_width,xe+half_width,-ye+half_width,180-ang,180)
    path.close()
    return path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--font',type=Path,default=Path(os.environ.get('M30C_CJK_FONT',str(ROOT.parent/'m30c_project/tmp/CJK.ttf'))),help='Chinese TrueType font (or set M30C_CJK_FONT)');args=ap.parse_args()
    if not args.font.is_file():ap.error('A Chinese TrueType font is required; use --font /path/to/CJK.ttf or set M30C_CJK_FONT.')
    OUT.mkdir(parents=True,exist_ok=True);TMP.mkdir(parents=True,exist_ok=True)
    raw=json.loads((OUT/'parameters.json').read_text())
    p=raw.get('trial',raw.get('parameters',raw))
    metrics=json.loads((OUT/'model_metrics.json').read_text())
    # Fail before drawing if the common CAD inputs differ from this drawing set.
    expected={'ring_outer_diameter_mm':88.7,'ring_inner_diameter_mm':76.5,
      'pcd_x_mm':82.5,'pcd_y_mm':82.5,'speaker_slot_width_mm':3,'speaker_slot_centerline_extension_each_side_mm':0.5,
      'ear_center_span_mm':104,'ear_tip_radius_mm':10,'overall_length_mm':124,
      'slot_A_length_mm':10,'slot_A_width_mm':8,'slot_B_length_mm':9,'slot_B_width_mm':7}
    for key,v in expected.items():assert abs(p[key]-v)<1e-9,(key,p.get(key))
    assert metrics['shape_valid'] and metrics['step']['roundtrip_valid']
    assert p['speaker_opening_type']=='arc_slot'
    assert abs(raw['user_decisions']['plate_thickness_mm']-3)<1e-9
    pdfmetrics.registerFont(TTFont('CJK',str(args.font)))
    pdfmetrics.registerFontFamily('CJK',normal='CJK',bold='CJK',italic='CJK',boldItalic='CJK')
    out=OUT/'M30C_Rev_A5_D1_Drawings.pdf'
    c=canvas.Canvas(str(out),pagesize=(W,H),pageCompression=1)
    c.setTitle('M30C 双耳转接圈 | Rev A.5 · D1 | 尺寸图册')
    c.setAuthor('M30C adapter project')
    R=44.35;ri=38.25;er=10.;d=52.;t=3.;a=(R-er)/d;b=math.sqrt(1-a*a)
    alpha=math.degrees(math.acos(a));px=R*a;py=R*b;qx=d+er*a;qy=er*b
    def text(x,y,s,size=10,color=NAVY,align='left',font='CJK'):
        c.setFillColor(color);c.setFont(font,size)
        getattr(c,{'left':'drawString','center':'drawCentredString','right':'drawRightString'}[align])(x,y,s)
    def para(x,top,width,s,size=10.2,leading=15,color=NAVY):
        st=ParagraphStyle('p',fontName='CJK',fontSize=size,leading=leading,textColor=color,wordWrap='CJK')
        item=Paragraph(s,st);ww,hh=item.wrap(width,1000)
        item.drawOn(c,x,top-hh);return top-hh
    def table(x,top,rows,widths,font=9.2,row_height=None):
        st=ParagraphStyle('cell',fontName='CJK',fontSize=font,leading=font+3,wordWrap='CJK',textColor=NAVY)
        hd=ParagraphStyle('head',parent=st,textColor=colors.white)
        data=[[Paragraph(str(v),hd if i==0 else st) for v in row] for i,row in enumerate(rows)]
        tb=Table(data,colWidths=widths,rowHeights=row_height,hAlign='LEFT')
        tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,LIGHT]),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,0),(-1,-1),.35,LINE)]))
        tw,th=tb.wrap(1000,1000);tb.drawOn(c,x,top-th);return top-th
    def frame(n,title,subtitle='尺寸单位 mm | 工作版 | 按现有数据生成'):
        c.setFillColor(colors.white);c.rect(0,0,W,H,fill=1,stroke=0)
        c.setStrokeColor(LINE);c.setLineWidth(.5);c.rect(20,47,W-40,H-67,stroke=1,fill=0)
        text(34,H-47,title,21);text(35,H-66,subtitle,9,GREY)
        c.setStrokeColor(LINE);c.line(20,49,W-20,49)
        text(31,31,'M30C 双耳转接圈',9);text(214,31,'几何 Rev A.5  /  交付 D1',9)
        text(421,31,'铝合金 · t = 3（暂定）',9)
        text(W-33,31,f'{n:02d} / 08   ·   2026-12-13',9,align='right')
    def arrow(x,y,angle,size=4,color=TEAL):
        c.saveState();c.translate(x,y);c.rotate(angle);c.setFillColor(color)
        path=c.beginPath();path.moveTo(0,0);path.lineTo(size,size*.35);path.lineTo(size,-size*.35);path.close();c.drawPath(path,fill=1,stroke=0);c.restoreState()
    def dim_h(x1,x2,y,base1,base2,label,fs=10,outside=False):
        c.setStrokeColor(TEAL);c.setLineWidth(.55);c.setDash()
        for xx,base in [(x1,base1),(x2,base2)]:c.line(xx,base,xx,y+(3 if y>base else -3))
        c.line(x1,y,x2,y)
        arrow(x1,y,0 if not outside else 180);arrow(x2,y,180 if not outside else 0)
        text((x1+x2)/2,y+5,label,fs,TEAL,'center')
    def dim_v(y1,y2,x,base1,base2,label,fs=10):
        c.setStrokeColor(TEAL);c.setLineWidth(.55);c.setDash()
        for yy,base in [(y1,base1),(y2,base2)]:c.line(base,yy,x+(3 if x>base else -3),yy)
        c.line(x,y1,x,y2);arrow(x,y1,90);arrow(x,y2,-90)
        c.saveState();c.translate(x+11,(y1+y2)/2);c.rotate(90);text(0,0,label,fs,TEAL,'center');c.restoreState()
    def leader(points,label,x,y,fs=10,color=TEAL):
        c.setStrokeColor(color);c.setLineWidth(.65);c.setDash()
        for A,B in zip(points,points[1:]):c.line(*A,*B)
        A,B=points[0],points[1];ang=math.degrees(math.atan2(B[1]-A[1],B[0]-A[0]));arrow(A[0],A[1],ang,color=color)
        text(x,y,label,fs,color)
    def plan(cx,cy,S=mm,fill=LIGHT,labels=False,centers=True,mirror=False,basecircle=False,clip=None):
        c.saveState()
        if clip:
            pp=c.beginPath();pp.rect(*clip);c.clipPath(pp,stroke=0)
        c.translate(cx,cy);c.scale(-S if mirror else S,S)
        c.setLineWidth(.24/S*mm);c.setStrokeColor(BLACK)
        if fill is not None:c.setFillColor(fill)
        path=c.beginPath();path.moveTo(px,py)
        path.arcTo(-R,-R,R,R,alpha,180-2*alpha)
        path.lineTo(-qx,qy);path.arcTo(-d-er,-er,-d+er,er,180-alpha,2*alpha)
        path.lineTo(-px,-py);path.arcTo(-R,-R,R,R,180+alpha,180-2*alpha)
        path.lineTo(qx,-qy);path.arcTo(d-er,-er,d+er,er,-alpha,2*alpha)
        path.close();c.drawPath(path,fill=1 if fill is not None else 0,stroke=1)
        c.setFillColor(colors.white);c.circle(0,0,ri,stroke=1,fill=1)
        for theta in [0,90,180,270]:
            c.saveState();c.rotate(theta);c.drawPath(speaker_slot_path(c),fill=1,stroke=1);c.restoreState()
        c.roundRect(-57,-4,10,8,4,fill=1,stroke=1);c.roundRect(47.5,-3.5,9,7,3.5,fill=1,stroke=1)
        if basecircle:
            c.setStrokeColor(LINE);c.setLineWidth(.4/S);c.setDash(2/S,2/S);c.circle(0,0,R,fill=0,stroke=1)
        if centers:
            c.setStrokeColor(GREY);c.setLineWidth(.45/S);c.setDash([5/S,2/S,1/S,2/S])
            c.line(-67,0,67,0);c.line(0,-48,0,48)
            for x,y in [(41.25,0),(0,41.25),(-41.25,0),(0,-41.25),(-52,0),(52,0)]:
                c.line(x-2.3,y,x+2.3,y);c.line(x,y-2.3,x,y+2.3)
        c.restoreState()
        if labels:
            positions=[('H1',41.25,0,8,11),('H2',0,41.25,8,0),('H3',-41.25,0,-10,11),('H4',0,-41.25,8,-4),('E-A',-52,0,-9,-19),('E-B',52,0,-9,-19)]
            for name,x,y,dx,dy in positions:
                sx=cx+(-x if mirror else x)*S
                text(sx+dx,cy+y*S+dy,name,8.4,GREY)
    def fit_image(path,x,y,w,h,trim=False):
        im=PILImage.open(path).convert('RGB')
        if trim:
            mask=ImageChops.difference(im,PILImage.new('RGB',im.size,'white')).convert('L').point(lambda z:255 if z>18 else 0)
            box=mask.getbbox()
            if box:
                pad=25;box=(max(0,box[0]-pad),max(0,box[1]-pad),min(im.width,box[2]+pad),min(im.height,box[3]+pad));im=im.crop(box)
        temp=TMP/(path.stem+'_pdf.jpg');im.save(temp,quality=94,subsampling=0)
        k=min(w/im.width,h/im.height);iw=im.width*k;ih=im.height*k
        c.drawImage(str(temp),x+(w-iw)/2,y+(h-ih)/2,iw,ih)
    def axis(x,y,S=30,mirror=False):
        c.setStrokeColor(GREY);c.setLineWidth(.65);c.setDash()
        dx=-S if mirror else S;c.line(x,y,x+dx,y);arrow(x+dx,y,180 if dx>0 else 0,color=GREY)
        c.line(x,y,x,y+S);arrow(x,y+S,-90,color=GREY)
        text(x+dx+(4 if dx>0 else -19),y-3,'+X',8,GREY);text(x-9,y+S+6,'+Y',8,GREY)
    # 01: product and full working input summary.
    frame(1,'M30C 双耳转接圈 · 尺寸与三维交付图册','九代凯美瑞仪表台安装接口 | Rev A.5 / D1 | 2026-12-13')
    text(39,490,'一体式铝合金平板',15,TEAL)
    fit_image(OUT/'render_isometric.png',34,210,487,260,trim=True)
    text(275,195,'等轴外观 · 与 STP 实体同源',9,GREY,'center')
    para(41,167,470,'圆环在上，M30C 在下；四个喇叭弧槽与两个耳槽组成六处安装接口。A/B 表示孔宽标签，图示 A 在左，不指定车辆实际左右安装方向。',11,17)
    table(545,486,[['工作参数','名义值 / mm'],['主体外圆 / 中央内孔','Ø88.7 / Ø76.5'],['整体长 × 最大宽 × 厚','124 × 88.7 × 3'],['两耳槽中心距','104'],['X / Y 弧槽基准点距','82.5 / 82.5'],['喇叭连接槽','4 × 弧槽，宽3'],['沿分布圆单侧延长','弧长0.5（每侧）'],['A 侧耳槽（总长×宽）','10 × 8'],['B 侧耳槽（总长×宽）','9 × 7'],['耳端圆弧 / 直肩','R10 / 相切直线']], [143,111],9.4)
    para(546,170,254,'材料：铝合金；牌号、状态与表面处理未额外指定。厚度沿用 3 mm 工作值。',9.4,14,GREY)
    para(41,100,756,'本套材料按现有数据生成，用于 CAD 交换、尺寸沟通和模型查看；约 0.2 mm 为用户接受的估读偏差量级，没有自动写成统一加工公差。',9.5,14,GREY)
    c.showPage()
    # 02: dimensioned plan. All placement is native vector drawing.
    frame(2,'01  主尺寸俯视图','观察方向：由 +Z 向下看 | 视图比例 1.15:1 | 尺寸单位 mm')
    S=1.15*mm;cx,cy=316,303
    plan(cx,cy,S,labels=True,basecircle=True)
    dim_h(cx-62*S,cx+62*S,490,cy,cy,'124',11)
    dim_h(cx-52*S,cx+52*S,465,cy,cy,'104（两耳槽中心距）',9.5)
    dim_h(cx-41.25*S,cx+41.25*S,126,cy,cy,'82.5（H3-H1基准点）',10)
    dim_v(cy-R*S,cy+R*S,562,cx,cx,'主体外圆 Ø88.7',10)
    # Diameter annotation through the inner aperture; no unit inferred from image pixels.
    an=math.radians(35);dx=ri*S*math.cos(an);dy=ri*S*math.sin(an)
    c.setStrokeColor(TEAL);c.setLineWidth(.55);c.line(cx-dx,cy-dy,cx+dx,cy+dy)
    arrow(cx-dx,cy-dy,35);arrow(cx+dx,cy+dy,215)
    c.saveState();c.translate(cx,cy);c.rotate(35);c.setFillColor(colors.white);c.rect(-37,1,74,16,fill=1,stroke=0);text(0,5,'Ø76.5',12,TEAL,'center');c.restoreState()
    text(cx+8,cy-13,'O',9,GREY)
    axis(91,188,S=28)
    table(617,478,[['标注','说明'],['H1 / H3','X轴基准点距82.5'],['H2 / H4','Y轴基准点距82.5'],['四个弧槽','宽3；单侧弧长0.5'],['E-A / E-B','沿 X 拉长的闭合槽'],['同一直线','E-A、H3、O、H1、E-B'],['厚度','3；详见定向视图'],['贯通方向','六处均沿 Z']], [62,129],9.2)
    para(617,234,189,'外圆 Ø88.7 是中央主体的构造圆直径。双耳延伸使整件总长达到124。虚线圆用于说明构造关系。',9.3,14,GREY)
    para(617,152,189,'O为中央圆心；H1—H4为弧长中点，每90°布置。分布圆R41.25，弧槽详见下一页。',9.3,14,GREY)
    text(34,77,'A/B 布置沿用本轮模型方向；所有尺寸均为当前工作名义值。',9,GREY)
    c.showPage()
    # 03: one true-scale arcuate slot, with the old circular opening as reference.
    frame(3,'02  四个喇叭弧槽 · 单槽变更放大图','Rev A.5 | 原Ø3孔沿R41.25分布圆向两侧各延长弧长0.5 | 图中旧圆只作参考')
    text(52,490,'H1局部 · 20:1',12,TEAL)
    cx0=318;cy0=318;S=20*mm;r0=41.25;delta=.5/r0;deg=math.degrees(delta)
    c.saveState();c.translate(cx0-r0*S,cy0);c.scale(S,S)
    c.setFillColor(colors.HexColor('#D4ECEE'));c.setStrokeColor(TEAL);c.setLineWidth(1.25/S)
    c.drawPath(speaker_slot_path(c),stroke=1,fill=1)
    c.setFillColor(colors.white);c.setStrokeColor(ORANGE);c.setLineWidth(.9/S);c.setDash(5/S,3/S)
    c.circle(r0,0,1.5,fill=1,stroke=1)
    c.setStrokeColor(GREY);c.setLineWidth(.65/S);c.setDash([5/S,2/S,1/S,2/S])
    c.arc(-r0,-r0,r0,r0,-3,6)
    c.line(r0-1.75,0,r0+1.75,0)
    c.setDash();c.setFillColor(ORANGE);c.circle(r0,0,2.5/S,stroke=0,fill=1)
    for sign in [-1,1]:
        c.setFillColor(TEAL);c.circle(r0*math.cos(delta),sign*r0*math.sin(delta),2/S,stroke=0,fill=1)
    c.restoreState()
    # Arc dimensions: extension rays identify the centerline endpoints. Values
    # are arc length on R41.25, not arc length of the offset dimension line.
    rd=r0+2.2;origin_x=cx0-r0*S
    def arcpt(radius,angle):return (origin_x+radius*S*math.cos(angle),cy0+radius*S*math.sin(angle))
    c.setStrokeColor(TEAL);c.setLineWidth(.65);c.setDash()
    for aa in [-delta,0,delta]:
        A=arcpt(r0,aa);B=arcpt(rd+.10,aa);c.line(*A,*B)
    c.arc(origin_x-rd*S,cy0-rd*S,origin_x+rd*S,cy0+rd*S,-deg,2*deg)
    for aa,direction in [(-delta,90-deg),(0,-90),(0,90),(delta,-90+deg)]:
        A=arcpt(rd,aa);arrow(*A,direction,size=3.5)
    text(461,cy0+14,'0.5 弧长',10,TEAL);text(461,cy0-20,'0.5 弧长',10,TEAL)
    text(415,cy0-60,'沿R41.25计',9.2,GREY)
    dim_h(cx0-1.5*S,cx0+1.5*S,174,cy0,cy0,'槽宽 3（径向）',10.5)
    old=(cx0-1.5*S/math.sqrt(2),cy0+1.5*S/math.sqrt(2))
    leader([old,(164,426),(80,426)],'旧 Ø3 参考圆（虚线）',80,433,10,ORANGE)
    leader([(cx0,cy0),(178,294),(64,294)],'原基准点 H1 / 弧长中点',64,300,10,ORANGE)
    cap=(origin_x+r0*S*math.cos(delta)+1.5*S*math.cos(math.radians(60)),cy0+r0*S*math.sin(delta)+1.5*S*math.sin(math.radians(60)))
    leader([cap,(450,463)],'端圆 R1.5',452,468,10)
    ref=arcpt(r0,math.radians(2.8))
    leader([ref,(314,460)],'参考分布圆 R41.25',250,474,9.5,GREY)
    table(544,489,[['四槽统一定义','数值 / mm'],['基准分布圆','R41.25'],['每侧中心线弧长','0.5'],['中心线总弧长','1.0'],['等宽 / 端圆','3 / R1.5'],['内 / 外边界圆弧','R39.75 / R42.75'],['单侧角半幅','0.694494297°'],['原基准点角度','0° / 90° / 180° / 270°']], [125,141],9.2)
    para(546,245,261,'H1—H4坐标仍是原孔中心，现定义为每个槽的弧长中点。其余三个槽由H1绕O旋转90°、180°、270°得到。',10,15)
    para(546,172,261,'弧槽提供周向调整余量；径向间隙仍由3 mm槽宽与实际螺杆直径的配合决定。',10,15,TEAL)
    para(53,126,465,'浅蓝区域为相对旧圆增加的开口。图形保持真实曲率；轮廓按圆弧弧长与等宽构造，约4 mm只表示切向外廓量级，不将其替换为直槽4×3。',9.5,14,GREY)
    text(53,76,'原Ø3虚线不属于最终轮廓；四个弧槽均沿Z贯通3 mm板厚。',9,GREY)
    c.showPage()
    # 03: local slots and complete six-feature coordinate table.
    frame(4,'03  耳槽细节与六个安装位坐标','局部槽图比例 3:1 | 槽长标注包括两端半圆 | 原点 O=(0,0,0)，位于圈底中心')
    S=3*mm
    for side,cx0,L,w,lab,ear in [('A',218,10,8,'E-A',-52),('B',620,9,7,'E-B',52)]:
        cy0=358;box=(cx0-161,245,322,232)
        c.setStrokeColor(LINE);c.setLineWidth(.45);c.rect(*box,fill=0,stroke=1)
        plan(cx0-ear*S,cy0,S,fill=LIGHT,centers=True,clip=box)
        text(cx0-151,462,f'{lab} · {L} × {w} 贯通槽',12,TEAL)
        dim_h(cx0-L*S/2,cx0+L*S/2,418,cy0+2,cy0+2,f'{L} 总长',10)
        dim_v(cy0-w*S/2,cy0+w*S/2,cx0+(60 if side=='A' else 82),cx0+(L-w)*S/2,cx0+(L-w)*S/2,str(w),10)
        cap_point=(cx0-(L-w)*S/2-w*S/(2*math.sqrt(2)),cy0-w*S/(2*math.sqrt(2)))
        cap_label_x=cx0-(135 if side=='A' else 105)
        leader([cap_point,(cx0-70,cy0-68),(cap_label_x,cy0-68)],f'端弧 R{w/2:g}',cap_label_x,cy0-63,9)
        text(cx0+5,267,f'端圆 R10 · 槽中心 X={ear:+g}',9,GREY,'center')
    rows=[['安装位','基准点 X','基准点 Y','形状 / 尺寸','Z 范围'],['H1','+41.25','0','弧槽；宽3；单侧弧长0.5','0 至 3'],['H2','0','+41.25','弧槽；宽3；单侧弧长0.5','0 至 3'],['H3','-41.25','0','弧槽；宽3；单侧弧长0.5','0 至 3'],['H4','0','-41.25','弧槽；宽3；单侧弧长0.5','0 至 3'],['E-A','-52.00','0','10×8；端弧R4','0 至 3'],['E-B','+52.00','0','9×7；端弧R3.5','0 至 3']]
    table(62,227,rows,[96,100,100,225,145],8.7,row_height=19)
    text(62,76,'H1—H4坐标为弧长中点；E-A/E-B坐标为耳槽中心。六处均沿Z贯通。',8.8,GREY)
    c.showPage()
    # 04: bottom view, directed side views, exact section, abstract installation relation.
    frame(5,'04  定向视图、剖面与装配关系','各图独立标明观察方向，不按同一投影排列解释 | 关系示意不表达喇叭/支座的真实外廓')
    plan(228,369,.8*mm,labels=True,mirror=True)
    text(228,488,'底视：由 -Z 向上看，+Y 保持向上',11,TEAL,'center');axis(75,280,23,mirror=True)
    text(229,250,'从底面观察时，E-A显示在右侧',9,GREY,'center')
    S=.8*mm;cx0=626
    for base,width,title0 in [(440,124,'正视：沿 -Y 看，X-Z 平面'),(359,88.7,'右视：沿 -X 看，Y-Z 平面')]:
        x0=cx0-width*S/2;c.setStrokeColor(BLACK);c.setFillColor(LIGHT);c.setLineWidth(.8);c.rect(x0,base,width*S,3*S,fill=1,stroke=1)
        text(cx0,base+29,title0,10,TEAL,'center')
        dim_h(x0,x0+width*S,base-23,base,base,f'{width:g}',9)
        c.setStrokeColor(TEAL);c.line(x0+width*S+8,base,x0+width*S+25,base);c.line(x0+width*S+8,base+3*S,x0+width*S+25,base+3*S)
        c.line(x0+width*S+18,base-8,x0+width*S+18,base+3*S+8)
        arrow(x0+width*S+18,base,-90);arrow(x0+width*S+18,base+3*S,90)
        text(x0+width*S+26,base+1,'3',9,TEAL)
    para(464,287,330,'以上三视图比例0.8:1。Z=0为圈底，Z=3为圈顶；上下表面平行，按均匀3 mm平板建模。',9.6,14,GREY)
    text(41,220,'A-A：沿 X 轴的剖面及连接关系（剖面 1.5:1）',12,TEAL)
    S=1.5*mm;cx0=420;z0=168
    intervals=[(-62,-57),(-47,-42.75),(-39.75,-38.25),(38.25,39.75),(42.75,47.5),(56.5,62)]
    for lo,hi in intervals:
        xx=cx0+lo*S;ww=(hi-lo)*S;c.setFillColor(LIGHT);c.setStrokeColor(BLACK);c.setLineWidth(.7);c.rect(xx,z0,ww,3*S,fill=1,stroke=1)
        c.saveState();pp=c.beginPath();pp.rect(xx,z0,ww,3*S);c.clipPath(pp,stroke=0);c.setStrokeColor(GREY);c.setLineWidth(.3)
        for k in range(-5,int(ww+30),5):c.line(xx+k,z0,xx+k+3*S,z0+3*S)
        c.restoreState()
    text(cx0,z0+26,'沿 X 轴剖切：通过内孔、H1/H3弧长中点及两耳槽',9,NAVY,'center')
    # Symbolic contact blocks: no dimensions or fictional solid geometry.
    for xx,kind in [(-52,'原车支座'),(-41.25,'M30C法兰'),(41.25,'M30C法兰'),(52,'原车支座')]:
        x=cx0+xx*S;c.setDash(3,2);c.setStrokeColor(GREY);c.setLineWidth(.55);c.line(x,z0+22,x,104)
        c.setFillColor(colors.white);c.rect(x-16,100,32,14,fill=1,stroke=1);c.setDash()
    text(cx0-52*S-17,84,'原车支座',8.4,GREY,'center');text(cx0-41.25*S+12,121,'M30C法兰',8.4,GREY,'center')
    text(cx0+52*S+17,84,'原车支座',8.4,GREY,'center');text(cx0+41.25*S-12,121,'M30C法兰',8.4,GREY,'center')
    c.setStrokeColor(TEAL);c.line(63,124,63,178);arrow(63,178,-90);text(52,186,'+Z',9,TEAL)
    text(420,78,'虚线为连接轴线；下方方框仅示连接对象和上下关系，间隔不代表装配尺寸。',8.7,GREY,'center')
    c.showPage()
    # 05: exact shoulder construction and derived tangent coordinates.
    frame(6,'05  外轮廓构造与相切坐标','四条直肩为中央外圆与左右端圆的外公切线 | 坐标为名义几何派生值，非新增实测精度')
    S=3.5;cx0=275;cy0=306
    plan(cx0,cy0,S,fill=LIGHT,centers=True,basecircle=True)
    P=(cx0+px*S,cy0+py*S);Q=(cx0+qx*S,cy0+qy*S)
    for pos,name,off in [(P,'P1',(4,13)),(Q,'Q1',(-3,13))]:
        c.setFillColor(ORANGE);c.circle(*pos,2.6,fill=1,stroke=0);text(pos[0]+off[0],pos[1]+off[1],name,10,ORANGE)
    c.setStrokeColor(ORANGE);c.setDash(3,2);c.setLineWidth(.6);c.line(cx0,cy0,*P);c.line(cx0+52*S,cy0,*Q);c.setDash()
    leader([(cx0+R*S*math.cos(math.radians(110)),cy0+R*S*math.sin(math.radians(110))),(83,459),(53,459)],'中央构造圆 R44.35',43,466,9.5)
    leader([(cx0+62*S,cy0),(516,272),(535,272)],'R10',508,255,9.5)
    para(58,113,490,'中央圆与两耳端圆取凸包，保留圆弧并以四条相切直线连接。全厚度方向按同一闭合轮廓拉伸3 mm；由两个端圆的最外点得到总长124。',10,15,GREY)
    table(565,476,[['构造对象','定义 / mm'],['中央外圆','O=(0,0)，R=44.35'],['中央内孔','O=(0,0)，R=38.25'],['左 / 右耳端圆','(-52,0) / (+52,0)，R=10'],['右上主体切点 P1',f'({px:.5f}, {py:.5f})'],['右上耳端切点 Q1',f'({qx:.5f}, {qy:.5f})'],['其余三组切点','分别对 X / Y 轴镜像'],['直肩构造','连接对应 P 与 Q']], [125,119],9.0)
    y=231
    y=para(566,y,239,'派生公式：',10.8,16,TEAL)
    for s in ['a=(44.35-10)/52','b=√(1-a²)','P=(44.35a, 44.35b)','Q=(52+10a, 10b)']:
        text(568,y-17,s,10,NAVY);y-=25
    para(566,100,239,'切点坐标显示保留5位小数；构造关系与STP解析圆弧优先。',8.5,12,GREY)
    c.showPage()
    # 06: true 1:1 outline and calibration bar. Do not scale in the PDF viewer.
    frame(7,'06  1:1 外形对照页','A4横向 | 打印选择“实际大小 / 100%” | 关闭“适合页面” | 以下图形为原生物理比例')
    plan(420,321,mm,fill=None,labels=False,centers=True)
    text(420,468,'俯视 · 1:1',12,TEAL,'center')
    # Labels remain outside the traceable outline.
    text(420,177,'外形对照使用；不从纸张反推未标加工尺寸。',9,GREY,'center')
    x=420-25*mm;y=124;c.setStrokeColor(BLACK);c.setLineWidth(1);c.line(x,y,x+50*mm,y)
    c.line(x,y-7,x,y+7);c.line(x+50*mm,y-7,x+50*mm,y+7)
    for k in range(5,50,5):c.line(x+k*mm,y-3,x+k*mm,y+3)
    text(420,103,'50 mm 打印比例校验线',10,NAVY,'center')
    para(42,421,171,'使用说明',12,18,TEAL)
    para(42,394,171,'本页轮廓、内孔、四弧槽和两耳槽按1:1输出。打印后先用尺核对50 mm校验线，再用于外形对照。不要选择缩放填满纸张。',10,16)
    para(639,421,158,'方向标识',12,18,TEAL)
    para(639,394,158,'从出声侧俯视，A槽在左、B槽在右。A为10×8，B为9×7。实际车辆安装方向以所选装配方向为准。',10,16)
    axis(700,270,32)
    text(34,77,'校验线长度由PDF坐标直接生成；打印机与阅读器缩放会改变纸面尺寸。',9,GREY)
    c.showPage()
    # 07: handoff scope, computational checks, and editable source provenance.
    frame(8,'07  文件使用与模型校核摘要','同一参数源生成 PDF、STP 与 WebGL | 工作版交付 D1')
    table(39,489,[['文件','用途'],['M30C_Adapter_Rev_A5_D1.stp','解析三维实体；单位mm；用于CAD导入、编辑和尺寸沟通'],['M30C_Rev_A5_D1_Drawings.pdf','本图册；尺寸、孔位、构造、投影及1:1对照页'],['M30C_Rev_A5_D1_WebGL.html','浏览器查看同源网格；旋转、缩放、尺寸与剖切演示'],['M30C_Rev_A5_D1_ArcSlot_Detail.svg / .png','单个弧槽的变更放大图；旧Ø3圆仅为参考'],['parameters.json / model_metrics.json','本包参数快照和计算校核结果']], [265,496],9.3)
    text(40,315,'本次已经完成的数字校核',13,TEAL)
    table(40,295,[['校核项','结果'],['闭合实体 / 几何有效性','1个实体；有效'],['包围尺寸 X × Y × Z','124 × 88.7 × 3 mm'],['净截面积',f"{metrics['plate_net_area_mm2']:.3f} mm²"],['实体体积',f"{metrics['volume_mm3']:.3f} mm³"],['通孔拓扑','中央1个开口 + 6个独立安装孔/槽'],['STP重新导入','有效单实体；尺寸与体积一致']], [175,199],9.4)
    text(442,315,'本版表达的设计范围',13,TEAL)
    y=289
    for s in ['模型只包含转接圈实体，不包含未取得尺寸的M30C喇叭、车辆支座及紧固件实体。',
              '四个喇叭弧槽及两耳槽按贯通形式表达；未加入螺纹、沉头、倒角或表面处理几何。',
              '材料类别为铝合金，牌号/状态和制造公差未在本次额外指定。约0.2 mm估读量级不等于通用加工公差。',
              '按用户决定沿用现有数据，并将四个原Ø3孔改为单侧弧长延长0.5的弧槽。上述计算结果反映文件几何一致性。']:
        y=para(444,y,354,s,9.6,14.5)-8
    para(40,100,758,'来源：本包 parameters.json；主工程 cad/fit-parameters.json；2026-12-13弧槽变更记录 arc-slot-revision.md。实体构造源：tools/build_delivery_cad_a5.py；图册构造源：tools/build_delivery_pdf_a5.py。',8.6,12.5,GREY)
    c.showPage();c.save()
    # Standalone vector/raster detail, rendered from the same drawing page.
    # Text-as-path SVG keeps Chinese typography portable without bundling fonts.
    doc=fitz.open(out);detail=fitz.open();clip=fitz.Rect(27,22,816,527)
    page=detail.new_page(width=clip.width,height=clip.height)
    page.show_pdf_page(page.rect,doc,2,clip=clip)
    (OUT/'M30C_Rev_A5_D1_ArcSlot_Detail.svg').write_text(page.get_svg_image(text_as_path=True))
    page.get_pixmap(matrix=fitz.Matrix(3,3),alpha=False).save(OUT/'M30C_Rev_A5_D1_ArcSlot_Detail.png')
    detail.close();doc.close()
    print(out)

if __name__=='__main__':main()
