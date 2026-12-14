#!/usr/bin/env python3
"""Independently inspect exported A5 STEP surfaces and evaluate conditional fit geometry.

Run from the project root:
  python tools/audit_source_geometry_20261214.py --root .

This does not import the CAD generator, edit parameters, or perform physical measurements.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface


def near(a, b, tol=1e-7):
    return abs(a-b) < tol


def bbox(shape):
    b = shape.BoundingBox()
    return {'min':[b.xmin,b.ymin,b.zmin], 'max':[b.xmax,b.ymax,b.zmax],
            'size':[b.xlen,b.ylen,b.zlen]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    out = args.output or root/'tmp/audit-20261214/geometry_audit.json'
    step_path = root/'deliverables/Rev_A5_D1/M30C_Adapter_Rev_A5_D1.stp'
    solid = cq.importers.importStep(str(step_path)).val()
    assert solid.isValid() and len(solid.Solids()) == 1
    cylinders, planes, horizontal = [], [], []
    for index, face in enumerate(solid.Faces()):
        kind = face.geomType()
        if kind == 'CYLINDER':
            cyl = BRepAdaptor_Surface(face.wrapped, True).Cylinder()
            loc, axis = cyl.Location(), cyl.Axis().Direction()
            cylinders.append({'face_index':index, 'radius_mm':cyl.Radius(),
                'axis_location_mm':[loc.X(),loc.Y(),loc.Z()],
                'axis_direction':[axis.X(),axis.Y(),axis.Z()], 'area_mm2':face.Area()})
        elif kind == 'PLANE':
            planes.append({'face_index':index, 'area_mm2':face.Area()})
            if abs(face.normalAt().z) > .999:
                horizontal.append({'z_mm':face.Center().z, 'wire_count':len(face.Wires()),
                    'wires':[dict(bbox(w), perimeter_mm=w.Length()) for w in face.Wires()]})
    assert len(cylinders)==25 and len(planes)==10
    assert len(horizontal)==2 and all(f['wire_count']==8 for f in horizontal)
    caps = [c for c in cylinders if near(c['radius_mm'], 1.5)]
    inner_slot = [c for c in cylinders if near(c['radius_mm'], 39.75)]
    outer_slot = [c for c in cylinders if near(c['radius_mm'], 42.75)]
    assert len(caps)==8 and len(inner_slot)==len(outer_slot)==4
    slot_end_centers = []
    for c in caps:
        x,y,_ = c['axis_location_mm']; radius = math.hypot(x,y)
        theta=math.atan2(y,x); nominal=round(theta/(math.pi/2))*(math.pi/2)
        offset=math.atan2(math.sin(theta-nominal),math.cos(theta-nominal))
        slot_end_centers.append({'center_mm':[x,y], 'reconstructed_path_radius_mm':radius,
            'nominal_angle_deg':math.degrees(nominal)%360,
            'angle_offset_deg':math.degrees(offset),
            'reconstructed_arc_extension_mm':abs(offset)*radius})
        assert near(radius,41.25) and near(abs(offset)*radius,.5)
    measured_inner = sum(c['radius_mm'] for c in inner_slot)/4
    measured_outer = sum(c['radius_mm'] for c in outer_slot)/4
    assert near(measured_outer-measured_inner,3)
    bottom = min(horizontal,key=lambda f:f['z_mm'])
    ear_a = next(w for w in bottom['wires'] if near(w['min'][0],-57) and near(w['max'][0],-47))
    ear_b = next(w for w in bottom['wires'] if near(w['min'][0],47.5) and near(w['max'][0],56.5))
    assert near(ear_a['size'][0],10) and near(ear_a['size'][1],8)
    assert near(ear_b['size'][0],9) and near(ear_b['size'][1],7)
    envelope=bbox(solid)
    assert all(near(a,b) for a,b in zip(envelope['size'],[124,88.7,3]))
    original_ear_closure=6+8/2+104+7/2+6.5
    R,w,half=41.25,3.,.5
    bolt_examples=[]
    for diameter in [2.5,2.8,2.9,3.0]:
        clearance=(w-diameter)/2
        arc_limit=half+2*R*math.asin(clearance/(2*R))
        bolt_examples.append({'illustrative_shank_diameter_mm':diameter,
            'radial_center_clearance_each_side_mm':clearance,
            'pure_angular_center_arc_limit_each_side_mm':arc_limit,
            'pure_coaxial_PCD_error_limit_each_side_mm':2*clearance})
    a=(44.35-10)/52;b=math.sqrt(1-a*a)
    shoulders=[]
    for x in [35.,40.,44.35]:
        ys=(44.35-a*x)/b; yc=math.sqrt(max(0,44.35**2-x*x))
        shoulders.append({'x_mm':x,'shoulder_y_mm':ys,'central_circle_y_mm':yc,
            'additional_y_footprint_mm':ys-yc})
    result={
        'date':'2026-12-14','method':'STEP reimport; actual BRep cylindrical axes/radii and face wires; independent algebra',
        'source_step':str(step_path.relative_to(root)),
        'source_step_sha256':hashlib.sha256(step_path.read_bytes()).hexdigest(),
        'valid_solid':solid.isValid(),'solid_count':len(solid.Solids()),
        'envelope_mm':envelope,'volume_mm3':solid.Volume(),
        'surface_counts':{'CYLINDER':len(cylinders),'PLANE':len(planes)},
        'cylinders':cylinders,'horizontal_faces':horizontal,
        'arc_slots_from_STEP':{'inner_radius_mm':measured_inner,'outer_radius_mm':measured_outer,
            'width_mm':measured_outer-measured_inner,'end_radius_mm':1.5,
            'end_centers':slot_end_centers},
        'ear_slots_from_STEP':{'A':ear_a,'B':ear_b,
            'center_span_mm':104,'A_end_ligament_mm':62-57,'B_end_ligament_mm':62-56.5},
        'original_ear_data_closure':{'formula':'6+8/2+104+7/2+6.5','calculated_mm':original_ear_closure,
            'reported_mm':124,'difference_mm':original_ear_closure-124,
            'interpretation':'Edge distances along the line connecting the two hole centers.'},
        'arc_slot_fit_model':{'assumptions':'Rigid circular shank, axis parallel Z, ideal dimensions; no tilt/head/assembly-stack claim.',
            'path_radius_mm':R,'slot_width_mm':w,'half_centerline_arc_mm':half,
            'clearance_formula':'c=(3-d)/2, 0<=d<=3',
            'interior_angle_formula':'For |delta_theta|<=0.5/R: distance=|rho-R|',
            'endpoint_formula':'Otherwise distance=sqrt(rho^2+R^2-2*rho*R*cos(|delta_theta|-0.5/R))',
            'fit_criterion':'distance to finite centerline arc <= c',
            'illustrative_examples_not_actual_fastener_sizes':bolt_examples,
            'PCD_0_2_mm_example':{'diameter_error_mm':.2,'radial_center_error_mm':.1,
                'ideal_max_shank_diameter_mm_for_width_3':2.8},
            'single_radial_position_0_2_mm_example':{'radial_center_error_mm':.2,
                'ideal_max_shank_diameter_mm_for_width_3':2.6}},
        'conditional_opening_clearance':{'assumptions':'76.0 is only a hypothetical same-height circular keepout diameter; not established by the photo.',
            'formula':'g_min=(D_open-D_target)/2-e; for D_open=76.5+eps_o and D_target=76.0+eps_t: g_min=0.25+(eps_o-eps_t)/2-e',
            'examples':[{'opening_mm':76.5,'target_mm':76.,'before_eccentricity_mm':.25},
                {'opening_mm':76.5,'target_mm':76.2,'before_eccentricity_mm':.15},
                {'opening_mm':76.3,'target_mm':76.2,'before_eccentricity_mm':.05}],
            'note':'These are conditional arithmetic examples, not assigned manufacturing tolerances or newly measured bounds.'},
        'nominal_ligaments_mm':{'all_speaker_slots_to_central_opening_radial':39.75-38.25,
            'top_bottom_speaker_slots_to_central_outer_arc_radial':44.35-42.75,
            'scope':'The 1.60 value applies to upper/lower slots near the central exterior arc; lateral ear-side exterior is different.'},
        'outer_footprint':{'body_reference_diameter_mm':88.7,'overall_size_mm':[124,88.7],
            'ear_tip_radius_mm':10,'tip_radius_status':'design construction, not a measured OEM curvature',
            'tangent_points_mm':{'P':[44.35*a,44.35*b],'Q':[52+10*a,10*b]},
            'upper_shoulder_formula':'y=(44.35-a*abs(x))/b, a=(44.35-10)/52, b=sqrt(1-a^2)',
            'circle_comparison_examples':shoulders}
    }
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'output':str(out),'valid':result['valid_solid'],
        'volume_mm3':result['volume_mm3'],'slot_width_mm':result['arc_slots_from_STEP']['width_mm'],
        'ear_net_edges_mm':[5,5.5],'bolt_examples':bolt_examples,'shoulder_examples':shoulders},ensure_ascii=False))


if __name__=='__main__': main()
