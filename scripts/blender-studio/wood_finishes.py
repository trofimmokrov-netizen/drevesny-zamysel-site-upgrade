"""Periodic wood maps, packed Blender materials, and editable finish samples."""

from dataclasses import dataclass
from math import radians
from pathlib import Path

import bpy
import numpy as np


@dataclass(frozen=True)
class Finish:
    name: str
    color: tuple[float, float, float]
    rings: int
    course: float
    rays: float
    pores: float
    roughness: float
    gamma: float
    phase: int


FINISHES = {
    "natural-oak": Finish("Natural oak", (0.65, 0.47, 0.285), 31, 0.93, 0.26, 0.34, 0.39, 1.24, 21),
    "american-walnut": Finish("American walnut", (0.46, 0.292, 0.177), 46, 1.18, 0.02, 0.16, 0.32, 1.55, 74),
    "smoked-oak": Finish("Smoked oak", (0.345, 0.246, 0.188), 35, 0.81, 0.165, 0.33, 0.43, 1.48, 47),
}
_MAPS = ("base-color", "roughness", "normal")
_TILE_WIDTH = 0.42
_TILE_LENGTH = 0.86


def _texture_settings(config):
    size = int(config.get("texture_resolution", 768))
    if not 256 <= size <= 2048:
        raise ValueError("texture_resolution must be between 256 and 2048")
    return size, int(config.get("seed", 2026))


def _finishes(config):
    chosen = config.get("finishes", tuple(FINISHES))
    if not isinstance(chosen, (list, tuple)) or not chosen:
        raise ValueError("finishes must be a non-empty list of finish names")
    if len(set(chosen)) != len(chosen) or any(slug not in FINISHES for slug in chosen):
        raise ValueError(f"Select distinct finishes from {', '.join(FINISHES)}")
    return tuple(chosen)


def _wood_noise(rng, size, columns, rows, offsets=None):
    """Interpolate a wrapped lattice with optional directional grain displacement."""
    lattice = rng.uniform(-1.0, 1.0, (rows, columns)).astype(np.float32)
    sample = (np.arange(size, dtype=np.float32) + 0.5) / size
    u = sample[None, :] if offsets is None else sample[None, :] + offsets
    x, y = u * columns, sample[:, None] * rows
    left = np.floor(x).astype(np.int32)
    bottom = np.floor(y).astype(np.int32)
    sx, sy = x - left, y - bottom
    sx, sy = sx * sx * (3 - 2 * sx), sy * sy * (3 - 2 * sy)
    right, top = (left + 1) % columns, (bottom + 1) % rows
    left, bottom = left % columns, bottom % rows
    low = lattice[bottom, left] * (1 - sx) + lattice[bottom, right] * sx
    high = lattice[top, left] * (1 - sx) + lattice[top, right] * sx
    return (low * (1 - sy) + high * sy).astype(np.float32)


def _periodic_distance(samples, centre):
    return (samples - centre + 0.5) % 1 - 0.5


def _normal_map(surface):
    # Derivatives wrap at both borders, retaining the grain under texture repetition.
    dz_x = (np.roll(surface, -1, axis=1) - np.roll(surface, 1, axis=1))
    dz_y = (np.roll(surface, -1, axis=0) - np.roll(surface, 1, axis=0))
    half_size = surface.shape[0] / 2
    x = -dz_x * (0.00055 * half_size / _TILE_WIDTH)
    y = -dz_y * (0.00055 * half_size / _TILE_LENGTH)
    length = np.sqrt(1 + x * x + y * y)
    return 0.5 + 0.5 * np.stack((x / length, y / length, 1 / length), axis=-1)


