/*
 M30C 双耳转接圈 / Rev A.3 - 用户确认造型，仅供示意，数据待补充。
 单位 mm，+Z 为出声方向。宽根双耳四条斜肩浅凹收腰，最外端凸圆头保留；不复制卡扣及参考图尺寸。
 所有 DEMO_* 都是占位几何数值，不是 M30C 实测或推荐加工尺寸。
 F5 预览；当前禁止实体导出。待 G1/G2 评审后另行修订发布守卫。
 只支持共面平板双耳、车侧孔线通过喇叭圆心的方案。
*/
preview_demo = true;
part = "assembly"; // "assembly" / "adapter"
exploded = true;
$fn = 112;

// S：实测；V：原车；D：设计。未填的值不得置零或用 DEMO 替代。
S01_FlangeOuter = undef;
S02X_HoleSpan = undef;
S02Y_HoleSpan = undef;
S03_HoleDiameter = undef; // 实际各孔不同需修改模型
S04_FrontKeepout = undef;
S05_LandInner = undef;
S05_LandOuter = undef;
S06_FlangeThickness = undef;
S07_FrontHeight = undef;
S08_BackDepth = undef;
// S09/S10 真实后部和插头包络待实测另建模。
V01_MountSpan = undef;
V01_OffsetX = undef;
V01_OffsetY = undef;
V02_SupportHeightDiff = undef;
D01_RingOuter = undef;
D02_RingInner = undef;
D03_RingThickness = undef;
D04_SpeakerHole = undef; // 通孔占位；紧固方式未定
D05_EarTipRadiusLeft = undef; // 端圆与耳孔同心，实际轮廓待标定
D05_EarTipRadiusRight = undef;
D05_ShoulderDepthLU = undef; // normal depth at midpoint of baseline tangent
D05_ShoulderDepthLL = undef;
D05_ShoulderDepthRU = undef;
D05_ShoulderDepthRL = undef;
D06_VehicleHole = undef;
D07_GasketCompressed = undef;

// DEMO: display only.
DEMO_S01=100; DEMO_S02X=92; DEMO_S02Y=92; DEMO_S03=6;
DEMO_S04=78; DEMO_S05_IN=78; DEMO_S05_OUT=100;
DEMO_S06=2.6; DEMO_S07=10.1; DEMO_S08=45;
DEMO_V01=200; // display proportions of approved sketch ONLY
DEMO_D01=104; DEMO_D02=80; DEMO_D03=4; DEMO_D04=6;
DEMO_D05_TIP_L=13.5; DEMO_D05_TIP_R=13.5;
// Demo matches approved sketch proportions, not actual mm values.
DEMO_D05_SHOULDER_H=3.25;
DEMO_D06=9; DEMO_D07=1.1;

function value(actual,demo)=preview_demo ? demo : actual;
function complete(values)=len([for(v=values) if(is_undef(v)) 1])==0;

assert($preview, "MEASUREMENT_PENDING: F5 preview only; manufacture/export prohibited.");
assert(part=="assembly" || part=="adapter","Unknown part.");
assert(preview_demo || complete([
 S01_FlangeOuter,S02X_HoleSpan,S02Y_HoleSpan,S03_HoleDiameter,
 S04_FrontKeepout,S05_LandInner,S05_LandOuter,S06_FlangeThickness,
 S07_FrontHeight,S08_BackDepth,V01_MountSpan,V01_OffsetX,V01_OffsetY,
 V02_SupportHeightDiff,D01_RingOuter,D02_RingInner,D03_RingThickness,
 D04_SpeakerHole,D05_EarTipRadiusLeft,D05_EarTipRadiusRight,
 D05_ShoulderDepthLU,D05_ShoulderDepthLL,D05_ShoulderDepthRU,D05_ShoulderDepthRL,D06_VehicleHole,
 D07_GasketCompressed]),"Missing measured or designed parameters.");
assert(preview_demo || V02_SupportHeightDiff==0,"Non-coplanar supports require redesign.");
assert(preview_demo || V01_OffsetY==0,"Offset hole line requires redesign.");

sf=value(S01_FlangeOuter,DEMO_S01);
px=value(S02X_HoleSpan,DEMO_S02X); py=value(S02Y_HoleSpan,DEMO_S02Y);
sd=value(S03_HoleDiameter,DEMO_S03);
keepout=value(S04_FrontKeepout,DEMO_S04);
land_i=value(S05_LandInner,DEMO_S05_IN); land_o=value(S05_LandOuter,DEMO_S05_OUT);
ft=value(S06_FlangeThickness,DEMO_S06);
front=value(S07_FrontHeight,DEMO_S07); back=value(S08_BackDepth,DEMO_S08);
span=value(V01_MountSpan,DEMO_V01); ex=value(V01_OffsetX,0);
ro=value(D01_RingOuter,DEMO_D01)/2; ri=value(D02_RingInner,DEMO_D02)/2;
t=value(D03_RingThickness,DEMO_D03); dh=value(D04_SpeakerHole,DEMO_D04);
tip_l=value(D05_EarTipRadiusLeft,DEMO_D05_TIP_L);
tip_r=value(D05_EarTipRadiusRight,DEMO_D05_TIP_R);
h_lu=value(D05_ShoulderDepthLU,DEMO_D05_SHOULDER_H);
h_ll=value(D05_ShoulderDepthLL,DEMO_D05_SHOULDER_H);
h_ru=value(D05_ShoulderDepthRU,DEMO_D05_SHOULDER_H);
h_rl=value(D05_ShoulderDepthRL,DEMO_D05_SHOULDER_H);
eh=value(D06_VehicleHole,DEMO_D06); g=value(D07_GasketCompressed,DEMO_D07);
ears=[-span/2-ex,span/2-ex];
holes=[[px/2,0],[0,py/2],[-px/2,0],[0,-py/2]];

