#!/usr/bin/env python3
"""Build the review PDF from preserved source photos. No manufacturing export.

Requires reportlab, matplotlib, Pillow and an installed Chinese TrueType font.
Run: python tools/build_review_report_20261213.py --font /absolute/CJK.ttf
"""
from pathlib import Path
import argparse, math
from PIL import Image as PILImage
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle, PathPatch
from matplotlib.path import Path as MplPath
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image, KeepTogether

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/reviews'
ASSETS=OUT/'assets'
TMP=ROOT/'tmp/review-build'
NAVY='#16364D'; TEAL='#007E88'; ORANGE='#AB4B22'; GREY='#526576'

def figures(font):
    font_manager.fontManager.addfont(str(font))
    plt.rcParams.update({'font.family':font_manager.FontProperties(fname=str(font)).get_name(),
                         'axes.unicode_minus':False, 'font.size':10})
    # Exact analytic boundary of the three-circle convex hull.
    R,r,d=44.35,10.,52.
    ang=math.acos((R-r)/d)
    pts=[]
    def arc(cx,cy,rad,a,b,n=70):
        for i in range(n):
            t=a+(b-a)*i/(n-1);pts.append((cx+rad*math.cos(t),cy+rad*math.sin(t)))
    arc(0,0,R,ang,math.pi-ang)
    arc(-d,0,r,math.pi-ang,math.pi+ang)
    arc(0,0,R,math.pi+ang,2*math.pi-ang)
    arc(d,0,r,-ang,ang)
    fig,axes=plt.subplots(1,2,figsize=(11,5.4),gridspec_kw={'width_ratios':[1.3,1]})
    ax=axes[0]
    poly=plt.Polygon(pts,closed=True,facecolor='#D6E7ED',edgecolor=NAVY,lw=1.3)
    ax.add_patch(poly);ax.add_patch(Circle((0,0),38.25,fc='white',ec=NAVY,lw=1))
    for x,y in [(41.25,0),(-41.25,0),(0,41.25),(0,-41.25)]:ax.add_patch(Circle((x,y),1.5,fc='white',ec=NAVY))
    from matplotlib.patches import FancyBboxPatch
    for cx,L,w in [(-52,10,8),(52,9,7)]:
        ax.add_patch(FancyBboxPatch((cx-L/2,-w/2),L,w,boxstyle=f'round,pad=0,rounding_size={w/2}',fc='white',ec=NAVY,lw=1))
    ax.plot([-66,66],[0,0],ls='--',color='#91A4B1',lw=.6);ax.plot([0,0],[-48,48],ls='--',color='#91A4B1',lw=.6)
    ax.annotate('',xy=(-62,54),xytext=(62,54),arrowprops={'arrowstyle':'<->','color':GREY})
    ax.text(0,56,'总长目标 124',ha='center',color=NAVY)
    ax.annotate('',xy=(-52,-52),xytext=(52,-52),arrowprops={'arrowstyle':'<->','color':GREY})
    ax.text(0,-57,'耳孔中心距 104（用户报告）',ha='center',color=NAVY)
    ax.text(0,14,'OD 88.7',ha='center',fontsize=13,color=NAVY)
    ax.text(0,3,'ID 76.5：此前候选',ha='center',fontsize=11,color=ORANGE)
    ax.text(0,-9,'两轴孔距暂取 82.5',ha='center',color=NAVY)
    ax.text(0,-19,'4 × Ø3：试配参数',ha='center',color=GREY)
    ax.set(aspect='equal',xlim=(-72,72),ylim=(-64,65));ax.axis('off')
    ax.set_title('Rev A.4 当前二维试配几何',loc='left',color=NAVY,pad=12,fontsize=13)
    ax=axes[1]
    ax.add_patch(Circle((0,0),44.35,fc='#D6E7ED',ec=NAVY,lw=1.5))
    ax.add_patch(Circle((0,0),38.25,fc='white',ec=NAVY,lw=1.5))
    ax.add_patch(Circle((0,41.25),1.5,fc='white',ec=NAVY,lw=1.4))
    ax.add_patch(Circle((0,41.25),3.,fc='none',ec=ORANGE,ls='--',lw=1.2))
    ax.plot([-4.2,4.2],[41.25,41.25],ls=':',color=GREY,lw=.7)
    for lo,hi,label in [(38.25,39.75,'1.50'),(42.75,44.35,'1.60')]:
        ax.annotate('',xy=(0,lo),xytext=(0,hi),arrowprops={'arrowstyle':'<->','color':TEAL,'lw':1.2})
        ax.text(.3,(lo+hi)/2,label,ha='left',va='center',color=TEAL,fontsize=12)
    ax.text(-3.95,45.0,'外圆 R44.35',color=NAVY)
    ax.text(-3.95,37.2,'内孔 R38.25',color=NAVY)
    ax.text(0,41.25,'Ø3',ha='center',va='center',fontsize=11)
    ax.annotate('Ø6 承压外径\n仅理论相切',xy=(-2.75,40.1),xytext=(-3.9,39.0),
                fontsize=9,color=ORANGE,arrowprops={'arrowstyle':'-','color':ORANGE})
    ax.set(aspect='equal',xlim=(-4.5,4.7),ylim=(36.9,45.8));ax.axis('off')
    ax.set_title('上孔局部：孔边与头部承压审查',loc='left',color=NAVY,pad=12,fontsize=13)
    fig.text(.04,.015,'单位 mm；按当前候选数值计算；不代表实物精度、强度或加工放行。',color=GREY,fontsize=9)
    fig.subplots_adjust(left=.035,right=.98,top=.9,bottom=.11,wspace=.15)
    fig.savefig(ASSETS/'M30C_geometry_review.png',dpi=190,facecolor='white');plt.close(fig)
    # Method diagram: intentionally not to scale.
    fig,ax=plt.subplots(figsize=(10,3.4))
    for x in (0,7):
        ax.add_patch(Circle((x,0),1,fc='#EAF2F5',ec=NAVY,lw=1.5));ax.plot([x-.3,x+.3],[0,0],color=NAVY,lw=.8);ax.plot([x,x],[-.3,.3],color=NAVY,lw=.8)
    ax.plot([-1.4,8.4],[0,0],ls='--',color=GREY,lw=.6)
    for x1,x2,y,label in [(0,7,2,'C：孔中心距'),(-1,8,-2.0,'a：最远孔缘外跨'),(1,6,-.6,'b：最近孔缘内跨')]:
        ax.annotate('',xy=(x1,y),xytext=(x2,y),arrowprops={'arrowstyle':'<->','color':TEAL})
        ax.text((x1+x2)/2,y+.15,label,ha='center',color=NAVY,fontsize=12)
        for x in [x1,x2]:ax.plot([x,x],[0,y],color=GREY,lw=.5)
    ax.text(3.5,2.8,'C = (a+b)/2     a-b = d1+d2',ha='center',fontsize=14,color=NAVY)
    ax.text(-1.3,-2.65,'量法示意，非比例图；沿实际孔心线测量，不能按这张图定位加工。',color=GREY,fontsize=10)
    ax.set(aspect='equal',xlim=(-1.5,8.5),ylim=(-2.9,3.25));ax.axis('off');fig.tight_layout()
    fig.savefig(ASSETS/'M30C_hole_spacing_method.png',dpi=180,facecolor='white');plt.close(fig)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--font',type=Path,required=True);args=ap.parse_args()
    for p in [OUT,ASSETS,TMP]:p.mkdir(parents=True,exist_ok=True)
    pdfmetrics.registerFont(TTFont('CJK',str(args.font)))
    pdfmetrics.registerFontFamily('CJK',normal='CJK',bold='CJK',italic='CJK',boldItalic='CJK')
    figures(args.font)
    src=ROOT/'materials/measurements'
    # These crops only enlarge existing evidence in the report; originals are untouched.
    for name,box,angle in [('1000013756',(710,1090,980,1536),90),('1000013757',(0,470,660,680),180),('1000013758',(310,320,520,650),270),('1000013781',(740,540,1152,740),0)]:
        im=PILImage.open(src/(name+'.jpg'));im.crop(box).rotate(angle,expand=True).save(TMP/(name+'_scale.png'))
    styles={
       'body':ParagraphStyle('body',fontName='CJK',fontSize=10.4,leading=16,textColor=colors.HexColor(NAVY),spaceAfter=7,wordWrap='CJK'),
       'small':ParagraphStyle('small',fontName='CJK',fontSize=8.3,leading=12,textColor=colors.HexColor(GREY),spaceAfter=5,wordWrap='CJK'),
       'h1':ParagraphStyle('h1',fontName='CJK',fontSize=22,leading=30,textColor=colors.HexColor(NAVY),spaceAfter=14,wordWrap='CJK'),
       'h2':ParagraphStyle('h2',fontName='CJK',fontSize=14,leading=21,textColor=colors.HexColor(TEAL),spaceBefore=5,spaceAfter=9,wordWrap='CJK'),
       'cell':ParagraphStyle('cell',fontName='CJK',fontSize=9.1,leading=13,textColor=colors.HexColor(NAVY),wordWrap='CJK'),
       'head':ParagraphStyle('head',fontName='CJK',fontSize=9.1,leading=13,textColor=colors.white,wordWrap='CJK')}
    def P(text,kind='body'):return Paragraph(text,styles[kind])
    def I(path,w,h=None):
        im=PILImage.open(path);iw,ih=im.size
        if h is None:h=w*ih/iw
        scale=min(w/iw,h/ih)
        display_path=path
        if path.parent==src:
            # Report display copy only; all source bytes remain in materials/.
            display_path=TMP/(path.stem+'_display.jpg')
            copy=im.convert('RGB');copy.thumbnail((1500,1500))
            copy.save(display_path,quality=94,subsampling=0)
        return Image(str(display_path),width=iw*scale,height=ih*scale)
    def T(rows,widths,header=True):
        data=[[P(str(x),'head' if header and i==0 else 'cell') for x in row] for i,row in enumerate(rows)]
        tb=Table(data,colWidths=widths,hAlign='LEFT',repeatRows=1 if header else 0)
        tb.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,-1),.45,colors.HexColor('#D5E1E8')),('ROWBACKGROUNDS',(0,1 if header else 0),(-1,-1),[colors.white,colors.HexColor('#F2F6F8')])]+([('BACKGROUND',(0,0),(-1,0),colors.HexColor(NAVY))] if header else [])))
        return tb
    W=A4[0]-76
    story=[]
    def title(n,t):story.extend([P(f'{n:02d}  {t}','h1')])
    def page():story.append(PageBreak())

    title(1,'原始测量照片深度复核')
    story += [P('九代凯美瑞 · RS Audio Neo M30C 双耳转接圈','h2'),P('2026-12-13 / Audit 01 / 几何基线 Rev A.4','small'),
      P('<b>结论：读数大体相容，但现有照片还不能完成标定。</b> 需要优先落实孔中心距的量法，以及新照片约76 mm对应的真实接触边界。主体外径继续保持用户指定88.7 mm；76.5 mm内径仍为此前试配候选。'),
      T([['项目','本次处理','证据等级'],['主体外径88.7','保持该名义设计值','用户已明确选择；照片估读约88.7'],['背面约74.7','改称后部轮廓外跨','不能直接标定上置圈内径'],['对孔约82.5','保留历史初测','照片未证明中心定位；两轴均待核'],['正面约76.0','记录一方向目标跨度','接触边界与高度待核'],['内径76.5','保留此前候选','未确认加工尺寸'],['4孔Ø3','保留用户实测报告','照片未独立确认孔型及紧固方案']], [104,155,W-259]),
      Spacer(1,12),P('本次复核范围','h2'),
      P('查看5张原始图片，另用刻度裁切放大辅助判读；逐项检查当前参数、几何尺寸链和官方资料。两张外径画面实际为同一次摆尺的不同文件，不能计为两次独立测量。本报告没有新增实物测量。'),
      P('测量读数、尺寸定义、设计选择分别记录。保留原几何及预览守卫；所有图示均为复核资料，不能按图加工。','small')]
    page()
    title(2,'背面与外径：读数相容，测量对象不同')
    tab=Table([[P('P1 背面轮廓外跨','h2'),P('P2 法兰外径','h2')],
               [I(src/'1000013756.jpg',245,300),I(src/'1000013757.jpg',245,300)],
               [I(TMP/'1000013756_scale.png',245,100),I(TMP/'1000013757_scale.png',245,100)]],colWidths=[W/2,W/2])
    tab.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),10)]));story.append(tab)
    story += [Spacer(1,10),P('P1：游标零线位于主尺74至75 mm之间，靠近75。约74.7的历史估读可以保留；外测量大爪夹的是后部轮廓，具体接触台阶未完全显露，应避免继续称为“测得的圈内径”。'),
       P('P2：游标零线位于88至89 mm之间，约88.7可以保留为照片估读。用户指定的主体OD88.7维持；照片的斜视与刻线宽度不支持把0.1 mm精度写成已验证。'),
       P('P2b（f8f5e75…jpg）与P2的卡尺、导线、喇叭和背景对应，为同一测量画面的另一分辨率/编码版本，不是第二次独立复测。'),
       P('源图：1000013756.jpg、1000013757.jpg；原始字节保持，刻度局部仅作查看放大。','small')]
    page()
    title(3,'孔距：约82.5不能直接成为已验证PCD')
    right=[P('P3：两爪尖遮住了上下圆孔的一部分。','h2'),P('可读约82.5至82.6 mm的卡尺开度。这里的范围描述视觉判读，不是测量不确定度。'),P('照片未显示定位销、中心测头，或清楚的同侧/异侧孔缘接触。普通孔中心没有可直接贴住的实体表面。'),P('因此，保持用户说明的测量意图，同时将孔中心距标为待核；不擅自给82.5加或减3 mm。'),I(TMP/'1000013758_scale.png',225,90)]
    tb=Table([[I(src/'1000013758.jpg',245,335),right]],colWidths=[260,W-260]);tb.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),9)]));story.append(tb)
    story += [I(ASSETS/'M30C_hole_spacing_method.png',W,180),P('沿实际孔心线分别测外跨a与内跨b，C=(a+b)/2，同时核对a-b=d1+d2。若两孔Ø3、C确为82.5，预期a为85.5、b为79.5；这些预期不能填入实测栏。X/Y两组分别完成。'),P('小孔难以可靠接触时，请测量人员选择适配量棒、中心测头或坐标方法。量两棒外跨减半径和，量内跨加半径和；还要考虑配合间隙。源图：1000013758.jpg。','small')]
    page()
    title(4,'新照片：76 mm测到的边界仍须确认')
    right=[P('P4 读数约76.0 mm','h2'),P('游标零线接近主尺76整线。两爪位于正面环形边界附近，但实际接触侧面、是否同高、是否为同一刚性边界没有完整展示。'),P('需要实物指出：固定法兰、固定压边、黑色胶圈和柔性悬边分别在哪里；圈底最终承压于哪一面。'),P('不能把照片一次静态跨度自动认定为全部固定承压面内缘，更不能直接认定为完整运动避空直径。'),I(TMP/'1000013781_scale.png',225,105)]
    tb=Table([[I(src/'1000013781.jpg',245,335),right]],colWidths=[260,W-260]);tb.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),9)]));story.append(tb)
    story += [Spacer(1,12),P('76.5 mm候选内径的实际含义','h2'),P('只有当需避让边界确为Ø76.0、两者同心且无误差时，候选ID76.5才有(76.5-76.0)/2=0.25 mm/侧的名义间隙。这个余量还没有扣除测量、加工、偏心、不圆和相关运动要求。'),P('在同一假设下，旧ID75会覆盖该边界0.5 mm/侧，但照片仍不足以证明实际已经发生覆盖。应先查清边界，再定内径，而非继续任意加大内孔。'),P('背面74.7与正面76相差1.3 mm，可能是不同台阶/截面的外跨，不能平均，也不能解释为同一尺寸的已知测量误差。'),P('源图：1000013781.jpg；补测至少两个垂直方向，并拍摄两爪接触部位、正视刻度和侧面高度。不要压测振膜或柔性悬边。','small')]
    page()
    title(5,'几何复算：真正敏感的是孔边和承压')
    story += [I(ASSETS/'M30C_geometry_review.png',W,265),Spacer(1,5),
      T([['条件性计算','结果 / mm','含义'],['环宽 (88.7-76.5)/2','6.10','径向材料带宽'],['孔内侧净边 (82.5-76.5-3)/2','1.50','四孔朝中央开口一侧'],['上下孔外侧 (88.7-82.5-3)/2','1.60','左右耳侧另按实际外廓检查'],['孔心至内边 / 上下孔心至外边','3.00 / 3.10','需检查实际头部与垫圈'],['承压外缘不越界的理论外径','6.00','仅几何相切上限，不是螺丝建议']], [230,65,W-295]),
      Spacer(1,8),P('这些结果说明当前假设下没有二维穿孔冲突，不能证明强度、抗振、完整承压或螺纹啮合合格。Ø3实物孔不自动等于M3螺纹，也不自动等于转接圈最终加工孔径。'),
      P('误差敏感性：内径若再增大1或2 mm，内侧净材料会从1.50减少到1.00或0.50 mm；实际孔距若与模型相差1 mm，对称放置时每端孔心错0.50 mm。不能笼统认为1至2 mm误差都可以接受。'),
      P('图中OD88.7、ID76.5、两组82.5及Ø3按现有试配值构造；材料铝合金、厚3 mm仍为暂定厚度，未作强度放行。','small')]
    page()
    title(6,'原车双耳闭合，槽的调节量需精确定义')
    story += [P('最新文字测量数据（mm）','h2'),T([['项目','A侧','B侧'],['原圆孔直径','8','7'],['沿X的孔边至最外端','6','6.5'],['推得孔心至外端','6+4=10','6.5+3.5=10']], [W-210,105,105]),Spacer(1,10),
      P('总长校核：6 + 8/2 + 104 + 7/2 + 6.5 = 124 mm。只要两端边距均沿孔心连线X量取，这组数据确实闭合。闭合不代表卷尺精度，也不证明喇叭圆心位于两耳中点。'),
      P('模型端圆R10来自“用凸圆端实现10 mm孔心至外端”这一选择；没有测得原车端部圆弧半径。还需查四条直肩的空间、支座高差及整件装入路径。'),
      P('候选腰形孔：总长×宽 = 10×8 / 9×7','h2'),
      T([['项目','A侧','B侧'],['相对原圆孔新增X向范围','±1','±1'],['端槽外缘至耳端净材料','5.0','5.5'],['与同轴喇叭孔的轴线净距','4.25','4.75']], [W-210,105,105]),Spacer(1,10),
      P('新增±1 mm不是实际螺杆的全部游隙。若杆径dA、dB能分别通过8、7 mm槽宽，且杆心位于槽轴上，理论可偏移为±(10-dA)/2与±(9-dB)/2；横向偏差、头部承压和支座还会限制实际范围。'),
      P('因此，不能把历史说明里的102至106 mm当作保证的可装孔距。后期磨短耳端也会削减5.0/5.5 mm净材料，修磨范围仍需检查。'),
      P('原车数据来自用户更正后的文字报告；本次没有原车卡尺照片，A/B仅指孔宽标签，实际左右方向尚未确认。','small')]
    page()
    title(7,'交给测量人员：优先完成这份闭环')
    story += [P('样品/安装位：________________  日期：____________  测量者：____________','small'),P('仪器/分度：__________________  零位检查：________  孔编号/朝向：________','small'),
      T([['优先','必须补测的内容','需要交付'],['1','正面实际固定边界与高度','X/Y跨度各3次；标明接触零件；两爪接触近照、正视读数照、侧照'],['1','两组对孔中心距','分别记录a、b或量棒/专用量具读数；孔号与方向；保留原数再换算'],['1','四孔及连接紧固件','每孔孔径/孔型；杆径、头型、头/垫圈承压外径；法兰厚度及连接方法'],['2','外径与装入空间','两个方向外径；整圈、宽根直肩、凸端在实际路径上能否通过'],['2','车侧定位及夹持','L、ex/ey、支座高差；原螺丝头下长、头径、夹持厚度、可用孔深']], [42,178,W-220]),
      Spacer(1,12),P('现场简表（数字留空，不抄候选尺寸）','h2'),
      T([['原始量','第1次','第2次','第3次','照片/量法'],['X孔对外跨 aX','','','',''],['X孔对内跨 bX','','','',''],['Y孔对外跨 aY','','','',''],['Y孔对内跨 bY','','','',''],['正面目标边界 X','','','',''],['正面目标边界 Y','','','','']], [132,62,62,62,W-318]),
      Spacer(1,10),P('每次松开后重新定位再测；同一次摆尺重复拍照不算重复测量。请明确边界对象，不压柔性悬边；难以接触的小孔由测量人员选择合适方法。完整26项填写表另附CSV。','small')]
    page()
    title(8,'证据、版本与下一步')
    story += [P('官方资料未能替代实物机械测量','h2'),P('本次检查RS Audio Neo30C官方产品页，没有发现用于校验88.7、76或82.5的机械尺寸。产品页链接的6页Neo系列PDF第5页写明型号RS Neo M70，其88/75/38 mm不能借用到M30C。'),
      P('照片判读的方法边界','h2'),P('Mitutoyo官方卡尺指南强调正视游标、使用前合拢检查零位、适当均匀测力。主尺与游标平面高度差会造成斜视视差。因此，本报告保留“约”数，不给照片编造±0.1 mm不确定度。'),
      P('本次项目处置','h2'),P('保留Rev A.4当前几何与OD88.7。把背面74.7、正面76及孔距82.5的名称/证据等级写清；76.5内径和另一组82.5不升级为已测值。补测之后再评审内径、孔径、头部承压和实际配合。'),
      P('原始照片与历史资料按原字节归档；SHA-256见materials/manifest.json。历史CAD、生成式指南及放大裁切图均不构成新增实测证据。当前仍为MEASUREMENT_PENDING，未完成G1，未放行CNC。'),
      P('来源与追溯','h2'),P('审查基线：netplus/camery_m30c，提交17704c57b8c2a5132622b92f09d5c9ce4f254668。完整文字审查：measurements/records/2026-12-13-deep-review.md。','small'),
      P('[W1] RS Audio Neo30C<br/>https://rsaudio.de/produkt/rs-neo-30c/','small'),
      P('[W2] Neo系列PDF，第5页为M70<br/>https://rsaudio.de/datasheets/Data-sheet-Neo.pdf','small'),
      P('[W3] Mitutoyo，Quick Guide，General notes on use of caliper<br/>https://www2.mitutoyo.co.jp/eng/useful/E11003/pageindices/index23.html','small'),
      P('来源访问：2026-12-13。源图文件名：1000013756.jpg、1000013757.jpg、1000013758.jpg、1000013781.jpg、f8f5e75d8320f7ee5694a9ce7fcfaf0c.jpg。','small')]
    def decor(c,doc):
        w,h=A4;c.saveState();c.setStrokeColor(colors.HexColor('#D5E1E8'));c.line(38,38,w-38,38)
        c.setFont('CJK',8);c.setFillColor(colors.HexColor(GREY));c.drawString(38,25,'M30C | Audit 01 | 2026-12-13 | 复核资料，非加工图')
        c.drawRightString(w-38,25,str(doc.page));c.restoreState()
    out=OUT/'M30C_measurement_deep_review_2026-12-13.pdf'
    doc=SimpleDocTemplate(str(out),pagesize=A4,leftMargin=38,rightMargin=38,topMargin=40,bottomMargin=52,
         title='M30C 原始测量照片深度复核 / Audit 01',author='M30C adapter project')
    doc.build(story,onFirstPage=decor,onLaterPages=decor)
    print(out)

if __name__=='__main__':main()