def _wood_maps(finish, size, seed):
    rng = np.random.default_rng((seed + finish.phase) % 2**64)
    sample = (np.arange(size, dtype=np.float32) + 0.5) / size
    u, v = sample[None, :], sample[:, None]
    tau = 2 * np.pi

    broad = _wood_noise(rng, size, 5, 3)
    figure = _wood_noise(rng, size, 9, 4)
    flow = finish.course * (
        0.031 * np.sin(tau * v + rng.uniform(-np.pi, np.pi))
        + 0.022 * broad
        + 0.009 * figure
    )
    knot_u = rng.uniform(0.35, 0.66)
    knot_v = rng.uniform(0.31, 0.61)
    knot_x = _periodic_distance(u, knot_u)
    knot_y = _periodic_distance(v, knot_v) * 0.65
    core = (knot_x / 0.027) ** 2 + (knot_y / 0.018) ** 2
    flow += 0.81 * knot_x * np.exp(-0.17 * core)
    knot_tone = np.exp(-1.2 * core)

    density = _wood_noise(rng, size, 21, 6, flow)
    growth = finish.rings * (u + flow) + 0.22 * density
    wave = 0.5 + 0.5 * np.cos(tau * growth)
    earlywood = wave**5
    latewood = (1 - wave) ** 2
    ribbons = _wood_noise(rng, size, 60, 12, flow)
    fibres = _wood_noise(rng, size, 221, 78, flow)
    vessels = np.clip((fibres - 0.16) / 0.84, 0, 1) ** 2
    # Oak concentrates open pores in the spring band. Walnut is more diffuse.
    vessels *= (0.37 + 0.63 * earlywood) if finish.rays > 0.1 else (0.78 + 0.22 * density)
    rays = np.clip(_wood_noise(rng, size, 29, 171, 0.34 * flow) - 0.4, 0, 1) ** 1.6

    brightness = (
        0.98 + 0.18 * broad + 0.19 * ribbons + 0.07 * density
        - 0.15 * earlywood - finish.pores * vessels - 0.25 * knot_tone + finish.rays * rays
    )
    tint = np.asarray(finish.color, dtype=np.float32)
    hue = np.stack((1 + 0.055 * latewood, 1 - 0.035 * density, 1 - 0.11 * latewood), axis=-1)
    base = np.clip(brightness[..., None] * hue * tint, 0.035, 0.94)
    roughness = np.clip(finish.roughness + 0.055 * ribbons + 0.20 * vessels + 0.025 * earlywood, 0.17, 0.77)
    relief = 0.12 * ribbons - 0.36 * vessels - 0.14 * earlywood + 0.06 * rays
    return {
        "base-color": base,
        "roughness": np.repeat(roughness[..., None], 3, axis=-1),
        "normal": _normal_map(relief),
    }


def _packed_images(slug, size, seed):
    finish = FINISHES[slug]
    stem = f"{finish.name} {size}px seed {seed}"
    images = {kind: bpy.data.images.get(f"{stem} · {kind}") for kind in _MAPS}
    if all(images.values()):
        return images

    rgba = np.ones((size, size, 4), dtype=np.float32)
    for kind, pixels in _wood_maps(finish, size, seed).items():
        if images[kind] is not None:
            continue
        image = bpy.data.images.new(f"{stem} · {kind}", size, size, alpha=False)
        image.colorspace_settings.name = "sRGB" if kind == "base-color" else "Non-Color"
        rgba[..., :3] = pixels
        image.pixels.foreach_set(rgba.ravel())
        image.update()
        image.pack()
        images[kind] = image
    return images


def create_material(finish, config=None):
    """Return a packed, UV-mapped Blender material for a finish slug."""
    config = {} if config is None else config
    specification = FINISHES.get(finish)
    if specification is None:
        raise ValueError(f"Unknown wood finish {finish!r}")
    size, seed = _texture_settings(config)
    name = f"Wood | {specification.name} · {size}px seed {seed}"
    loaded = bpy.data.materials.get(name)
    if loaded is not None:
        return loaded
    images = _packed_images(finish, size, seed)

    material = bpy.data.materials.new(name)
    material.diffuse_color = (*specification.color, 1)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Coat Weight"].default_value = 0.13
    shader.inputs["Coat Roughness"].default_value = 0.34
    textures = {}
    for index, (kind, image) in enumerate(images.items()):
        texture = nodes.new("ShaderNodeTexImage")
        texture.label = kind
        texture.image = image
        texture.extension = "REPEAT"
        texture.location = (-620, 280 - 295 * index)
        textures[kind] = texture

    tone = nodes.new("ShaderNodeGamma")
    tone.label = "Oil finish under studio light"
    tone.location = (-330, 250)
    tone.inputs["Gamma"].default_value = specification.gamma
    links.new(textures["base-color"].outputs["Color"], tone.inputs["Color"])
    links.new(tone.outputs["Color"], shader.inputs["Base Color"])
    links.new(textures["roughness"].outputs["Color"], shader.inputs["Roughness"])
    normals = nodes.new("ShaderNodeNormalMap")
    normals.location = (-330, -210)
    normals.inputs["Strength"].default_value = 0.62
    links.new(textures["normal"].outputs["Color"], normals.inputs["Color"])
    links.new(normals.outputs["Normal"], shader.inputs["Normal"])
    return material


