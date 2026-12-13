#!/usr/bin/env python3
"""Generate the authorized Rev A.5 D1 CAD working deliverable.

The boundary is analytic (lines and circular arcs), not a tessellated STEP.
Units are millimeters. The nominal inputs are the frozen Rev_A5_D1/parameters.json snapshot.
The user explicitly requested STEP on 2026-12-13 after accepting existing data.
This script does not change the formal manufacturing-release state.

Requirements: cadquery 2.7, OCP, numpy, matplotlib, Pillow.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
from collections import Counter

import cadquery as cq
import numpy as np
from OCP.BRepMesh import BRepMesh_IncrementalMesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path as PlotPath
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'deliverables' / 'Rev_A5_D1'
DEFLECTION = 0.008  # absolute mesh deflection in mm; not a machining tolerance
ANGULAR_DEFLECTION = 0.025


def arc_points(cx, cy, r, t0, t1, chord=DEFLECTION):
    max_angle = min(0.035, 2 * math.acos(max(-1, 1-chord/r)))
    n = max(3, math.ceil(abs(t1-t0) / max_angle) + 1)
    return [[cx+r*math.cos(t), cy+r*math.sin(t)] for t in np.linspace(t0,t1,n)]


def circle_points(cx,cy,r):
    return arc_points(cx,cy,r,0,2*math.pi)


def capsule_points(cx,L,w):
    r=w/2; q=(L-w)/2
    return arc_points(cx+q,0,r,-math.pi/2,math.pi/2)+arc_points(cx-q,0,r,math.pi/2,3*math.pi/2)


def arc_slot_spec(p):
    assert p['speaker_opening_type']=='arc_slot'
    assert p['pcd_x_mm']==p['pcd_y_mm']
    R=p['pcd_x_mm']/2
    r=p['speaker_slot_width_mm']/2
    extension=p['speaker_slot_centerline_extension_each_side_mm']
    return {'path_radius_mm':R,'width_mm':2*r,'end_radius_mm':r,
            'extension_each_side_mm':extension,'centerline_total_arc_length_mm':2*extension,
            'half_angle_radians':extension/R,'half_angle_degrees':math.degrees(extension/R),
            'inner_arc_radius_mm':R-r,'outer_arc_radius_mm':R+r,
            'nominal_mid_angles_deg':[0,90,180,270],
            'area_each_mm2':math.pi*r*r+2*extension*(2*r)}


def arc_slot_segments(p,angle):
    """Four exact circle arcs around the short circular centerline.

    Outer radius R+r, endpoint semicircle, inner radius R-r (reversed),
    endpoint semicircle. There are no straight slot sides.
    """
    spec=arc_slot_spec(p);R=spec['path_radius_mm'];r=spec['end_radius_mm']
    lo=angle-spec['half_angle_radians'];hi=angle+spec['half_angle_radians']
    return [(0.,0.,R+r,lo,hi),
            (R*math.cos(hi),R*math.sin(hi),r,hi,hi+math.pi),
            (0.,0.,R-r,hi,lo),
            (R*math.cos(lo),R*math.sin(lo),r,lo+math.pi,lo+2*math.pi)]


def arc_slot_wire(p,angle):
    segments=arc_slot_segments(p,angle)
    cx,cy,r,a,b=segments[0]
    wp=cq.Workplane('XY').moveTo(cx+r*math.cos(a),cy+r*math.sin(a))
    for cx,cy,r,a,b in segments:
        mid=(a+b)/2
        wp=wp.threePointArc((cx+r*math.cos(mid),cy+r*math.sin(mid)),
                            (cx+r*math.cos(b),cy+r*math.sin(b)))
    wire=wp.close().val()
    face=cq.Face.makeFromWires(wire)
    assert abs(face.Area()-arc_slot_spec(p)['area_each_mm2'])<1e-8
    assert all(e.geomType()=='CIRCLE' for e in wire.Edges())
    return wire


def arc_slot_points(p,angle):
    points=[]
    for args in arc_slot_segments(p,angle):
        points+=arc_points(*args)
    return points


def analytic_outer_segments(R,r,d):
    a=math.acos((R-r)/d)
    # Counterclockwise: upper central arc, left cap, lower central arc, right cap.
    arcs=[(0.,0.,R,a,math.pi-a),(-d,0.,r,math.pi-a,math.pi+a),
          (0.,0.,R,math.pi+a,2*math.pi-a),(d,0.,r,-a,a)]
    samples=[]; area=0.
    for i,(cx,cy,rad,t0,t1) in enumerate(arcs):
        pts=arc_points(cx,cy,rad,t0,t1); samples+=pts
        x0,y0=pts[0];x1,y1=pts[-1]
        area += .5*(rad*rad*(t1-t0)+cx*(y1-y0)-cy*(x1-x0))
        ncx,ncy,nrad,nt0,nt1=arcs[(i+1)%4]
        nx,ny=ncx+nrad*math.cos(nt0),ncy+nrad*math.sin(nt0)
        area += .5*(x1*ny-nx*y1)
    return arcs,samples,area


def make_cad(p):
    R=p['ring_outer_diameter_mm']/2; r=p['ear_tip_radius_mm']; d=p['ear_center_span_mm']/2
    assert p['offset_x_mm']==0 and p['offset_y_mm']==0 and p['A_on_left'] is True
    a=(R-r)/d;b=math.sqrt(1-a*a)
    P=(R*a,R*b);Q=(d+r*a,r*b)
    wire=(cq.Workplane('XY').moveTo(*P).lineTo(*Q)
          .threePointArc((d+r,0),(Q[0],-Q[1])).lineTo(P[0],-P[1])
          .threePointArc((0,-R),(-P[0],-P[1])).lineTo(-Q[0],-Q[1])
          .threePointArc((-d-r,0),(-Q[0],Q[1])).lineTo(-P[0],P[1])
          .threePointArc((0,R),P).close().val())
    outer_face=cq.Face.makeFromWires(wire)
    body=cq.Solid.extrudeLinear(wire,[],(0,0,p['plate_thickness_mm']))
    cutters=[cq.Workplane('XY').circle(p['ring_inner_diameter_mm']/2).extrude(p['plate_thickness_mm']).val()]
    centers=[('H1',p['pcd_x_mm']/2,0),('H2',0,p['pcd_y_mm']/2),
             ('H3',-p['pcd_x_mm']/2,0),('H4',0,-p['pcd_y_mm']/2)]
    for i,(name,x,y) in enumerate(centers):
        cutters.append(cq.Solid.extrudeLinear(arc_slot_wire(p,i*math.pi/2),[],(0,0,p['plate_thickness_mm'])))
    for cx,L,w in [(-d,p['slot_A_length_mm'],p['slot_A_width_mm']),
                    (d,p['slot_B_length_mm'],p['slot_B_width_mm'])]:
        cutters.append(cq.Workplane('XY').center(cx,0).slot2D(L,w,0).extrude(p['plate_thickness_mm']).val())
    for cutter in cutters:body=body.cut(cutter)
    body=body.clean()
    assert body.isValid() and len(body.Solids())==1
    return body,outer_face,centers


def bounds(shape):
    b=shape.BoundingBox()
    return {'min':[b.xmin,b.ymin,b.zmin], 'max':[b.xmax,b.ymax,b.zmax], 'size':[b.xlen,b.ylen,b.zlen]}


def vector(v):return [float(v.x),float(v.y),float(v.z)]


def mesh_shape(shape,p):
    # CadQuery's default mesher uses relative deflection; explicitly mesh in
    # absolute mm first, then use the same OCCT triangulation for each face.
    BRepMesh_IncrementalMesh(shape.wrapped,DEFLECTION,False,ANGULAR_DEFLECTION,True).Perform()
    positions=[];normals=[];indices=[];groups=[]
    for fi,f in enumerate(shape.Faces()):
        vv,tt=f.tessellate(DEFLECTION,ANGULAR_DEFLECTION)
        start=len(indices);offset=len(positions)//3
        kind=f.geomType()
        fixed=vector(f.normalAt()) if kind=='PLANE' else None
        for v in vv:
            positions+=vector(v)
            normals+=fixed if fixed is not None else vector(f.normalAt(v))
        for tri in tt:indices.extend(offset+i for i in tri)
        groups.append({'face_index':fi,'type':kind,'start':start,'count':len(indices)-start})
    edges=[]
    for ei,e in enumerate(shape.Edges()):
        kind=e.geomType()
        if kind=='LINE':pts=[e.startPoint(),e.endPoint()]
        else:
            if kind=='CIRCLE':
                rad=e.radius();theta=e.Length()/rad
                n=max(4,math.ceil(theta/min(.035,2*math.acos(max(-1,1-DEFLECTION/rad))))+1)
            else:n=max(8,math.ceil(e.Length()/.5)+1)
            pts,_=e.sample(n)
        edges.append({'edge_index':ei,'kind':kind,'points':[round(c,8) for v in pts for c in vector(v)]})
    R=p['ring_outer_diameter_mm']/2;r=p['ear_tip_radius_mm'];d=p['ear_center_span_mm']/2
    arcs,outline,area=analytic_outer_segments(R,r,d)
    holes=[{'id':'center','points':circle_points(0,0,p['ring_inner_diameter_mm']/2)}]
    for i,name in enumerate(['H1','H2','H3','H4']):
        holes.append({'id':name,'points':arc_slot_points(p,i*math.pi/2)})
    holes.append({'id':'E_A','points':capsule_points(-d,p['slot_A_length_mm'],p['slot_A_width_mm'])})
    holes.append({'id':'E_B','points':capsule_points(d,p['slot_B_length_mm'],p['slot_B_width_mm'])})
    actual=np.asarray(positions,float).reshape(-1,3)
    actual_bounds={'min':actual.min(axis=0).tolist(),'max':actual.max(axis=0).tolist(),
                   'size':np.ptp(actual,axis=0).tolist()}
    return {'schema_version':1,'units':'mm',
            'positions':[round(x,8) for x in positions],
            'normals':[round(x,8) for x in normals], 'indices':indices,
            'face_groups':groups,'edges':edges,
            'outlines':{'outer':[[round(x,8),round(y,8)] for x,y in outline],
                        'holes':[{'id':h['id'],'points':[[round(x,8),round(y,8)] for x,y in h['points']]} for h in holes]},
            'metadata':{'revision':'Rev A.5','delivery_id':'Rev_A5_D1','model_name':'M30C adapter working solid',
                        'bounds':actual_bounds,'parameters':p,'speaker_arc_slots':arc_slot_spec(p),
                        'z_bottom_mm':0,'z_top_mm':p['plate_thickness_mm'],
                        'material_family':'aluminum alloy','material_grade':None,
                        'linear_mesh_deflection_mm':DEFLECTION,'angular_mesh_deflection_rad':ANGULAR_DEFLECTION,
                        'topology':'one adapter solid; one central opening and six mounting openings',
                        'source':'deliverables/Rev_A5_D1/parameters.json','manufacturing_released':False}}


def validate_mesh(mesh):
    pos=np.asarray(mesh['positions'],float).reshape(-1,3)
    norm=np.asarray(mesh['normals'],float).reshape(-1,3)
    tris=np.asarray(mesh['indices'],int).reshape(-1,3)
    assert np.isfinite(pos).all() and np.isfinite(norm).all()
    assert np.max(np.abs(np.linalg.norm(norm,axis=1)-1))<1e-6
    tri_norm=np.cross(pos[tris[:,1]]-pos[tris[:,0]],pos[tris[:,2]]-pos[tris[:,0]])
    area2=np.linalg.norm(tri_norm,axis=1);assert area2.min()>1e-12
    align=np.sum(tri_norm*norm[tris].mean(axis=1),axis=1)
    assert (align>0).all(),'Triangle winding and analytic face normals disagree'
    # Weld only for topology validation; preserve split face normals in output.
    ids={};weld=[]
    for pt in pos:
        k=tuple(np.round(pt,6));ids.setdefault(k,len(ids));weld.append(ids[k])
    tt=np.asarray(weld,dtype=np.int64)[tris]
    counts=Counter()
    for a,b,c in tt:
        for e in [(a,b),(b,c),(c,a)]:counts[tuple(sorted(e))]+=1
    assert set(counts.values())=={2},Counter(counts.values())
    euler=len(ids)-len(counts)+len(tt)
    assert euler==-12,euler # genus 7: central aperture plus six independent mounts
    return {'vertex_count':len(pos),'triangle_count':len(tris),'analytic_face_groups':len(mesh['face_groups']),
            'closed_manifold_after_position_weld':True,'euler_characteristic':int(euler),
            'genus':7,'outward_normals_and_winding_verified':True,'mesh_deflection_mm':DEFLECTION}


def render_isometric(mesh):
    """Opaque orthographic rendering with a real per-pixel depth buffer.

    A painter-sorted 3D plotting collection can expose triangulation through a
    very thin annular plate.  This small rasterizer uses the actual CAD mesh,
    analytic normals, 2x supersampling and depth-tested analytic edge curves.
    """
    pos=np.asarray(mesh['positions'],float).reshape(-1,3)
    norm=np.asarray(mesh['normals'],float).reshape(-1,3)
    idx=np.asarray(mesh['indices'],int).reshape(-1,3)
    elev,azim=np.radians([31.,-53.])
    eye=np.array([np.cos(elev)*np.cos(azim),np.cos(elev)*np.sin(azim),np.sin(elev)])
    right=np.array([-np.sin(azim),np.cos(azim),0.]);up=np.cross(eye,right)
    basis=np.array([right,up,eye]).T
    camera=pos@basis
    lo=camera[:,:2].min(axis=0);hi=camera[:,:2].max(axis=0)
    span=hi-lo;ss=2;W=2200*ss;margin=.045
    scale=W*(1-2*margin)/span[0]
    H=int(np.ceil((span[1]*scale)/(1-2*margin)))
    def project(points):
        q=np.asarray(points)@basis
        return np.column_stack(((q[:,0]-(lo[0]+hi[0])/2)*scale+W/2,
                                H/2-(q[:,1]-(lo[1]+hi[1])/2)*scale,q[:,2]))
    screen=project(pos)
    pixels=np.ones((H,W,3),dtype=np.float32)
    depth=np.full((H,W),-np.inf,dtype=np.float32)
    key=np.array([-.35,-.55,1.]);key/=np.linalg.norm(key)
    fill=np.array([.6,.3,.7]);fill/=np.linalg.norm(fill)
    half=(key+eye);half/=np.linalg.norm(half)
    lum=.45+.42*np.maximum(0,norm@key)+.10*np.maximum(0,norm@fill)
    spec=.10*np.maximum(0,norm@half)**32
    colors=np.clip(lum[:,None]*np.array([.83,.87,.90])+spec[:,None],0,1)
    for ids in idx:
        if np.dot(norm[ids].mean(axis=0),eye)<=0:continue
        a,b,c=screen[ids]
        xmin=max(0,int(np.floor(min(a[0],b[0],c[0]))));xmax=min(W-1,int(np.ceil(max(a[0],b[0],c[0]))))
        ymin=max(0,int(np.floor(min(a[1],b[1],c[1]))));ymax=min(H-1,int(np.ceil(max(a[1],b[1],c[1]))))
        den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-10 or xmax<xmin or ymax<ymin:continue
        xx=np.arange(xmin,xmax+1)[None,:]+.5;yy=np.arange(ymin,ymax+1)[:,None]+.5
        u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
        v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;w=1-u-v
        z=u*a[2]+v*b[2]+w*c[2]
        db=depth[ymin:ymax+1,xmin:xmax+1]
        mask=(u>=-1e-8)&(v>=-1e-8)&(w>=-1e-8)&(z>db)
        if not np.any(mask):continue
        db[mask]=z[mask]
        cb=pixels[ymin:ymax+1,xmin:xmax+1]
        cc=colors[ids];cb[mask]=u[mask,None]*cc[0]+v[mask,None]*cc[1]+w[mask,None]*cc[2]
    # Depth-test only genuine top/bottom profile edges. Do not draw cylindrical
    # seam edges, triangulation edges or obscured back-side edges.
    for edge in mesh['edges']:
        pts=np.asarray(edge['points'],float).reshape(-1,3)
        if np.ptp(pts[:,2])>1e-7:continue
        ep=project(pts)
        for a,b in zip(ep[:-1],ep[1:]):
            n=max(2,int(np.linalg.norm(b[:2]-a[:2])*1.5)+1)
            samples=np.linspace(a,b,n);xx=np.floor(samples[:,0]).astype(int);yy=np.floor(samples[:,1]).astype(int)
            for dx,dy in [(0,0),(-1,0),(0,-1)]:
                sx=xx+dx;sy=yy+dy
                ok=(sx>=0)&(sx<W)&(sy>=0)&(sy<H)
                sx=sx[ok];sy=sy[ok];zz=samples[ok,2]
                visible=(zz>=depth[sy,sx]-.022)&np.isfinite(depth[sy,sx])
                sx=sx[visible];sy=sy[visible]
                pixels[sy,sx]=pixels[sy,sx]*.66+np.array([.23,.30,.34])*.34
    im=Image.fromarray(np.uint8(np.clip(pixels,0,1)*255))
    im.resize((W//ss,H//ss),Image.Resampling.LANCZOS).save(OUT/'render_isometric.png')


def render_views(mesh):
    render_isometric(mesh)
    # Orthographic top: all holes are included in a compound path.
    vertices=[];codes=[]
    loops=[mesh['outlines']['outer']]+[list(reversed(h['points'])) for h in mesh['outlines']['holes']]
    for loop in loops:
        # Explicit closing avoids implicit joins after the final vertex.
        pts=loop+[loop[0]]
        vertices.extend(pts);codes.extend([PlotPath.MOVETO]+[PlotPath.LINETO]*(len(pts)-2)+[PlotPath.CLOSEPOLY])
    fig,ax=plt.subplots(figsize=(12,8.8),dpi=200,facecolor='white')
    ax.add_patch(PathPatch(PlotPath(vertices,codes),fc='#CFDAE0',ec='#344C5E',lw=1.1))
    ax.set(xlim=(-65,65),ylim=(-47,47),aspect='equal');ax.axis('off');fig.subplots_adjust(left=.02,right=.98,bottom=.02,top=.98)
    fig.savefig(OUT/'render_top.png',dpi=200,facecolor='white');plt.close(fig)
    fig,ax=plt.subplots(figsize=(12,1.9),dpi=200,facecolor='white')
    ax.add_patch(plt.Rectangle((-62,0),124,3,fc='#BBCAD3',ec='#344C5E',lw=1.2))
    ax.set(xlim=(-66,66),ylim=(-5,8),aspect='equal');ax.axis('off');fig.subplots_adjust(left=.02,right=.98,bottom=.08,top=.92)
    fig.savefig(OUT/'render_side.png',dpi=200,facecolor='white');plt.close(fig)


def verify_arc_slot_classification(solid,p):
    """Verify curved side walls, both extended ends and adjacent material."""
    spec=arc_slot_spec(p);R=spec['path_radius_mm'];r=spec['end_radius_mm']
    half=spec['half_angle_radians'];results=[]
    def check(name,point,material):
        actual=solid.isInside(tuple(point),1e-8)
        assert actual==material,(name,point,material,actual)
        results.append({'id':name,'point_mm':list(point),'material_expected':material,'passed':True})
    for i,base in enumerate([0,math.pi/2,math.pi,3*math.pi/2]):
        tag='H'+str(i+1)
        for relative in [-.75,0,.75]:
            a=base+relative*half
            for radius,material,label in [(R-r-.002,True,'inner_material'),
                    (R-r+.002,False,'inner_opening'),(R+r-.002,False,'outer_opening'),
                    (R+r+.002,True,'outer_material')]:
                check(f'{tag}_{relative}_{label}',(radius*math.cos(a),radius*math.sin(a),1.5),material)
        for sign in [-1,1]:
            a=base+sign*half
            C=np.array([R*math.cos(a),R*math.sin(a)])
            tangent=sign*np.array([-math.sin(a),math.cos(a)])
            for cap_distance,material,label in [(r-.002,False,'cap_inside'),(r+.002,True,'cap_outside')]:
                q=C+cap_distance*tangent
                check(f'{tag}_{sign}_{label}',(float(q[0]),float(q[1]),1.5),material)
            # 1.75 mm along the original pitch circle is outside the original
            # 1.5 mm radius hole, but must lie in the newly removed extension.
            a=base+sign*1.75/R
            q=np.array([R*math.cos(a),R*math.sin(a)])
            old_center=np.array([R*math.cos(base),R*math.sin(base)])
            assert np.linalg.norm(q-old_center)>p['speaker_original_hole_diameter_mm']/2
            for z in [.01,1.5,2.99]:
                check(f'{tag}_{sign}_new_extension_z{z}',(float(q[0]),float(q[1]),z),False)
    return results


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source=OUT/'parameters.json'
    d=json.loads(source.read_text());p=dict(d['trial']);p['plate_thickness_mm']=d['user_decisions']['plate_thickness_mm']
    body,outer_face,hole_centers=make_cad(p)
    bbox=bounds(body)
    assert np.allclose(bbox['size'],[124,88.7,3],rtol=0,atol=1e-7)
    assert np.allclose(bbox['min'],[-62,-44.35,0],rtol=0,atol=1e-7)
    R=p['ring_outer_diameter_mm']/2;r=p['ear_tip_radius_mm'];c=p['ear_center_span_mm']/2
    _,_,outer_area=analytic_outer_segments(R,r,c)
    slot_spec=arc_slot_spec(p)
    hole_area=math.pi*(p['ring_inner_diameter_mm']/2)**2+4*slot_spec['area_each_mm2']
    for L,w in [(p['slot_A_length_mm'],p['slot_A_width_mm']),(p['slot_B_length_mm'],p['slot_B_width_mm'])]:
        hole_area+=math.pi*(w/2)**2+(L-w)*w
    analytic_volume=(outer_area-hole_area)*p['plate_thickness_mm']
    assert abs(outer_face.Area()-outer_area)<1e-7
    assert abs(body.Volume()-analytic_volume)<1e-6
    a4_metrics=json.loads((ROOT/'deliverables/Rev_A4_D1/model_metrics.json').read_text())
    expected_removed_volume=4*slot_spec['width_mm']*slot_spec['centerline_total_arc_length_mm']*p['plate_thickness_mm']
    assert abs(a4_metrics['volume_mm3']-body.Volume()-expected_removed_volume)<1e-6
    solid=body.Solids()[0]
    # Each opening is empty throughout the plate; check adjacent material too.
    centers=[('center',0.,0.)]+hole_centers+[('E_A',-c,0.),('E_B',c,0.)]
    for name,x,y in centers:
        for z in [.01,1.5,2.99]:assert not solid.isInside((x,y,z),1e-7),(name,z)
    for pt in [(0,39,1.5),(0,43.5,1.5),(-60,0,1.5),(60,0,1.5)]:assert solid.isInside(pt,1e-7),pt
    arc_probe_results=verify_arc_slot_classification(solid,p)
    horizontal=[f for f in body.Faces() if f.geomType()=='PLANE' and abs(f.normalAt().z)>.999]
    assert len(horizontal)==2 and all(len(f.Wires())==8 for f in horizontal)
    stp=OUT/'M30C_Adapter_Rev_A5_D1.stp'
    # Export actual analytic solid. Explicit format is required for .stp.
    cq.exporters.export(body,str(stp),exportType='STEP',opt={'write_pcurves':True,'precision_mode':0})
    loaded=cq.importers.importStep(str(stp)).val()
    assert loaded.isValid() and len(loaded.Solids())==1
    assert np.allclose(bounds(loaded)['size'],bbox['size'],rtol=0,atol=1e-7)
    assert abs(loaded.Volume()-body.Volume())<1e-6
    verify_arc_slot_classification(loaded.Solids()[0],p)
    text=stp.read_text();assert 'SI_UNIT(.MILLI.,.METRE.)' in text
    assert 'MANIFOLD_SOLID_BREP' in text and 'FACETED_BREP' not in text
    mesh=mesh_shape(body,p);mesh_validation=validate_mesh(mesh)
    (OUT/'model_mesh.json').write_text(json.dumps(mesh,separators=(',',':'))+'\n')
    render_views(mesh)
    surface_types=Counter(f.geomType() for f in body.Faces())
    metrics={'delivery_id':'Rev_A5_D1','geometry_revision':'Rev A.5','units':'mm',
             'status':'WORKING_DESIGN_DELIVERY','manufacturing_released':False,
             'source_parameter_file':'deliverables/Rev_A5_D1/parameters.json',
             'source_parameter_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
             'parameters':p,'bounds':bbox,'solid_count':len(body.Solids()),'shape_valid':body.isValid(),
             'analytic_outer_area_mm2':outer_area,'cutouts_area_mm2':hole_area,
             'plate_net_area_mm2':outer_area-hole_area,'volume_mm3':body.Volume(),
             'analytic_volume_mm3':analytic_volume,'volume_analytic_error_mm3':body.Volume()-analytic_volume,
             'surface_area_mm2':body.Area(),'surface_type_counts':dict(surface_types),
             'top_and_bottom_wire_counts':[len(f.Wires()) for f in horizontal],
             'mounting_openings':6,'central_apertures':1,'all_openings_through':True,
             'speaker_arc_slots':slot_spec,
             'revision_change':{'previous_revision':'Rev A.4',
                                'previous_volume_mm3':a4_metrics['volume_mm3'],
                                'additional_removed_area_mm2':expected_removed_volume/p['plate_thickness_mm'],
                                'additional_removed_volume_mm3':expected_removed_volume,
                                'actual_volume_delta_mm3':body.Volume()-a4_metrics['volume_mm3'],
                                'original_nominal_centers_preserved':True,
                                'other_nominal_parameters_unchanged':True},
             'arc_slot_classification_checks':arc_probe_results,
             'step':{'path':stp.name,'sha256':hashlib.sha256(stp.read_bytes()).hexdigest(),'bytes':stp.stat().st_size,
                     'units_declared':'MILLI METRE','representation':'MANIFOLD_SOLID_BREP with analytic planes and cylinders',
                     'roundtrip_valid':loaded.isValid(),'roundtrip_solid_count':len(loaded.Solids()),
                     'roundtrip_volume_mm3':loaded.Volume(),'roundtrip_volume_delta_mm3':loaded.Volume()-body.Volume(),
                     'roundtrip_bounds':bounds(loaded)},'mesh':mesh_validation,
             'feature_centers_mm':[{'id':name,'x':x,'y':y,'z_bottom':0,'z_top':3} for name,x,y in centers],
             'datums':{'O':'annulus center at bottom face','X':'from A/8mm ear toward B/7mm ear in this illustrated orientation',
                       'Y':'right-handed XY plane','Z':'toward sound/front; plate bottom=0, top=3'},
             'not_modeled':['speaker body','vehicle supports','fastener threads/heads','chamfers/countersinks','surface finishing'],
             'build_environment':{'cadquery':cq.__version__},
             'references':['https://cadquery.readthedocs.io/en/latest/importexport.html']}
    (OUT/'model_metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'step':str(stp),'bounds':bbox,'volume_mm3':body.Volume(),'surfaces':surface_types,
                      'mesh':mesh_validation,'roundtrip_volume_delta_mm3':loaded.Volume()-body.Volume()},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
