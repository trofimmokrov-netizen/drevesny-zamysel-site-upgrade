"""Editable walnut river table with packed textures for Blender and glTF."""

from array import array
from math import cos, exp, pi, sin
from random import Random

import bpy
from mathutils import Vector
from mathutils.noise import noise


_WALNUT = (0.46, 0.30, 0.19)
_PETROL_BLUE = (0.09, 0.29, 0.38)


def _dimension(config, key, default, minimum, maximum):
    value = float(config.get(key, default))
    if not minimum <= value <= maximum:
        raise ValueError(f"{key} must be between {minimum} and {maximum} metres")
    return value


def _tint(config, key, default):
    color = tuple(float(channel) for channel in config.get(key, default))
    if len(color) != 3 or not all(0 <= channel <= 1 for channel in color):
        raise ValueError(f"{key} must contain three sRGB channels between 0 and 1")
    return color


def _wood_sampler(width, length, seed, tint):
    random = Random(seed)
    phase = random.uniform(0, 20)
    knot_centres = [(0.23, 0.40, 0.032), (0.77, 0.68, 0.025)]
    width_scale = width / 0.94
    length_scale = length / 1.94

    def color_at(u, v):
        x, y = u * width_scale, v * length_scale
        drift = (
            0.011 * sin(12 * y + phase + 1.7 * x)
            + 0.011 * noise((5 * x, 1.5 * y, phase))
            + 0.004 * sin(31 * y + 9 * x)
        )
        knot_tone = 0.0
        for knot_x, knot_y, radius in knot_centres:
            dx, dy = u - knot_x, (v - knot_y) * 0.50
            distance = (dx * dx + dy * dy) / (radius * radius)
            if distance < 18:
                # The fibres flow around a dark, elongated knot.
                drift += 1.05 * dx * exp(-0.25 * distance)
                knot_tone += 0.30 * exp(-2.9 * distance)

        fibre = x + drift
        growth = sin(244 * fibre + 1.8 * noise((21 * x, 4 * y, phase)))
        earlywood = max(0.0, growth) ** 4
        band = noise((22 * fibre, 1.6 * y, phase + 1))
        curl = noise((44 * fibre, 16 * y, phase + 2))
        pores = max(0.0, noise((235 * fibre, 49 * y, phase + 4)) - 0.11)
        brightness = max(0.06, 0.95 + 0.31 * band + 0.13 * curl - 0.25 * earlywood - 0.37 * pores - knot_tone)
        return (
            min(1.0, tint[0] * brightness * (1.0 + 0.07 * band)),
            min(1.0, tint[1] * brightness),
            min(1.0, tint[2] * brightness * (0.98 + 0.14 * band)),
        )

    return color_at


def _resin_sampler(seed, tint):
    phase = Random(seed).uniform(1, 25)

    def color_at(u, v):
        flow = 0.12 * sin(15 * v + phase) + 0.09 * noise((u * 2, v * 3, phase))
        cloud = noise((8 * (u + flow), 5 * v, phase + 1))
        eddy = sin(22 * (u + flow) + 12 * v + 3 * cloud)
        shimmer = max(0.0, eddy) ** 5
        depth = 0.73 + 0.23 * cloud + 0.24 * shimmer
        return (
            min(1.0, tint[0] * depth + 0.035 * shimmer),
            min(1.0, tint[1] * depth + 0.055 * shimmer),
            min(1.0, tint[2] * depth + 0.052 * shimmer),
        )

    return color_at


def _texture(name, width, height, sampler):
    image = bpy.data.images.new(name, width, height, alpha=False)
    image.colorspace_settings.name = "sRGB"
    pixels = array("f")
    for row in range(height):
        v = (row + 0.5) / height
        for column in range(width):
            u = (column + 0.5) / width
            pixels.extend((*sampler(u, v), 1.0))
    image.pixels.foreach_set(pixels)
    image.update()
    image.pack()
    return image