def export_textures(config, directory, maps=_MAPS):
    """Export selected WebP maps. Return the file paths by finish and map type."""
    maps = tuple(maps)
    if not maps or len(set(maps)) != len(maps) or any(kind not in _MAPS for kind in maps):
        raise ValueError(f"Select distinct texture maps from {', '.join(_MAPS)}")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    size, seed = _texture_settings(config)
    result = {}
    for slug in _finishes(config):
        images = _packed_images(slug, size, seed)
        paths = {}
        for kind in maps:
            image = images[kind]
            output = directory / f"{slug}-{kind}.webp"
            previous_format = image.file_format
            try:
                image.file_format = "WEBP"
                image.save(filepath=str(output.resolve()), quality=86 if kind == "base-color" else 100, save_copy=True)
            finally:
                image.file_format = previous_format
            paths[kind] = output
        result[slug] = paths
    return result


def _dimension(config, key, default, minimum, maximum):
    value = float(config.get(key, default))
    if not minimum <= value <= maximum:
        raise ValueError(f"{key} must be between {minimum} and {maximum} metres")
    return value


def _sample(name, material, width, length, thickness, origin, rotation):
    x, y = width / 2, length / 2
    footprint = ((-x, -y), (x, -y), (x, y), (-x, y))
    vertices = [(px, py, z) for z in (0, thickness) for px, py in footprint]
    faces = (
        (3, 2, 1, 0), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    )
    mesh = bpy.data.meshes.new(f"{name} · mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = origin
    obj.rotation_euler.z = rotation
    mesh.materials.append(material)
    uv = mesh.uv_layers.new(name="Lengthwise texture")
    for face in mesh.polygons:
        face.use_smooth = True
        for index in face.loop_indices:
            px, py, pz = mesh.vertices[mesh.loops[index].vertex_index].co
            u, v = 0.5 + px / _TILE_WIDTH, 0.485 + py / _TILE_LENGTH
            if face.index in (2, 4):
                v += (1 if py < 0 else -1) * (thickness - pz) / _TILE_LENGTH
            elif face.index in (3, 5):
                u += (1 if px < 0 else -1) * (thickness - pz) / _TILE_WIDTH
            uv.data[index].uv = (u, v)

    bevel = obj.modifiers.new("Soft rounded sample edge", "BEVEL")
    bevel.width = min(0.0045, thickness * 0.20)
    bevel.segments = 4
    bevel.limit_method = "ANGLE"
    bevel.harden_normals = True
    normals = obj.modifiers.new("Keep large faces flat", "WEIGHTED_NORMAL")
    normals.keep_sharp = True
    return obj


def build(config: dict) -> dict:
    """Build the swatch boards and suggest a view for the shared studio."""
    width = _dimension(config, "board_width", 0.223, 0.15, 0.31)
    length = _dimension(config, "board_length", 0.43, 0.26, 0.57)
    thickness = _dimension(config, "board_thickness", 0.023, 0.014, 0.043)
    slugs = _finishes(config)
    spread = width + 0.038
    objects = []
    for index, slug in enumerate(slugs):
        relative = index - (len(slugs) - 1) / 2
        material = create_material(slug, config)
        obj = _sample(
            f"Sample | {FINISHES[slug].name}", material, width, length, thickness,
            (relative * spread, -relative * 0.038, 0), radians(relative * 3),
        )
        objects.append(obj)

    frame = max((len(slugs) - 1) * spread + width + 0.15, length * 1.64 + 0.1)
    return {
        "objects": objects,
        "target": (0, 0, thickness * 0.5),
        "camera": (0.33 * frame, -0.61 * frame, 1.38 * frame),
        "ortho_scale": frame,
        "detail_offset": (0, 0, thickness),
    }