assert(ro>ri && ri>0 && t>0 && dh>0 && eh>0 && tip_l>eh/2 && tip_r>eh/2 && tip_l<ro && tip_r<ro && g>=0,
 "Invalid basic geometry.");
assert(2*ri>=max(keepout,land_i),"Inner opening interferes with front keepout.");
assert(max(ri,land_i/2)<min(ro,land_o/2),"No radial bearing contact.");
assert(min(px,py)/2-dh/2>ri && max(px,py)/2+dh/2<ro,"Speaker holes cross ring edge.");
assert(ears[0]<-ro && ears[1]>ro,"Ear centers must lie outside ring.");
assert(abs(ears[0])>abs(ro-tip_l) && abs(ears[1])>abs(ro-tip_r),"No valid external tangents.");
assert(abs(ears[0])>ri+eh/2 && abs(ears[1])>ri+eh/2,"Ear hole intersects central opening.");
assert(min(abs(ears[0]),abs(ears[1]))-px/2>(dh+eh)/2,"Ear and speaker holes overlap.");

// Concept-only bounds: keep shoulder connected; NOT a strength or
// full minimum-ligament calculation.
function normal_x(d,r)=(ro-r)/d;
function normal_y(d,r)=sqrt(1-pow(normal_x(d,r),2));
function chord_length(d,r)=sqrt(d*d-pow(ro-r,2));
function valid_waist(d,r,h)=h>0 && h<min(r*normal_y(d,r)/2,chord_length(d,r)/12);
assert(valid_waist(abs(ears[0]),tip_l,h_lu) && valid_waist(abs(ears[0]),tip_l,h_ll),"Left shoulder not within shallow preview bounds.");
assert(valid_waist(abs(ears[1]),tip_r,h_ru) && valid_waist(abs(ears[1]),tip_r,h_rl),"Right shoulder not within shallow preview bounds.");

module fourholes(d,h,z=0){
 for(p=holes) translate([p[0],p[1],z]) cylinder(d=d,h=h);
}
module annulus(outer,inner,h){
 difference(){cylinder(r=outer,h=h);translate([0,0,-.2])cylinder(r=inner,h=h+.4);}
}
// Four shallow waist curves. Two piecewise cubic segments have zero
// normal slope at the baseline tangent points and the chord midpoint.
// Polygon samples are for preview, not exact machining curves.
function waist_weight(u)=let(s=u<=0.5?2*u:2*(1-u)) 3*s*s-2*s*s*s;
function shoulder_point(d,r,h,upper,u)=
 let(a=normal_x(d,r),b=(upper?1:-1)*normal_y(d,r),
     p=[ro*a,ro*b],q=[d+r*a,r*b])
 (1-u)*p+u*q-h*waist_weight(u)*[a,b];
module waist_wing(d,r,h_up,h_down){
 union(){
  circle(r=ro);
  translate([d,0])circle(r=r); // complete convex ear-tip disk
  polygon(concat(
   [for(k=[0:64]) shoulder_point(d,r,h_up,true,k/64)],
   [for(k=[64:-1:0]) shoulder_point(d,r,h_down,false,k/64)]
  ));
 }
}
module adapter(){
 difference(){
  linear_extrude(height=t) union(){
   waist_wing(ears[1],tip_r,h_ru,h_rl);
   mirror([1,0,0]) waist_wing(abs(ears[0]),tip_l,h_lu,h_ll);
  }
  translate([0,0,-.5])cylinder(r=ri,h=t+1);
  fourholes(dh,t+1,-.5);
  for(x=ears)translate([x,0,-.5])cylinder(d=eh,h=t+1);
 }
}
module gasket(){
 if(g>0) difference(){annulus(min(sf/2,ro),ri,g);fourholes(max(dh,sd),g+1,-.5);}
}
module speaker_proxy(){
 // Grey model is an illustrative envelope, NOT a product reproduction.
 color([.53,.57,.61])difference(){
   translate([0,0,-g-ft])annulus(sf/2,ri-2,ft);
   fourholes(sd,ft+1,-g-ft-.5);
 }
 color([.53,.57,.60])translate([0,0,-g-back*.80])difference(){
  cylinder(r1=sf*.24,r2=sf*.41,h=back*.80-ft);
  translate([0,0,-.1])cylinder(r1=sf*.22,r2=sf*.39,h=back*.80-ft+.2);
 }
 color([.40,.45,.49])translate([0,0,-g-back])cylinder(r=sf*.24,h=back*.34);
 color([.29,.31,.34])translate([0,0,-g-back*.33])difference(){
   cylinder(r1=sf*.08,r2=sf*.37,h=back*.33-.3);
   translate([0,0,-.1])cylinder(r1=sf*.072,r2=sf*.362,h=back*.33+.1);
 }
 color([.24,.27,.29])translate([0,0,-g+front-sf*.09])sphere(r=sf*.09);
 color([.25,.28,.30])translate([0,0,-g])rotate_extrude()translate([sf*.37,0,0])circle(r=sf*.025);
}
if(part=="adapter") color([.125,.44,.71])adapter();
else{
 color([.125,.44,.71])translate([0,0,exploded?22:0])adapter();
 color([.89,.59,.18])translate([0,0,-g+(exploded?11:0)])gasket();
 speaker_proxy();
}
echo("MEASUREMENT_PENDING - UNSCALED / NOT FOR MANUFACTURE.");
