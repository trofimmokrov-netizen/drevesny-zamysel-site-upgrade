"""Author and export the stair configurator's eased solid wood tread in Blender."""

import argparse
import json
import math
from pathlib import Path
import struct
import sys

import bpy


WIDTH, THICKNESS, DEPTH = 0.900, 0.055, 0.280
END_RADIUS = 0.0014
WEB_SIZE = (WIDTH, THICKNESS, DEPTH)
SITE_ROOT = Path(__file__).resolve().parents[2]


def cross_section():
    """Return a counterclockwise profile in YZ, with the nosing toward -Y."""
    back, top = DEPTH / 2, THICKNESS / 2
    corners = (
        (back, -top, 0.0018, -90, 0, 3),
        (back, top, 0.0025, 0, 90, 4),
        (-back, top, 0.0070, 90, 180, 7),
        (-back, -top, 0.0031, 180, 270, 5),
    )
    profile = []
    for y, z, radius, start, stop, segments in corners:
        cy = y - math.copysign(radius, y)
        cz = z - math.copysign(radius, z)
        for index in range(segments + 1):
            angle = math.radians(start + (stop - start) * index / segments)
            ny, nz = math.cos(angle), math.sin(angle)
            profile.append((cy + radius * ny, cz + radius * nz, ny, nz))
    return profile


def create_tread():
    profile = cross_section()
    profile_size = len(profile)
    distances = [0.0]
    for index, point in enumerate(profile):
        next_point = profile[(index + 1) % profile_size]
        distances.append(distances[-1] + math.dist(point[:2], next_point[:2]))
    perimeter = distances[-1]

    vertices, normals = [], []
    cap_steps = 4
    for side in (-1, 1):
        samples = range(cap_steps, -1, -1) if side < 0 else range(cap_steps + 1)
        for index in samples:
            angle = math.pi / 2 * index / cap_steps
            sine, cosine = math.sin(angle), math.cos(angle)
            x = side * (WIDTH / 2 - END_RADIUS * (1 - sine))
            inset = END_RADIUS * (1 - cosine)
            for y, z, ny, nz in profile:
                vertices.append((x, y - inset * ny, z - inset * nz))
                normals.append((side * sine, cosine * ny, cosine * nz))

    faces, face_uvs = [], []
    ring_count = 2 * (cap_steps + 1)
    for ring in range(ring_count - 1):
        for index in range(profile_size):
            next_index = (index + 1) % profile_size
            face = (ring * profile_size + index, ring * profile_size + next_index,
                    (ring + 1) * profile_size + next_index, (ring + 1) * profile_size + index)
            faces.append(face)
            u, next_u = distances[index] / perimeter, distances[index + 1] / perimeter
            face_uvs.append([(along, vertices[vertex][0] / WIDTH + 0.5)
                             for vertex, along in zip(face, (u, next_u, next_u, u))])

    far_end = (ring_count - 1) * profile_size
    caps = (tuple(reversed(range(profile_size))), tuple(range(far_end, far_end + profile_size)))
    faces.extend(caps)
    for cap in caps:
        face_uvs.append([(vertices[index][1] / DEPTH + 0.5, vertices[index][2] / THICKNESS + 0.5)
                         for index in cap])

    mesh = bpy.data.meshes.new("Ступень с закруглёнными кромками")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="Древесина вдоль ширины")
    for face, coords in zip(mesh.polygons, face_uvs):
        face.use_smooth = True
        for loop_index, coord in zip(face.loop_indices, coords):
            uv.data[loop_index].uv = coord
    mesh.normals_split_custom_set_from_vertices(normals)

    obj = bpy.data.objects.new("Дубовая ступень · мягкий носик", mesh)
    bpy.context.collection.objects.link(obj)
    obj["front_direction"] = "Blender -Y"
    obj["web_size_m"] = list(WEB_SIZE)

    wood = bpy.data.materials.new("Дуб · базовая отделка")
    wood.diffuse_color = (0.32, 0.16, 0.064, 1)
    wood.use_nodes = True
    shader = wood.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = wood.diffuse_color
    shader.inputs["Roughness"].default_value = 0.49
    image_path = SITE_ROOT / "assets/images/blender/wood/natural-oak-base-color.webp"
    if image_path.is_file():
        image = bpy.data.images.load(str(image_path))
        image.pack()
        texture = wood.node_tree.nodes.new("ShaderNodeTexImage")
        texture.image = image
        wood.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    obj.data.materials.append(wood)
    return obj


def read_glb(path):
    content = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", content)
    if (magic, version, length) != (b"glTF", 2, len(content)):
        raise ValueError("Expected a complete glTF 2.0 binary")
    chunks = {}
    offset = 12
    while offset < length:
        size, kind = struct.unpack_from("<I4s", content, offset)
        offset += 8
        chunks[kind] = content[offset:offset + size]
        offset += size
    return json.loads(chunks[b"JSON"]), chunks[b"BIN\0"]


def accessor(document, binary, index):
    specification = document["accessors"][index]
    view = document["bufferViews"][specification["bufferView"]]
    component = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[specification["componentType"]]
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[specification["type"]]
    record = struct.Struct("<" + component * width)
    stride = view.get("byteStride", record.size)
    offset = view.get("byteOffset", 0) + specification.get("byteOffset", 0)
    values = [value for row in range(specification["count"])
              for value in record.unpack_from(binary, offset + row * stride)]
    return [round(value, 7) for value in values] if component == "f" else values


def export_browser_geometry(glb_path, browser_path):
    document, binary = read_glb(glb_path)
    if len(document["meshes"]) != 1 or len(document["meshes"][0]["primitives"]) != 1:
        raise ValueError("Expected exactly one tread primitive")
    primitive = document["meshes"][0]["primitives"][0]
    attributes = primitive["attributes"]
    positions = accessor(document, binary, attributes["POSITION"])
    for axis, dimension in enumerate(WEB_SIZE):
        values = positions[axis::3]
        if not (math.isclose(min(values), -dimension / 2, abs_tol=0.00001)
                and math.isclose(max(values), dimension / 2, abs_tol=0.00001)):
            raise ValueError("Exported axes or bounds differ from the configurator contract")
    geometry = {
        "size": list(WEB_SIZE),
        "positions": positions,
        "normals": accessor(document, binary, attributes["NORMAL"]),
        "uvs": accessor(document, binary, attributes["TEXCOORD_0"]),
        "indices": accessor(document, binary, primitive["indices"]),
    }
    browser_path.write_text(json.dumps(geometry, separators=(",", ":"), allow_nan=False) + "\n",
                            encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, required=True, help="Destination of the editable .blend")
    parser.add_argument("--models-dir", type=Path, default=SITE_ROOT / "assets/models/stairs")
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    source = options.scene.resolve()
    destination = options.models_dir.resolve()
    source.parent.mkdir(parents=True, exist_ok=True)
    destination.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    tread = create_tread()
    bpy.context.view_layer.objects.active = tread
    tread.select_set(True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    bpy.ops.wm.save_as_mainfile(filepath=str(source), compress=True)

    glb_path = destination / "stair-tread.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path), export_format="GLB", use_selection=True,
        export_yup=True, export_animations=False, export_materials="NONE",
    )
    browser_path = destination / "stair-tread.json"
    export_browser_geometry(glb_path, browser_path)
    print(f"TREAD {source} | {glb_path} | {browser_path}")


if __name__ == "__main__":
    main()
