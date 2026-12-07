"""Bake a repeatable, flat-sawn honey oak finish with Blender 5.3."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np


_SLUG = "warm-oak"
_SIZE = 768
_DETAIL_SIZE = 384
_SITE = Path(__file__).resolve().parents[2]
_TILE_WIDTH, _TILE_LENGTH = 0.42, 0.86
_KINDS = ("base-color", "roughness", "normal")


def _value_noise(rng, u, v, columns, rows, shift=0.0):
    lattice = rng.uniform(-1, 1, (rows, columns)).astype(np.float32)
    x, y = (u + shift) * columns, v * rows
    floor_x, floor_y = np.floor(x), np.floor(y)
    sx, sy = x - floor_x, y - floor_y
    sx, sy = sx * sx * (3 - 2 * sx), sy * sy * (3 - 2 * sy)
    left, bottom = floor_x.astype(np.int32) % columns, floor_y.astype(np.int32) % rows
    right, top = (left + 1) % columns, (bottom + 1) % rows
    low = lattice[bottom, left] * (1 - sx) + lattice[bottom, right] * sx
    high = lattice[top, left] * (1 - sx) + lattice[top, right] * sx
    return low * (1 - sy) + high * sy


def _rolloff(axis, margin, blend):
    span = np.minimum(axis, 1 - axis)
    weight = np.clip((span - margin) / blend, 0, 1)
    return weight * weight * (3 - 2 * weight)


def _normal_map(relief):
    # 0.55 mm maximum relief scale; shortest physical tile axis needs the
    # steepest normal correction. Binary maps use tangent space, +Y up.
    size = relief.shape[0]
    dx = (np.roll(relief, 1, axis=1) - np.roll(relief, -1, axis=1)) * (0.00055 * size / (2 * _TILE_WIDTH))
    dy = (np.roll(relief, 1, axis=0) - np.roll(relief, -1, axis=0)) * (0.00055 * size / (2 * _TILE_LENGTH))
    magnitude = np.sqrt(1 + dx * dx + dy * dy)
    return 0.5 + 0.5 * np.stack((dx / magnitude, dy / magnitude, 1 / magnitude), axis=-1)


def generate_maps(seed):
    """Return linear data maps and an sRGB albedo sampled across a 42 × 86 cm tile."""
    rng = np.random.default_rng(seed)
    axis = (np.arange(_SIZE, dtype=np.float32) + 0.5) / _SIZE
    u, v = axis[None, :], axis[:, None]
    broad = _value_noise(rng, u, v, 4, 3)
    waves = _value_noise(rng, u, v, 9, 6)
    angle = rng.uniform(-np.pi, np.pi)
    flow = 0.013 * np.sin(2 * np.pi * v + angle) + 0.021 * broad + 0.008 * waves

    # The radius of an off-centre cut through a tapering log forms the nested
    # arches of a flat-sawn board. A smooth edge window blends into the rift
    # grain before the tile borders, allowing full repeats in both directions.
    distance = u - (0.48 + 0.045 * np.cos(2 * np.pi * v + angle)) + 0.38 * flow
    depth = 0.054 + 0.010 * waves
    radius = np.sqrt(distance * distance + depth * depth) - depth
    plain_phase = u + flow
    arc_phase = 0.48 + 0.79 * radius + 0.34 * (v - 0.50) + 0.019 * broad
    figure = _rolloff(u, 0.055, 0.25) * _rolloff(v, 0.067, 0.20)
    offset = flow + figure * (arc_phase - plain_phase)
    density = _value_noise(rng, u, v, 19, 7, offset)
    rings = 29 * (u + offset) + 0.21 * density
    band = 0.5 + 0.5 * np.cos(2 * np.pi * rings)
    earlywood = band ** 5
    latewood = (1 - band) ** 2
    ribbon = _value_noise(rng, u, v, 56, 12, offset)
    pore_field = _value_noise(rng, u, v, 234, 81, offset)
    pores = np.clip((pore_field - 0.13) / 0.87, 0, 1) ** 2 * (0.42 + 0.58 * earlywood)
    rays = np.clip(_value_noise(rng, u, v, 37, 127, 0.22 * flow) - 0.44, 0, 1) ** 1.4

    figure_tone = 1 + 0.14 * broad + 0.12 * ribbon - 0.20 * earlywood - 0.30 * pores + 0.08 * rays
    tint = np.stack((0.748 + 0.054 * latewood, 0.552 + 0.016 * density, 0.307 - 0.022 * latewood), axis=-1)
    color = np.clip(figure_tone[..., None] * tint, 0.065, 0.97)
    rough = np.clip(0.35 + 0.05 * ribbon + 0.14 * pores + 0.036 * earlywood, 0.24, 0.57)
    relief = 0.12 * ribbon - 0.31 * pores - 0.12 * earlywood + 0.045 * rays
    return {
        "base-color": color,
        "roughness": np.repeat(rough[..., None], 3, axis=-1),
        "normal": _normal_map(relief),
    }


def _half_size(channel, kind):
    decreased = channel.reshape(_DETAIL_SIZE, 2, _DETAIL_SIZE, 2, 3).mean(axis=(1, 3))
    if kind == "normal":
        direction = decreased * 2 - 1
        decreased = 0.5 + 0.5 * direction / np.linalg.norm(direction, axis=-1, keepdims=True)
    return decreased


def _image(bpy, name, data, kind):
    height, width, _ = data.shape
    image = bpy.data.images.new(name, width, height, alpha=False)
    image.colorspace_settings.name = "sRGB" if kind == "base-color" else "Non-Color"
    pixels = np.ones((height, width, 4), dtype=np.float32)
    pixels[..., :3] = data
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    return image


def _save_map(image, destination, format_name, quality=None):
    previous_format = image.file_format
    try:
        image.file_format = format_name
        if quality is None:
            image.save(filepath=str(destination), save_copy=True)
        else:
            image.save(filepath=str(destination), quality=quality, save_copy=True)
    finally:
        image.file_format = previous_format


def _pack_material(bpy, maps, material_name="Oak | Honey oil on flat-sawn oak",
                   diffuse_color=(0.43, 0.25, 0.08)):
    material = bpy.data.materials.new(material_name)
    material.use_nodes = True
    material.diffuse_color = (*diffuse_color, 1)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Coat Weight"].default_value = 0.13
    shader.inputs["Coat Roughness"].default_value = 0.34
    sockets = {}
    for index, (kind, image) in enumerate(maps.items()):
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = image
        texture.label = kind
        texture.extension = "REPEAT"
        texture.location = (-590, 280 - index * 295)
        sockets[kind] = texture.outputs["Color"]
    links.new(sockets["base-color"], shader.inputs["Base Color"])
    links.new(sockets["roughness"], shader.inputs["Roughness"])
    normal = nodes.new("ShaderNodeNormalMap")
    normal.location = (-290, -100)
    normal.inputs["Strength"].default_value = 0.62
    links.new(sockets["normal"], normal.inputs["Color"])
    links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    return material


def _studio_sample(bpy, material, title="Honey oak", cut="Flat-sawn"):
    from mathutils import Vector

    def aim(obj, point):
        obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()

    def area(name, location, energy, size, color):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.size, light.color = energy, size, color
        obj = bpy.data.objects.new(name, light)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = location
        aim(obj, (0, 0, 0))

    scene = bpy.context.scene
    world_name = "Neutral oak sample environment" if title == "Honey oak" else f"{title} sample environment"
    scene.world = bpy.data.worlds.new(world_name)
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.34, 0.38, 0.48, 1)
    background.inputs["Strength"].default_value = 0.47
    scene.unit_settings.system = "METRIC"
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.011))
    sample = bpy.context.object
    sample.name = f"{title} | {cut} workshop sample" if cut else f"{title} | Workshop sample"
    sample.data.materials.append(material)
    sample.dimensions = (_TILE_WIDTH, 0.66, 0.022)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    uv = sample.data.uv_layers.active
    for polygon in sample.data.polygons:
        for loop_index in polygon.loop_indices:
            vertex = sample.data.vertices[sample.data.loops[loop_index].vertex_index]
            x, y, z = vertex.co
            u, v = 0.5 + x / _TILE_WIDTH, 0.5 + y / _TILE_LENGTH
            if abs(polygon.normal.x) > 0.5:
                u += (0.011 - z) / _TILE_WIDTH
            elif abs(polygon.normal.y) > 0.5:
                v += (0.011 - z) / _TILE_LENGTH
            uv.data[loop_index].uv = (u, v)
    bevel = sample.modifiers.new("Rounded sample edge", "BEVEL")
    bevel.width, bevel.segments = 0.003, 4
    bevel.harden_normals = True
    sample.modifiers.new("Planar oiled faces", "WEIGHTED_NORMAL")

    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -0.003))
    floor = bpy.context.object
    floor.name = "Studio | Matte sample backing"
    backing = bpy.data.materials.new("Neutral medium-gray backing")
    backing.diffuse_color = (0.19, 0.175, 0.16, 1)
    floor.data.materials.append(backing)
    area("Large key", (-0.8, -0.3, 1.38), 56, 1.3, (1.0, 0.98, 0.94))
    area("Raking fill", (0.8, 0.24, 0.80), 20, 0.96, (0.87, 0.94, 1.0))
    camera_data = bpy.data.cameras.new(f"{title} | Material study")
    camera_data.type, camera_data.ortho_scale = "ORTHO", 0.87
    camera = bpy.data.objects.new(camera_data.name, camera_data)
    scene.collection.objects.link(camera)
    camera.location = (0.28, -0.48, 1.14)
    aim(camera, (0, 0, 0))
    scene.camera = camera
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.resolution_percentage = 100


def _settings():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", type=Path, required=True, help="Local library outside the website")
    parser.add_argument("--web-dir", type=Path, default=_SITE / "assets/images/blender/wood")
    parser.add_argument("--seed", type=int, default=6146)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def bake_finish(*, slug, title, maps, private_dir, web_dir, cut=None, material_name=None,
                diffuse_color=(0.43, 0.25, 0.08)):
    """Pack a Blender sample and publish matching 768px base and 384px detail WebP maps."""
    import bpy

    private = Path(private_dir).resolve()
    if private.is_relative_to(_SITE):
        raise ValueError("Editable sources must be kept outside the website")
    sources = private / "renders" / "wood-finishes" / slug
    scenes = private / "scenes"
    web = Path(web_dir).resolve()
    for directory in (sources, scenes, web):
        directory.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    packed = {}
    with TemporaryDirectory(prefix=f"{slug}-", dir=web) as temporary:
        staged = Path(temporary)
        for kind in _KINDS:
            data = maps[kind]
            image = _image(bpy, f"{title} · {kind}", data, kind)
            _save_map(image, sources / f"{slug}-{kind}.png", "PNG")
            image.pack()
            packed[kind] = image
            if kind == "base-color":
                export_image = image
            else:
                export_image = _image(bpy, f"{title} web · {kind}", _half_size(data, kind), kind)
            target = staged / f"{slug}-{kind}.webp"
            quality = {"base-color": 86, "roughness": 84, "normal": 93}[kind]
            _save_map(export_image, target, "WEBP", quality)
            if export_image != image:
                bpy.data.images.remove(export_image)
            print(f"{kind}: {target.stat().st_size} bytes", flush=True)

        material = _pack_material(bpy, packed, material_name or title, diffuse_color)
        _studio_sample(bpy, material, title, cut)
        bpy.ops.wm.save_as_mainfile(filepath=str(scenes / f"{slug}.blend"), compress=True)
        for target in staged.glob("*.webp"):
            target.replace(web / target.name)


def main():
    arguments = _settings()
    bake_finish(
        slug=_SLUG, title="Honey oak", maps=generate_maps(arguments.seed),
        private_dir=arguments.private_dir, web_dir=arguments.web_dir,
        cut="Flat-sawn", material_name="Oak | Honey oil on flat-sawn oak",
    )


if __name__ == "__main__":
    main()
