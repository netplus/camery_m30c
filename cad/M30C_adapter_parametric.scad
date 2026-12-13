/*
 M30C / Rev A.4 — LEGACY SCAD PREVIEW
 Current authorized STEP source: tools/build_delivery_cad.py (Rev_A4_D1).
 User: straight tangent shoulders, tentative 3 mm, aluminum alloy.
 2026-12-13: continue with existing inputs; no repeat measurements requested.
 Values in this file are trial design inputs, NOT validated measurements.
 See fit-parameters.json. A on left is an unconfirmed illustration convention.
 Flat adapter only; no fictitious speaker/vehicle envelope is included.
*/
$fn=180;
assert($preview, "DESIGN_FROM_EXISTING_DATA: preview only; manufacturing/export prohibited.");
ring_od=88.7; // user-selected nominal trial OD; no extra oversizing
ring_id=76.5; // prior trial candidate only; approx. 76 mm photo span has unverified contact boundary/height
pcd_x=82.5; // trial: photo contact method does not verify center distance
pcd_y=82.5; // assumed equal to X; carried forward by user decision, not separately measured
speaker_hole=3; // trial, actual fastening pending
thickness=3; // provisional
ear_span=104;
ear_tip_radius=10; // modeling choice, not a measured OEM arc radius
overall_length_target=124;
offset_x=0; // trial only; verify on car
A_on_left=true;
slot_A=[10,8]; // [overall length, width] along X
slot_B=[9,7];
ro=ring_od/2;
ri=ring_id/2;
left_x=-ear_span/2-offset_x;
right_x=ear_span/2-offset_x;
left_slot=A_on_left?slot_A:slot_B;
right_slot=A_on_left?slot_B:slot_A;
assert(ro>ri && ri>0 && thickness>0 && speaker_hole>0);
assert(abs(ear_span+2*ear_tip_radius-overall_length_target)<0.0001);
assert(left_x<-ro && right_x>ro && ear_tip_radius<ro);
assert(min(pcd_x,pcd_y)/2-speaker_hole/2>ri);
assert(max(pcd_x,pcd_y)/2+speaker_hole/2<ro);
for(s=[left_slot,right_slot]){
 assert(s[0]>=s[1] && s[1]>0);
 assert(s[0]/2<ear_tip_radius); // positive edge ligament, not strength approval
}
assert(abs(left_x)-left_slot[0]/2>pcd_x/2+speaker_hole/2);
assert(right_x-right_slot[0]/2>pcd_x/2+speaker_hole/2);
module capsule(length,width){
 hull(){
  for(sign=[-1,1])translate([sign*(length-width)/2,0])circle(d=width);
 }
}
module profile(){
 difference(){
  hull(){
   circle(r=ro);
   for(x=[left_x,right_x])translate([x,0])circle(r=ear_tip_radius);
  }
  circle(r=ri);
  for(p=[[pcd_x/2,0],[-pcd_x/2,0],[0,pcd_y/2],[0,-pcd_y/2]])translate(p)circle(d=speaker_hole);
  translate([left_x,0])capsule(left_slot[0],left_slot[1]);
  translate([right_x,0])capsule(right_slot[0],right_slot[1]);
 }
}
color([0.66,0.72,0.77]) linear_extrude(height=thickness)profile();
echo("Rev A.4 PREVIEW ONLY. Material: aluminum alloy, grade/temper/finish TBD.");
