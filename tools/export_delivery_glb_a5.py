#!/usr/bin/env python3
"""Export the frozen Rev A.5 mesh as one self-contained glTF 2.0 GLB.

Usage:
  python3 tools/export_delivery_glb_a5.py --validator-module /path/to/gltf-validator

Requires numpy, Node.js, and the official Khronos `gltf-validator` npm package.
All frozen D1 parameters and A4 sources remain unchanged. GLB contains the complete adapter only.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'deliverables/Rev_A5_D1/model_mesh.json'
OUT = ROOT / 'deliverables/Rev_A5_D1'
OUTPUT = OUT / 'M30C_Rev_A5_D1.glb'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def transformed(v, scale=1.0):
    """Right-handed rotation: original [X,Y,Z] -> glTF [X,Z,-Y]."""
    return np.column_stack((v[:, 0], v[:, 2], -v[:, 1])) * scale


def export(mesh, source_hash):
    original = np.asarray(mesh['positions'], dtype=np.float64).reshape(-1, 3)
    normal = np.asarray(mesh['normals'], dtype=np.float64).reshape(-1, 3)
    indices = np.asarray(mesh['indices'], dtype=np.uint16)
    assert max(mesh['indices']) < 65535
    positions = transformed(original, .001).astype('<f4')
    normals = transformed(normal).astype('<f4')
    indices = indices.astype('<u2')
    arrays = [positions, normals, indices]
    views = []
    binary = bytearray()
    for a, target in zip(arrays, [34962, 34962, 34963]):
        binary.extend(b'\0' * ((-len(binary)) % 4))
        views.append({'buffer': 0, 'byteOffset': len(binary),
                      'byteLength': a.nbytes, 'target': target})
        binary.extend(a.tobytes())
    meta = mesh['metadata']
    document = {
        'asset': {'version': '2.0', 'generator': 'M30C Rev A.5 GLB exporter'},
        'scene': 0,
        'scenes': [{'name': 'M30C adapter', 'nodes': [0]}],
        'nodes': [{'name': 'M30C_Adapter_Rev_A5', 'mesh': 0}],
        'meshes': [{
            'name': 'Complete adapter with seven through openings',
            'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1},
                            'indices': 2, 'material': 0, 'mode': 4}],
            'extras': {'analyticFaceGroups': mesh['face_groups'],
                       'centralOpenings': 1, 'speakerMountingArcSlots': 4,
                       'vehicleMountingSlots': 2}
        }],
        'materials': [{
            'name': 'Silver gray aluminum alloy',
            'pbrMetallicRoughness': {
                'baseColorFactor': [0.66, 0.70, 0.74, 1.0],
                'metallicFactor': 0.8, 'roughnessFactor': 0.36
            },
            'alphaMode': 'OPAQUE', 'doubleSided': False,
            'extras': {'materialFamily': 'aluminum alloy', 'grade': None,
                       'appearanceOnly': True}
        }],
        'buffers': [{'byteLength': len(binary)}],
        'bufferViews': views,
        'accessors': [
            {'bufferView': 0, 'componentType': 5126, 'count': len(positions),
             'type': 'VEC3', 'min': positions.min(axis=0).tolist(),
             'max': positions.max(axis=0).tolist()},
            {'bufferView': 1, 'componentType': 5126, 'count': len(normals),
             'type': 'VEC3'},
            {'bufferView': 2, 'componentType': 5123, 'count': len(indices),
             'type': 'SCALAR'}
        ],
        'extras': {
            'geometryRevision': 'Rev A.5',
            'sourceFile': str(SOURCE.relative_to(ROOT)),
            'sourceSHA256': source_hash,
            'sourceUnits': 'mm', 'sourceUpAxis': '+Z',
            'gltfUnits': 'm', 'gltfUpAxis': '+Y',
            'coordinateMapping': '[x,y,z] mm -> [x,z,-y] * 0.001 m',
            'nominalParametersMM': meta['parameters'],
            'speakerArcSlots': meta['speaker_arc_slots'],
            'originalBoundsMM': {'min': original.min(axis=0).tolist(),
                                 'max': original.max(axis=0).tolist()},
            'originalBottomZMM': 0, 'originalTopZMM': 3,
            'meshDeflectionMM': meta['linear_mesh_deflection_mm'],
            'manufacturingReleased': False,
            'includedObject': 'Complete adapter; no speaker or vehicle geometry'
        }
    }
    encoded = json.dumps(document, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    encoded += b' ' * ((-len(encoded)) % 4)
    binary += b'\0' * ((-len(binary)) % 4)
    payload = (struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(encoded) + 8 + len(binary))
               + struct.pack('<II', len(encoded), 0x4E4F534A) + encoded
               + struct.pack('<II', len(binary), 0x004E4942) + binary)
    OUTPUT.write_bytes(payload)


def read_glb(path):
    data = path.read_bytes()
    magic, version, length = struct.unpack_from('<III', data)
    assert magic == 0x46546C67 and version == 2 and length == len(data)
    chunks = {}
    offset = 12
    while offset < len(data):
        length, kind = struct.unpack_from('<II', data, offset)
        offset += 8
        assert length % 4 == 0
        chunks[kind] = data[offset:offset + length]
        offset += length
    assert offset == len(data) and set(chunks) == {0x4E4F534A, 0x004E4942}
    doc = json.loads(chunks[0x4E4F534A])
    binary = chunks[0x004E4942]
    arrays = []
    for accessor in doc['accessors']:
        view = doc['bufferViews'][accessor['bufferView']]
        offset = view.get('byteOffset', 0) + accessor.get('byteOffset', 0)
        width = {'SCALAR': 1, 'VEC3': 3}[accessor['type']]
        dtype = {5126: '<f4', 5123: '<u2'}[accessor['componentType']]
        a = np.frombuffer(binary, dtype=dtype, count=accessor['count'] * width,
                          offset=offset).copy()
        arrays.append(a.reshape(-1, width) if width > 1 else a)
    return doc, arrays


def vertical_ray_hits(vertices, triangles, x, y):
    tri = vertices[triangles]
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    den = (b[:, 1]-c[:, 1])*(a[:, 0]-c[:, 0]) + (c[:, 0]-b[:, 0])*(a[:, 1]-c[:, 1])
    valid = abs(den) > 1e-9
    a, b, c, den = a[valid], b[valid], c[valid], den[valid]
    u = ((b[:, 1]-c[:, 1])*(x-c[:, 0]) + (c[:, 0]-b[:, 0])*(y-c[:, 1])) / den
    v = ((c[:, 1]-a[:, 1])*(x-c[:, 0]) + (a[:, 0]-c[:, 0])*(y-c[:, 1])) / den
    w = 1-u-v
    inside = (u >= -1e-9) & (v >= -1e-9) & (w >= -1e-9)
    z = (u*a[:, 2]+v*b[:, 2]+w*c[:, 2])[inside]
    return sorted(set(np.round(z, 5).tolist()))


def verify(mesh, source_hash, validator_module):
    doc, (positions, normals, indices) = read_glb(OUTPUT)
    original = np.asarray(mesh['positions']).reshape(-1, 3)
    original_normals = np.asarray(mesh['normals']).reshape(-1, 3)
    expected_indices = np.asarray(mesh['indices'])
    restored = np.column_stack((positions[:, 0], -positions[:, 2], positions[:, 1])).astype(float)*1000
    restored_normals = np.column_stack((normals[:, 0], -normals[:, 2], normals[:, 1])).astype(float)
    triangles = indices.reshape(-1, 3)
    assert len(positions) == len(original) and len(triangles) == len(expected_indices)//3
    assert np.array_equal(indices, expected_indices)
    position_error = float(np.max(abs(restored-original)))
    normal_error = float(np.max(abs(restored_normals-original_normals)))
    assert position_error < .00001 and normal_error < 1e-7
    assert np.all(np.isfinite(positions)) and np.all(np.isfinite(normals))
    bounds_mm = np.ptp(restored, axis=0)
    assert np.allclose(bounds_mm, [124, 88.7, 3], rtol=0, atol=.00001)
    assert np.max(abs(np.linalg.norm(normals, axis=1)-1)) < 1e-6
    unique, inv = np.unique(np.round(restored, 5), axis=0, return_inverse=True)
    welded = inv[triangles]
    edges = Counter(tuple(sorted((int(a), int(b)))) for tri in welded
                    for a, b in [(tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])])
    assert set(edges.values()) == {2}
    euler = len(unique)-len(edges)+len(triangles)
    assert euler == -12
    adjacency = [[] for _ in unique]
    for a, b in edges:
        adjacency[a].append(b); adjacency[b].append(a)
    seen = {0}; pending = [0]
    while pending:
        for v in adjacency[pending.pop()]:
            if v not in seen: seen.add(v); pending.append(v)
    assert len(seen) == len(unique)
    cross = np.cross(restored[triangles[:, 1]]-restored[triangles[:, 0]],
                     restored[triangles[:, 2]]-restored[triangles[:, 0]])
    assert np.all(np.einsum('ij,ij->i', cross, restored_normals[triangles].mean(axis=1)) > 0)
    holes = [('center', 0, 0), ('H1', 41.25, 0), ('H2', 0, 41.25),
             ('H3', -41.25, 0), ('H4', 0, -41.25), ('E_A', -52, 0), ('E_B', 52, 0)]
    holes_results = []
    for name, x, y in holes:
        hits = vertical_ray_hits(restored, triangles, x, y)
        assert not hits, (name, hits)
        holes_results.append({'id': name, 'originalCenterMM': [x, y], 'unobstructed': True})
    for x, y in [(0, 39), (0, 43.5), (-60, 0), (60, 0)]:
        assert vertical_ray_hits(restored, triangles, x, y) == [0.0, 3.0]
    slot_spec=mesh['metadata']['speaker_arc_slots']
    R=slot_spec['path_radius_mm'];r=slot_spec['end_radius_mm']
    extension_checks=[]
    for i,base in enumerate([0,math.pi/2,math.pi,3*math.pi/2]):
        for sign in [-1,1]:
            a=base+sign*1.75/R
            x,y=R*math.cos(a),R*math.sin(a)
            assert vertical_ray_hits(restored,triangles,x,y)==[]
            extension_checks.append({'id':f'H{i+1}_{sign}', 'originalPointMM':[x,y],
                                     'newExtensionUnobstructed':True})
        for radius in [R-r-.01,R+r+.01]:
            assert vertical_ray_hits(restored,triangles,radius*math.cos(base),radius*math.sin(base))==[0.0,3.0]
    js = """const fs=require('fs');const validator=require(process.argv[1]);
