"""Export editable Blender table supports and a compact WebGL geometry pack."""

import argparse
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix, Quaternion, Vector


_WIDTH = 0.72
_HEIGHT = 0.68
_DEPTH = 0.07
_BASES = ("Base_U", "Base_X")
_STEEL = "Steel | Graphite powder coat"
_FOOT = "Foot | Rubber glide"
_SITE = Path(__file__).resolve().parents[2]


def _material(name, color, roughness, metallic=0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return material


def _prism(root, name, outline, depth, material, edge=0.002):
    count = len(outline)
    vertices = [(x, y, z) for y in (-depth / 2, depth / 2) for x, z in outline]
    faces = [tuple(range(count)), tuple(reversed(range(count, 2 * count)))]
    for i in range(count):
        j = (i + 1) % count
        faces.append((i, i + count, j + count, j))

    mesh = bpy.data.meshes.new(f"{name} profile")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    root.users_collection[0].objects.link(obj)
    obj.parent = root
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    bevel = obj.modifiers.new("Millimetre-scale edge radius", "BEVEL")
    bevel.width = edge
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    bevel.harden_normals = True
    normals = obj.modifiers.new("Planar stock and soft edges", "WEIGHTED_NORMAL")
    normals.keep_sharp = True
    return obj


def _plate(root, name, center, width, bottom, top, depth, material, edge=0.0014):
    left = center - width / 2
    right = center + width / 2
    outline = ((left, bottom), (right, bottom), (right, top), (left, top))
    return _prism(root, name, outline, depth, material, edge)


def _frame_u(root, steel, rubber):
    _plate(root, "U | welded lower rail", 0, _WIDTH, 0.014, 0.071, 0.059, steel)
    for side, sign in (("left", -1), ("right", 1)):
        _plate(root, f"U | {side} upright tube", sign * 0.331, 0.058, 0.068, 0.672, 0.058, steel)
        _plate(root, f"U | {side} tabletop bracket", sign * 0.313, 0.094,
               0.671, _HEIGHT, _DEPTH, steel, edge=0.001)
        _plate(root, f"U | {side} levelling pad", sign * 0.322, 0.048, 0.0, 0.015, 0.058, rubber)


def _frame_x(root, steel, rubber):
    span = 0.309
    low, high = 0.023, 0.667
    slope = 2 * span / (high - low)
    half_tube_x = 0.5 * 0.046 * (1 + slope * slope) ** 0.5

    def crossing(offset, edge):
        # The two shorter tubes end at the continuous tube's side walls.
        z = low + (2 * span + offset - edge) / (2 * slope)
        return span - slope * (z - low) + offset, z

    _prism(root, "X | through diagonal", (
        (-span - half_tube_x, low), (-span + half_tube_x, low),
        (span + half_tube_x, high), (span - half_tube_x, high),
    ), 0.055, steel)
    _prism(root, "X | lower mitred diagonal", (
        (span - half_tube_x, low), (span + half_tube_x, low),
        crossing(half_tube_x, half_tube_x), crossing(-half_tube_x, half_tube_x),
    ), 0.055, steel)
    _prism(root, "X | upper mitred diagonal", (
        crossing(-half_tube_x, -half_tube_x), crossing(half_tube_x, -half_tube_x),
        (-span + half_tube_x, high), (-span - half_tube_x, high),
    ), 0.055, steel)
    for side, sign in (("left", -1), ("right", 1)):
        _plate(root, f"X | {side} tabletop bracket", sign * 0.314, 0.092,
               0.666, _HEIGHT, _DEPTH, steel)
        _plate(root, f"X | {side} steel foot plate", sign * 0.314, 0.092,
               0.012, 0.024, 0.069, steel)
        _plate(root, f"X | {side} levelling pad", sign * 0.317, 0.075, 0.0, 0.013, 0.064, rubber)


def _read_glb(path):
    contents = path.read_bytes()
    magic, version, byte_length = struct.unpack_from("<4sII", contents)
    if magic != b"glTF" or version != 2 or byte_length != len(contents):
        raise ValueError(f"Invalid GLB header in {path}")
    json_length, json_type = struct.unpack_from("<I4s", contents, 12)
    if json_type != b"JSON":
        raise ValueError("The first GLB chunk must contain JSON")
    metadata = json.loads(contents[20:20 + json_length])
    binary_offset = 20 + json_length
    binary_length, binary_type = struct.unpack_from("<I4s", contents, binary_offset)
    if binary_type != b"BIN\0" or binary_offset + 8 + binary_length != len(contents):
        raise ValueError("The GLB geometry must be stored in its binary chunk")
    return metadata, contents[binary_offset + 8:]


def _read_accessor(gltf, binary, number):
    accessor = gltf["accessors"][number]
    view = gltf["bufferViews"][accessor["bufferView"]]
    if "sparse" in accessor or accessor.get("normalized") or view["buffer"] != 0:
        raise ValueError("Expected plain, uncompressed GLB geometry")
    component = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[accessor["componentType"]]
    count = {"SCALAR": 1, "VEC3": 3}[accessor["type"]]
    packed = struct.Struct("<" + component * count)
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride", packed.size)
    return [packed.unpack_from(binary, offset + i * stride) for i in range(accessor["count"])]


def _node_matrix(node):
    if "matrix" in node:
        values = node["matrix"]
        return Matrix(tuple(tuple(values[c * 4 + r] for c in range(4)) for r in range(4)))
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    return Matrix.LocRotScale(
        Vector(node.get("translation", (0, 0, 0))),
        Quaternion((w, x, y, z)),
        Vector(node.get("scale", (1, 1, 1))),
    )


def _pack_points(points):
    return [round(component, 5) or 0 for point in points for component in point]


def _parts(gltf, binary, index, parent_matrix):
    node = gltf["nodes"][index]
    matrix = parent_matrix @ _node_matrix(node)
    if "mesh" in node:
        normal_matrix = matrix.to_3x3().inverted().transposed()
        for primitive in gltf["meshes"][node["mesh"]]["primitives"]:
            if primitive.get("mode", 4) != 4:
                raise ValueError("The showroom accepts triangle meshes")
            attributes = primitive["attributes"]
            positions = [matrix @ Vector(p) for p in _read_accessor(gltf, binary, attributes["POSITION"])]
            normals = [(normal_matrix @ Vector(n)).normalized()
                       for n in _read_accessor(gltf, binary, attributes["NORMAL"])]
            indices = [i for (i,) in _read_accessor(gltf, binary, primitive["indices"])]
            material = gltf["materials"][primitive["material"]]["name"]
            surface = {_STEEL: "steel", _FOOT: "foot"}[material]
            yield {
                "positions": _pack_points(positions),
                "normals": _pack_points(normals),
                "indices": indices,
                "surface": surface,
            }
    for child in node.get("children", ()):
        yield from _parts(gltf, binary, child, matrix)


def _browser_pack(glb):
    gltf, binary = _read_glb(glb)
    scene = gltf["scenes"][gltf.get("scene", 0)]
    roots = {gltf["nodes"][index]["name"]: index for index in scene["nodes"]}
    result = {}
    for name in _BASES:
        parts = list(_parts(gltf, binary, roots[name], Matrix.Identity(4)))
        points = [part["positions"][i:i + 3] for part in parts for i in range(0, len(part["positions"]), 3)]
        lower = [min(point[axis] for point in points) for axis in range(3)]
        upper = [max(point[axis] for point in points) for axis in range(3)]
        if lower != [-_WIDTH / 2, 0, -_DEPTH / 2] or upper != [_WIDTH / 2, _HEIGHT, _DEPTH / 2]:
            raise ValueError(f"{name} has unexpected contact planes: {lower} to {upper}")
        if {part["surface"] for part in parts} != {"steel", "foot"}:
            raise ValueError(f"{name} must preserve steel and foot materials")
        result[name] = {
            "parts": parts,
            "bounds": {"width": _WIDTH, "height": _HEIGHT, "depth": _DEPTH, "min": lower, "max": upper},
        }
    return result


def _arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", type=Path, required=True, help="Local library outside the website")
    parser.add_argument("--web-dir", type=Path, default=_SITE / "stoly-iz-epoksidnoy-smoly/assets/models")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def main():
    args = _arguments()
    private = args.private_dir.resolve()
    if private.is_relative_to(_SITE):
        raise ValueError("Editable sources must be kept outside the website")
    web = args.web_dir.resolve()
    scenes = private / "scenes"
    scenes.mkdir(parents=True, exist_ok=True)
    web.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "METERS"
    steel = _material(_STEEL, (0.029, 0.033, 0.035), 0.40, 0.48)
    rubber = _material(_FOOT, (0.009, 0.010, 0.010), 0.82)
    roots = {}
    for name, builder in zip(_BASES, (_frame_u, _frame_x), strict=True):
        collection = bpy.data.collections.new(f"Table support | {name}")
        scene.collection.children.link(collection)
        root = bpy.data.objects.new(name, None)
        collection.objects.link(root)
        roots[name] = root
        builder(root, steel, rubber)

    # Lay the two editable alternatives beside one another in the source.
    # The published GLB uses their shared local origin for runtime placement.
    roots["Base_X"].location.x = 0.95
    bpy.ops.wm.save_as_mainfile(filepath=str(scenes / "table-bases.blend"), compress=True)
    roots["Base_X"].location.x = 0
    bpy.context.view_layer.update()

    destination = web / "table-bases.glb"
    with TemporaryDirectory(prefix="table-bases-", dir=web) as temporary:
        staged_glb = Path(temporary) / destination.name
        bpy.ops.export_scene.gltf(
            filepath=str(staged_glb), export_format="GLB", export_apply=True,
            export_yup=True, export_normals=True, export_texcoords=False, export_animations=False,
        )
        pack = _browser_pack(staged_glb)
        encoded = json.dumps(pack, separators=(",", ":"), allow_nan=False).encode("utf-8")
        if len(encoded) > 130_000:
            raise ValueError(f"The table support geometry exceeds its 130 KB web budget: {len(encoded)} bytes")
        staged_json = Path(temporary) / "table-bases.json"
        staged_json.write_bytes(encoded)
        staged_glb.replace(destination)
        staged_json.replace(web / staged_json.name)
    for name, base in pack.items():
        triangles = sum(len(part["indices"]) // 3 for part in base["parts"])
        print(f"{name}: {len(base['parts'])} parts, {triangles} triangles, bounds {base['bounds']}", flush=True)
    print(f"GLB: {destination.stat().st_size} bytes, WebGL pack: {len(encoded)} bytes", flush=True)


if __name__ == "__main__":
    main()