def _material(name, base, roughness, metallic=0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*base, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*base, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return material, shader


def _texture_to_surface(material, shader, image, exposure_gamma=1.0):
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    texture = nodes.new("ShaderNodeTexImage")
    texture.label = image.name
    texture.image = image
    texture.location = (-510, 120)
    color = texture.outputs["Color"]
    if exposure_gamma != 1.0:
        # Keep the workshop render saturated under bright softboxes. Export uses
        # the packed sRGB texture, which glTF viewers decode to linear.
        gamma = nodes.new("ShaderNodeGamma")
        gamma.location = (-230, 120)
        gamma.inputs["Gamma"].default_value = exposure_gamma
        links.new(color, gamma.inputs["Color"])
        color = gamma.outputs["Color"]
    links.new(color, shader.inputs["Base Color"])
    return texture


def _materials(width, length, seed, wood_color, resin_color):
    wood_image = _texture(
        "Walnut fibres and pores", 672, 960, _wood_sampler(width, length, seed, wood_color)
    )
    resin_image = _texture("Pigment currents", 256, 512, _resin_sampler(seed, resin_color))

    walnut, walnut_shader = _material("Walnut | oil finish", wood_color, 0.33)
    walnut_texture = _texture_to_surface(walnut, walnut_shader, wood_image, exposure_gamma=1.58)
    walnut_shader.inputs["Coat Weight"].default_value = 0.10
    walnut_shader.inputs["Coat Roughness"].default_value = 0.28
    bump = walnut.node_tree.nodes.new("ShaderNodeBump")
    bump.location = (-170, -130)
    bump.inputs["Strength"].default_value = 0.17
    bump.inputs["Distance"].default_value = 0.00032
    walnut.node_tree.links.new(walnut_texture.outputs["Color"], bump.inputs["Height"])
    walnut.node_tree.links.new(bump.outputs["Normal"], walnut_shader.inputs["Normal"])

    resin, resin_shader = _material("Epoxy | pigmented cast", resin_color, 0.17)
    _texture_to_surface(resin, resin_shader, resin_image, exposure_gamma=1.36)
    resin_shader.inputs["IOR"].default_value = 1.48
    resin_shader.inputs["Transmission Weight"].default_value = 0.27
    resin_shader.inputs["Coat Weight"].default_value = 0.34
    resin_shader.inputs["Coat Roughness"].default_value = 0.19
    pigment = resin.node_tree.nodes.new("ShaderNodeVolumeAbsorption")
    pigment.location = (-170, -170)
    pigment.inputs["Color"].default_value = (0.09, 0.33, 0.48, 1.0)
    pigment.inputs["Density"].default_value = 5.2
    sink = resin.node_tree.nodes.get("Material Output")
    resin.node_tree.links.new(pigment.outputs["Volume"], sink.inputs["Volume"])

    walnut_web, walnut_web_shader = _material("Wood | Walnut", wood_color, 0.37)
    _texture_to_surface(walnut_web, walnut_web_shader, wood_image)
    resin_web, resin_web_shader = _material("Resin | Deep blue", resin_color, 0.21, 0.12)
    _texture_to_surface(resin_web, resin_web_shader, resin_image)
    resin_web_shader.inputs["Coat Weight"].default_value = 0.23

    steel, _ = _material("Steel | graphite powder coat", (0.027, 0.031, 0.033), 0.35, 0.53)
    rubber, _ = _material("Rubber | levelling feet", (0.012, 0.013, 0.014), 0.64)
    web_materials = {walnut.name: walnut_web, resin.name: resin_web}
    return walnut, resin, steel, rubber, web_materials


def _mesh(name, vertices, faces, material, bevel, segments):
    mesh = bpy.data.meshes.new(f"{name} · mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    bevel_modifier = obj.modifiers.new("Soft workshop finish", "BEVEL")
    bevel_modifier.width = bevel
    bevel_modifier.segments = segments
    bevel_modifier.limit_method = "ANGLE"
    bevel_modifier.harden_normals = True
    normals = obj.modifiers.new("Preserve large planar surfaces", "WEIGHTED_NORMAL")
    normals.keep_sharp = True
    return obj


def _stations(width, length, seed):
    phase = Random(seed).uniform(0, pi / 2)
    result = []
    for index in range(81):
        position = index / 80
        y = (position - 0.5) * length
        waves = position * 2 * pi
        centre = width * (
            0.025 * sin(1.25 * waves + phase)
            + 0.019 * sin(2.4 * waves + 1.1 + phase)
            + 0.008 * sin(6.6 * waves + phase)
        )
        river = width * (
            0.090
            + 0.019 * sin(1.30 * waves + 1.2 + phase)
            + 0.018 * sin(2.95 * waves - phase)
            + 0.008 * sin(8.15 * waves + 0.7)
            + 0.003 * sin(17.2 * waves + phase)
        )
        # The complementary edges meet on the left and right resin boundaries.
        left_outer = width * (-0.490 + 0.008 * sin(waves + 2) + 0.005 * sin(2.7 * waves + phase))
        right_outer = width * (0.492 + 0.005 * sin(waves - 0.4) + 0.003 * sin(2.2 * waves - phase))
        result.append((y, left_outer, centre - river, centre + river, right_outer))
    low, high = min(row[1] for row in result), max(row[4] for row in result)
    x_offset, x_scale = (low + high) / 2, width / (high - low)
    return [(y, *((x - x_offset) * x_scale for x in borders)) for y, *borders in result]


def _panel(name, stations, region, dims, material, is_resin=False):
    width, length, height, thickness = dims
    bottom = height - thickness
    vertices = []
    for y, *borders in stations:
        left, right = borders[region:region + 2]
        vertices.extend(((left, y, bottom), (right, y, bottom), (left, y, height), (right, y, height)))

    faces = []
    uv_kinds = []
    for index in range(0, len(vertices) - 4, 4):
        faces.extend((
            (index + 2, index + 3, index + 7, index + 6),
            (index, index + 4, index + 5, index + 1),
            (index, index + 2, index + 6, index + 4),
            (index + 1, index + 5, index + 7, index + 3),
        ))
        uv_kinds.extend(("surface", "surface", "side", "side"))
    end = len(vertices) - 4
    faces.extend(((0, 1, 3, 2), (end, end + 2, end + 3, end + 1)))
    uv_kinds.extend(("end", "end"))

    outside_bevel = 0.0015 if not is_resin else 0.0007
    obj = _mesh(name, vertices, faces, material, outside_bevel, 3)
    uv_map = obj.data.uv_layers.new(name="Lengthwise material")
    for face, kind in zip(obj.data.polygons, uv_kinds, strict=True):
        for index in face.loop_indices:
            vertex_index = obj.data.loops[index].vertex_index
            x, y, z = obj.data.vertices[vertex_index].co
            v = y / length + 0.5
            u = x / width + 0.5
            if is_resin:
                river_left, river_right = stations[vertex_index // 4][2:4]
                u = (x - river_left) / (river_right - river_left)
            elif kind == "side":
                u += (height - z) / width * (1 if x >= 0 else -1)
            if kind == "end":
                v += (height - z) / length * (1 if y < 0 else -1)
            uv_map.data[index].uv = (u, v)
    return obj


def _beam(name, start, end, width, depth, material):
    start, end = Vector(start), Vector(end)
    run = (end - start).normalized()
    side = Vector((0, 1, 0)).cross(run)
    side = side.normalized() if side.length > 0.1 else Vector((1, 0, 0))
    across = run.cross(side).normalized()
    vertices = [
        tuple(centre + sign_x * side * width / 2 + sign_y * across * depth / 2)
        for centre in (start, end)
        for sign_x, sign_y in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    faces = (
        (3, 2, 1, 0), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    )
    return _mesh(name, vertices, faces, material, 0.002, 3)


def _frames(width, length, underside, steel, rubber):
    objects = []
    top_half, foot_half = width * 0.335, width * 0.388
    low_bar, high_bar = 0.042, underside - 0.021
    for end, y in (("near", -length * 0.319), ("far", length * 0.319)):
        objects.extend((
            _beam(f"Base | {end} upper rail", (-top_half, y, high_bar), (top_half, y, high_bar), 0.042, 0.068, steel),
            _beam(f"Base | {end} lower rail", (-foot_half, y, low_bar), (foot_half, y, low_bar), 0.047, 0.068, steel),
        ))
        for side, sign in (("left", -1), ("right", 1)):
            objects.extend((
                _beam(f"Base | {end} {side} upright",
                      (sign * (foot_half - 0.020), y, low_bar),
                      (sign * (top_half - 0.020), y, high_bar), 0.049, 0.068, steel),
                _beam(f"Base | {end} {side} pad",
                      (sign * (foot_half - 0.028), y, 0),
                      (sign * (foot_half - 0.028), y, low_bar - 0.023), 0.052, 0.062, rubber),
            ))
    for side, sign in (("left", -1), ("right", 1)):
        x = sign * width * 0.23
        objects.append(_beam(f"Base | {side} concealed runner",
                             (x, -length * 0.39, underside - 0.014),
                             (x, length * 0.39, underside - 0.014), 0.037, 0.028, steel))
    return objects


def build(config: dict) -> dict:
    """Create the three tabletop pieces and their welded base in metres."""
    width = _dimension(config, "width", 0.94, 0.58, 1.4)
    length = _dimension(config, "length", 1.94, 1.15, 3.0)
    height = _dimension(config, "height", 0.75, 0.61, 0.94)
    thickness = _dimension(config, "thickness", 0.055, 0.028, 0.09)
    seed = int(config.get("seed", 42))
    wood_color = _tint(config, "wood_color", _WALNUT)
    resin_color = _tint(config, "resin_color", _PETROL_BLUE)
    walnut, resin, steel, rubber, web_materials = _materials(width, length, seed, wood_color, resin_color)
    dims = width, length, height, thickness
    stations = _stations(width, length, seed)
    objects = [
        _panel("Tabletop | left walnut slab", stations, 0, dims, walnut),
        _panel("Tabletop | cast epoxy river", stations, 1, dims, resin, is_resin=True),
        _panel("Tabletop | right walnut slab", stations, 2, dims, walnut),
    ]
    objects.extend(_frames(width, length, height - thickness, steel, rubber))
    return {
        "objects": objects,
        "target": (0.0, 0.0, height * 0.65),
        "camera": (length * 1.21, -length * 1.55, height * 2.82),
        "ortho_scale": max(length * 1.30, width * 2.32, height * 2.45),
        "web_materials": web_materials,
    }
