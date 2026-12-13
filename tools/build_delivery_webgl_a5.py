#!/usr/bin/env python3
"""Embed the STEP-source mesh into a standalone, offline WebGL2 viewer."""
from pathlib import Path
import json, hashlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'deliverables/Rev_A5_D1'
SOURCE = OUT / 'model_mesh.json'

def main():
    mesh = json.loads(SOURCE.read_text())
    assert mesh['metadata']['parameters']['speaker_opening_type'] == 'arc_slot'
    assert 'speaker_hole_diameter_mm' not in mesh['metadata']['parameters']
    mesh['viewer_source_sha256'] = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    metrics_path = OUT / 'model_metrics.json'
    metrics = json.loads(metrics_path.read_text()) if metrics_path.exists() else {}
    payload = json.dumps(mesh, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    template = (ROOT / 'webgl/viewer_template_a5.html').read_text()
    html = template.replace('__MODEL_JSON__', payload).replace('__METRICS_JSON__', json.dumps(metrics, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
    assert '__MODEL_JSON__' not in html
    dest = OUT / 'M30C_Rev_A5_D1_WebGL.html'
    dest.write_text(html)
    print(json.dumps({'file': str(dest), 'bytes': dest.stat().st_size, 'mesh_sha256': mesh['viewer_source_sha256'], 'sha256': hashlib.sha256(dest.read_bytes()).hexdigest()}))

if __name__ == '__main__':
    main()