validator.validateBytes(new Uint8Array(fs.readFileSync(process.argv[2])),
{uri:'M30C_Rev_A5_D1.glb',maxIssues:1000,writeTimestamp:false})
.then(report=>process.stdout.write(JSON.stringify(report)))
.catch(e=>{console.error(e);process.exit(1);});"""
    result = subprocess.run(['node', '-e', js, validator_module, str(OUTPUT)],
                            check=True, capture_output=True, text=True, timeout=60)
    official = json.loads(result.stdout)
    assert official['issues']['numErrors'] == 0, official
    assert official['issues']['numWarnings'] == 0, official
    assert sha256(SOURCE.read_bytes()) == source_hash
    payload = OUTPUT.read_bytes()
    return {
        'geometryRevision': 'Rev A.5', 'file': OUTPUT.name,
        'bytes': len(payload), 'sha256': sha256(payload),
        'source': str(SOURCE.relative_to(ROOT)), 'sourceSHA256': source_hash,
        'sourceUnchanged': True, 'format': 'glTF 2.0 binary (GLB)',
        'selfContained': True, 'meshCount': len(doc['meshes']),
        'vertexCount': len(positions), 'triangleCount': len(triangles),
        'allSourceIndicesPreserved': True, 'originalAnalyticNormalsPreserved': True,
        'units': 'm', 'upAxis': '+Y',
        'coordinateMapping': '[x,y,z] mm -> [x,z,-y] * 0.001 m',
        'sizeInGLTFCoordinatesM': np.ptp(positions.astype(float), axis=0).tolist(),
        'sizeRestoredToOriginalAxesMM': bounds_mm.tolist(),
        'maxVertexRoundTripErrorMM': position_error,
        'maxNormalRoundTripError': normal_error,
        'finiteUnitNormalsAndOutwardWinding': True,
        'closedManifoldAfterPositionWeld': True, 'connectedComponents': 1,
        'eulerCharacteristic': euler, 'genus': 7, 'throughOpenings': holes_results,
        'positiveMaterialRayControlsPassed': True,
        'speakerArcSlots':slot_spec,'newArcSlotExtensionRayChecks':extension_checks,
        'radialMaterialRayControlsPassed':True,
        'khronosValidator': official,
        'references': [
            'https://github.com/KhronosGroup/glTF-Validator',
            'https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html'
        ]
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--validator-module', default='gltf-validator')
    args = parser.parse_args()
    source_bytes = SOURCE.read_bytes()
    mesh = json.loads(source_bytes)
    source_hash = sha256(source_bytes)
    assert mesh['units'] == 'mm'
    OUT.mkdir(parents=True, exist_ok=True)
    export(mesh, source_hash)
    report = verify(mesh, source_hash, args.validator_module)
    (OUT / 'glb_validation.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps({k: report[k] for k in ['file', 'bytes', 'sha256', 'vertexCount',
                     'triangleCount', 'sizeRestoredToOriginalAxesMM',
                     'maxVertexRoundTripErrorMM']}, indent=2))
    print('Khronos Validator:', json.dumps(report['khronosValidator']['issues']))


if __name__ == '__main__':
    main()
