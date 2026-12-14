#!/usr/bin/env python3
"""Reproduce Audit 02 file/parameter/mesh checks without rebuilding the model.

Run from any directory:
    python tools/audit_source_artifacts_20261214.py
    python tools/audit_source_artifacts_20261214.py --output tmp/recheck/checks.json

Dependencies: numpy, Pillow, PyMuPDF (already in requirements-delivery-a5.txt).
Only the requested JSON and its sibling a5_pdf_text.txt are written. Materials,
CAD parameters, A.5 deliverables, sources and ZIP are read without modification.
This checks file consistency, not physical dimensions, CAD topology, browser
interaction, or fit on the vehicle. No network or browser is used.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
from pathlib import Path
import re
import struct
import sys
import zipfile

import fitz
import numpy as np
from PIL import Image, UnidentifiedImageError


DELIVERY = "deliverables/Rev_A5_D1"
ZIP_ROOT = "M30C_Rev_A5_D1/"
AUDIT_DATE = "2026-12-14"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Inputs:
    """Read bytes once, recording the actual input hashes for reproducibility."""

    def __init__(self, root: Path):
        self.root = root
        self.records: dict[str, dict] = {}
        self.cache: dict[str, bytes] = {}

    def read(self, relative: str) -> bytes:
        if relative not in self.cache:
            path = (self.root / relative).resolve()
            if not path.is_relative_to(self.root):
                raise ValueError(f"Input escapes repository: {relative}")
            data = path.read_bytes()
            self.cache[relative] = data
            self.records[relative] = {
                "path": relative,
                "bytes": len(data),
                "sha256": sha256(data),
            }
        return self.cache[relative]

    def json(self, relative: str):
        return json.loads(self.read(relative))


def manifest_match(data: bytes, item: dict) -> bool:
    return len(data) == item["bytes"] and sha256(data) == item["sha256"]


def embedded_scripts(document: str):
    blocks, data = [], {}
    for match in re.finditer(r"<script\b([^>]*)>(.*?)</script\s*>", document, re.S | re.I):
        attrs, content = match.groups()

        def attr(name):
            found = re.search(rf"\b{name}\s*=\s*([\"'])(.*?)\1", attrs, re.S | re.I)
            return found[2] if found else None

        identity, content_type = attr("id"), attr("type")
        blocks.append({"id": identity, "type": content_type, "length": len(content)})
        if content_type == "application/json":
            data[identity] = json.loads(content)
    plain = re.sub(r"<(script|style)\b[^>]*>.*?</\1\s*>", " ", document, flags=re.S | re.I)
    plain = re.sub(r"<[^>]+>", " ", plain)
    plain = re.sub(r"\s+", " ", html.unescape(plain))
    return blocks, data, plain


def read_glb(data: bytes):
    if len(data) < 20:
        raise ValueError("Truncated GLB header")
    magic, version, declared_length = struct.unpack_from("<4sII", data)
    chunks = []
    offset = 12
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("Truncated GLB chunk header")
        length, kind = struct.unpack_from("<II", data, offset)
        start, end = offset + 8, offset + 8 + length
        if end > len(data):
            raise ValueError("Truncated GLB chunk")
        chunks.append((kind, data[start:end]))
        offset = end
    if not chunks or chunks[0][0] != 0x4E4F534A:
        raise ValueError("GLB first chunk is not JSON")
    document = json.loads(chunks[0][1].decode("utf-8").rstrip("\x00 "))
    binary_chunks = [content for kind, content in chunks if kind == 0x004E4942]
    if len(binary_chunks) != 1:
        raise ValueError("Expected exactly one GLB BIN chunk")
    header = {
        "magic": magic.decode("ascii"),
        "version": version,
        "declared_length_matches": declared_length == len(data),
        "json_chunk_type": chunks[0][0],
    }
    return header, document, binary_chunks[0]


def glb_accessor(document: dict, binary: bytes, index: int) -> np.ndarray:
    accessor = document["accessors"][index]
    view = document["bufferViews"][accessor["bufferView"]]
    if view.get("buffer", 0) != 0 or "sparse" in accessor:
        raise ValueError("This audit expects the delivered non-sparse embedded GLB buffer")
    dtypes = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
    sizes = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    dtype = np.dtype(dtypes[accessor["componentType"]])
    components, count = sizes[accessor["type"]], accessor["count"]
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride", components * dtype.itemsize)
    array = np.ndarray(
        shape=(count, components), dtype=dtype, buffer=binary,
        offset=offset, strides=(stride, dtype.itemsize),
    ).copy()
    return array.ravel() if components == 1 else array


def audit(root: Path) -> tuple[dict, str]:
    inputs = Inputs(root)
    result: dict = {"date": AUDIT_DATE}
    checks: dict[str, bool] = {}

    materials = inputs.json("materials/manifest.json")["files"]
    material_results = []
    for item in materials:
        data = inputs.read(item["path"])
        record = {
            "path": item["path"], "bytes": len(data),
            "length_matches": len(data) == item["bytes"],
            "sha_matches": sha256(data) == item["sha256"], "kind": item["kind"],
        }
        try:
            with Image.open(io.BytesIO(data)) as picture:
                record.update(format=picture.format, pixels=list(picture.size))
        except UnidentifiedImageError:
            pass  # PDF/HTML/ZIP/SVG are still checked by their original byte hashes.
        material_results.append(record)
    result["material_files"] = material_results
    checks["material_files_16"] = len(materials) == 16
    checks["material_bytes_and_hashes"] = all(x["length_matches"] and x["sha_matches"] for x in material_results)

    manifest_path = f"{DELIVERY}/manifest.json"
    manifest = inputs.json(manifest_path)
    for key, output_key, expected_count in (("files", "delivery_files", 21), ("sources", "source_files", 10)):
        records = []
        for item in manifest[key]:
            data = inputs.read(item["repository_path"])
            records.append({"path": item["repository_path"], "matches": manifest_match(data, item)})
        result[output_key] = records
        checks[f"{output_key}_{expected_count}"] = len(records) == expected_count
        checks[f"{output_key}_hashes"] = all(x["matches"] for x in records)

    zip_data = inputs.read("deliverables/M30C_Rev_A5_D1_Package.zip")
    with zipfile.ZipFile(io.BytesIO(zip_data)) as archive:
        names = archive.namelist()
        expected = [ZIP_ROOT + item["path"] for item in manifest["files"] + manifest["sources"]] + [ZIP_ROOT + "manifest.json"]
        records = []
        for item in manifest["files"] + manifest["sources"]:
            data = archive.read(ZIP_ROOT + item["path"])
            records.append({"path": item["path"], "matches": manifest_match(data, item)})
        result["archive_files"] = records
        result["zip_testzip"] = archive.testzip()
        result["zip_manifest_matches"] = archive.read(ZIP_ROOT + "manifest.json") == inputs.read(manifest_path)
        result["zip_member_count"] = len(names)
        result["zip_members_match"] = sorted(names) == sorted(expected) and len(set(names)) == len(names)
    checks["zip_members_32"] = result["zip_member_count"] == 32 and result["zip_members_match"]
    checks["zip_content_hashes"] = all(x["matches"] for x in records)
    checks["zip_crc"] = result["zip_testzip"] is None
    checks["zip_manifest_matches"] = result["zip_manifest_matches"]

    current_data = inputs.read("cad/fit-parameters.json")
    snapshot_data = inputs.read(f"{DELIVERY}/parameters.json")
    parameters = json.loads(snapshot_data)
    expected_parameters = dict(parameters["trial"], plate_thickness_mm=parameters["user_decisions"]["plate_thickness_mm"])
    metrics = inputs.json(f"{DELIVERY}/model_metrics.json")
    mesh_data = inputs.read(f"{DELIVERY}/model_mesh.json")
    mesh = json.loads(mesh_data)
    result["current_parameter_snapshot_equal"] = current_data == snapshot_data
    result["metrics_parameter_hash_matches"] = metrics["source_parameter_sha256"] == sha256(snapshot_data)
    result["mesh_parameters_match"] = mesh["metadata"]["parameters"] == expected_parameters
    result["metrics_parameters_match"] = metrics["parameters"] == expected_parameters

    webgl = inputs.read(f"{DELIVERY}/M30C_Rev_A5_D1_WebGL.html").decode("utf-8")
    blocks, embedded, plain = embedded_scripts(webgl)
    embedded_mesh = embedded["mesh-data"]
    result["webgl_metrics_equal"] = embedded["metrics-data"] == metrics
    result["html_script_blocks"] = blocks
    result["webgl_text"] = plain
    result["webgl_mesh_source_hash_matches"] = embedded_mesh["viewer_source_sha256"] == sha256(mesh_data)
    result["webgl_mesh_geometry_equal"] = all(embedded_mesh[key] == mesh[key] for key in ("positions", "normals", "indices", "outlines"))
    result["webgl_parameters_equal"] = embedded_mesh["metadata"]["parameters"] == expected_parameters
    for key in (
        "current_parameter_snapshot_equal", "metrics_parameter_hash_matches", "mesh_parameters_match",
        "metrics_parameters_match", "webgl_metrics_equal", "webgl_mesh_source_hash_matches",
        "webgl_mesh_geometry_equal", "webgl_parameters_equal",
    ):
        checks[key] = result[key]

    header, glb, binary = read_glb(inputs.read(f"{DELIVERY}/M30C_Rev_A5_D1.glb"))
    result["glb_header"], result["glb_json"] = header, glb
    primitive = glb["meshes"][0]["primitives"][0]
    positions = glb_accessor(glb, binary, primitive["attributes"]["POSITION"]).astype(np.float64)
    normals = glb_accessor(glb, binary, primitive["attributes"]["NORMAL"]).astype(np.float64)
    indices = glb_accessor(glb, binary, primitive["indices"])
    # Inverse of [x, y, z] mm -> [x, z, -y] * .001 m. Promote before scaling.
    positions_mm = positions[:, [0, 2, 1]] * np.array([1000.0, -1000.0, 1000.0])
    normals_original = normals[:, [0, 2, 1]] * np.array([1.0, -1.0, 1.0])
    source_positions = np.asarray(mesh["positions"], dtype=np.float64).reshape(-1, 3)
    source_normals = np.asarray(mesh["normals"], dtype=np.float64).reshape(-1, 3)
    if positions_mm.shape != source_positions.shape or normals_original.shape != source_normals.shape:
        raise ValueError("GLB and source mesh array dimensions differ")
    geometry = {
        "vertex_count": len(positions), "triangle_count": len(indices) // 3,
        "indices_equal": bool(np.array_equal(indices, np.asarray(mesh["indices"]))),
        "max_vertex_error_mm": float(np.max(np.abs(positions_mm - source_positions))),
        "max_normal_error": float(np.max(np.abs(normals_original - source_normals))),
        "nominal_parameters_match": glb["extras"]["nominalParametersMM"] == expected_parameters,
        "source_hash_matches": glb["extras"]["sourceSHA256"] == sha256(mesh_data),
        "comparison_arithmetic": "float32 stored GLB coordinates promoted to float64 before inverse rotation and m-to-mm scaling",
    }
    result["glb_geometry"] = geometry
    checks["glb_header"] = header["magic"] == "glTF" and header["version"] == 2 and header["declared_length_matches"]
    checks["glb_single_triangle_mesh"] = len(glb["meshes"]) == 1 and len(glb["meshes"][0]["primitives"]) == 1 and primitive.get("mode", 4) == 4
    checks["glb_counts_match_source"] = len(positions) == len(source_positions) and len(indices) == len(mesh["indices"])
    checks["glb_indices_equal"] = geometry["indices_equal"]
    checks["glb_nominal_parameters_match"] = geometry["nominal_parameters_match"]
    checks["glb_source_hash_matches"] = geometry["source_hash_matches"]
    # Representation tolerances only, deliberately not machining tolerances.
    checks["glb_float32_coordinates_match"] = geometry["max_vertex_error_mm"] <= 0.00001
    checks["glb_float32_normals_match"] = geometry["max_normal_error"] <= 0.000001

    with fitz.open(stream=inputs.read(f"{DELIVERY}/M30C_Rev_A5_D1_Drawings.pdf"), filetype="pdf") as pdf:
        pdf_text = "\n".join(page.get_text() for page in pdf)
        result["pdf_pages"] = len(pdf)
    # Retain the initial audit's evidence-line field; matches require human context.
    # For example the old Ø3 reference circle is intentional, not a failed check.
    pattern = re.compile(r"125|6\.8|89|Rev A\.4|Ø3|Φ3|φ3|82\.5|76\.5|0\.5")
    result["pdf_legacy_token_lines"] = [line for line in pdf_text.splitlines() if pattern.search(line)]
    result["pdf_text_sha256"] = sha256(pdf_text.encode("utf-8"))
    checks["pdf_8_pages"] = result["pdf_pages"] == 8
    checks["pdf_text_revision"] = "Rev A.5" in pdf_text and "Rev A.4" not in pdf_text
    checks["pdf_text_dimensions"] = all(token in pdf_text for token in ("88.7", "76.5", "82.5", "124", "104", "弧槽"))

    script_path = Path(__file__).resolve()
    if script_path.is_relative_to(root):
        inputs.read(script_path.relative_to(root).as_posix())
    else:
        result["audit_script"] = {"path": str(script_path), "sha256": sha256(script_path.read_bytes())}
    result["inputs"] = list(inputs.records.values())
    result["checks"] = checks
    result["summary"] = {
        "passed": all(checks.values()), "check_count": len(checks),
        "failed_checks": [name for name, passed in checks.items() if not passed],
        "scope": "Source bytes and current delivery consistency; no new photo measurement, CAD solve, browser run, or physical fit validation.",
    }
    return result, pdf_text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="Repository root (default: parent of tools/)")
    parser.add_argument("--output", type=Path, default=Path("tmp/audit-20261214/trace_artifact_checks.json"), help="JSON output; relative paths are rooted in the repository")
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output if args.output.is_absolute() else root / args.output
    output = output.resolve()
    pdf_output = output.parent / "a5_pdf_text.txt"
    # Prevent the output option from overwriting any source or frozen input.
    for target in (output, pdf_output):
        if any(target.is_relative_to(root / directory) for directory in ("materials", "deliverables", "cad", "tools")):
            parser.error("Output must be outside materials/, deliverables/, cad/ and tools/.")
    if output == pdf_output:
        parser.error("JSON output cannot be named a5_pdf_text.txt.")
    try:
        result, pdf_text = audit(root)
    except (OSError, ValueError, KeyError, IndexError, struct.error, zipfile.BadZipFile) as exc:
        print(f"Audit could not complete: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pdf_output.write_text(pdf_text, encoding="utf-8")
    status = "PASS" if result["summary"]["passed"] else "FAIL"
    print(f"{status}: {result['summary']['check_count']} checks; output {output}")
    if not result["summary"]["passed"]:
        print("Failed: " + ", ".join(result["summary"]["failed_checks"]))
    return 0 if result["summary"]["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
