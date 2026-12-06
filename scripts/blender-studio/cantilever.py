"""Editable cantilever staircase with recessed LED lighting and walnut treads."""

import math

import bpy
from mathutils import Vector


WOOD_TONES = {
    "walnut": ((0.030, 0.010, 0.004), (0.117, 0.044, 0.017), (0.248, 0.115, 0.051)),
    "oak": ((0.074, 0.029, 0.008), (0.224, 0.110, 0.041), (0.430, 0.253, 0.104)),
    "smoked-oak": ((0.021, 0.011, 0.006), (0.096, 0.045, 0.023), (0.194, 0.106, 0.060)),
}


def _material(name, color, roughness, metallic=0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return material, shader


def _wood(tone):
    colors = WOOD_TONES[tone]
    material, shader = _material(f"Timber · {tone}", colors[1], 0.4)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    coordinates = nodes.new("ShaderNodeTexCoord")
    variation = nodes.new("ShaderNodeObjectInfo")
    offset = nodes.new("ShaderNodeVectorMath")
    offset.operation = "SCALE"
    offset.inputs[0].default_value = (4.2, 1.7, 0.8)
    links.new(variation.outputs["Random"], offset.inputs["Scale"])
    sample = nodes.new("ShaderNodeVectorMath")
    sample.operation = "ADD"
    links.new(coordinates.outputs["Object"], sample.inputs[0])
    links.new(offset.outputs["Vector"], sample.inputs[1])

    def grain(stretch, detail):
        scale = nodes.new("ShaderNodeVectorMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = stretch
        links.new(sample.outputs["Vector"], scale.inputs[0])
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1.0
        noise.inputs["Detail"].default_value = detail
        noise.inputs["Roughness"].default_value = 0.67
        links.new(scale.outputs["Vector"], noise.inputs["Vector"])
        return noise

    growth = grain((3.0, 62.0, 48.0), 3.2)
    pores = grain((14.0, 265.0, 205.0), 2.4)
    ramp = nodes.new("ShaderNodeValToRGB")
    for stop, position, color in zip(
        (ramp.color_ramp.elements[0], ramp.color_ramp.elements.new(0.52), ramp.color_ramp.elements[-1]),
        (0.20, 0.52, 0.81), colors,
    ):
        stop.position = position
        stop.color = (*color, 1)
    links.new(growth.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])

    sheen = nodes.new("ShaderNodeMapRange")
    sheen.inputs["To Min"].default_value = 0.29
    sheen.inputs["To Max"].default_value = 0.48
    links.new(pores.outputs["Fac"], sheen.inputs["Value"])
    links.new(sheen.outputs["Result"], shader.inputs["Roughness"])
    shader.inputs["Coat Weight"].default_value = 0.16
    shader.inputs["Coat Roughness"].default_value = 0.39
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.0007
    links.new(pores.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def _plaster():
    material, shader = _material("Wall · hand-trowelled bronze-grey plaster", (0.173, 0.126, 0.091), 0.82)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    coordinates = nodes.new("ShaderNodeTexCoord")
    texture = nodes.new("ShaderNodeTexNoise")
    texture.inputs["Scale"].default_value = 120
    texture.inputs["Detail"].default_value = 2.2
    links.new(coordinates.outputs["Object"], texture.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.0012
    bump.inputs["Strength"].default_value = 0.23
    links.new(texture.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def _finish(obj, name, material, radius):
    obj.name = name
    obj.data.materials.append(material)
    bevel = obj.modifiers.new("Soft machined edges", "BEVEL")
    bevel.width = radius
    bevel.segments = 3
    bevel.harden_normals = True
    normals = obj.modifiers.new("Face-weighted shading", "WEIGHTED_NORMAL")
    normals.keep_sharp = True
    return obj


def _box(name, center, size, material, radius=0.002):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(obj, name, material, radius)


def _rod(name, point_a, point_b, radius, material):
    a, b = Vector(point_a), Vector(point_b)
    axis = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=axis.length, location=(a + b) / 2)
    obj = bpy.context.object
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = axis.to_track_quat("Z", "Y")
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return _finish(obj, name, material, min(0.002, radius / 5))


def _tread(name, center, width, depth, thickness, slot_y, slot_width, wood):
    """Make a closed solid with an underside pocket ending short of both side faces."""
    half_x, half_y, half_z = width / 2, depth / 2, thickness / 2
    pocket_half_depth = 0.012
    pocket_half_width = slot_width / 2
    pocket_depth = 0.009
    outline = [(-half_x, -half_y), (half_x, -half_y), (half_x, half_y), (-half_x, half_y)]
    pocket = [
        (-pocket_half_width, slot_y - pocket_half_depth), (pocket_half_width, slot_y - pocket_half_depth),
        (pocket_half_width, slot_y + pocket_half_depth), (-pocket_half_width, slot_y + pocket_half_depth),
    ]
    vertices = (
        [(x, y, -half_z) for x, y in outline]
        + [(x, y, -half_z) for x, y in pocket]
        + [(x, y, -half_z + pocket_depth) for x, y in pocket]
        + [(x, y, half_z) for x, y in outline]
    )
    faces = [(12, 13, 14, 15), (11, 10, 9, 8)]
    for index in range(4):
        after = (index + 1) % 4
        faces.extend([
            (index, after, after + 12, index + 12),
            (index, index + 4, after + 4, after),
            (after + 4, index + 4, index + 8, after + 8),
        ])
    mesh = bpy.data.meshes.new(f"{name} · solid and diffuser pocket")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = center
    return _finish(obj, name, wood, 0.003)


def _led_wash(name, center, span, color, watts):
    data = bpy.data.lights.new(name, type="AREA")
    data.shape = "RECTANGLE"
    data.size = span
    data.size_y = 0.018
    data.color = color
    data.energy = watts
    light = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(light)
    light.location = center
    light.rotation_euler.y = math.radians(24)


def build(config: dict) -> dict:
    """Build the stair in metres, with its flight running uphill along +Y."""
    count = int(config.get("tread_count", config.get("steps", 13)))
    width = float(config.get("width", 1.08))
    rise = float(config.get("rise", 0.18))
    run = float(config.get("run", 0.27))
    thickness = float(config.get("tread_thickness", 0.077))
    watts = float(config.get("led_strength", 13))
    light_color = tuple(float(channel) for channel in config.get("led_color", (1.0, 0.58, 0.30)))
    tone = config.get("wood_tone", "walnut")
    if not (3 <= count <= 26 and 0.65 <= width <= 1.9 and 0.12 <= rise <= 0.24 and 0.22 <= run <= 0.39):
        raise ValueError("Cantilever dimensions fall outside the supported scene range.")
    if not (0.05 <= thickness <= min(0.14, 0.85 * rise) and 0 <= watts <= 80):
        raise ValueError("Set a non-intersecting tread thickness and LED power from 0 to 80 W.")
    if tone not in WOOD_TONES or len(light_color) != 3 or any(not 0 <= channel <= 1 for channel in light_color):
        raise ValueError("Select an existing wood tone and a three-channel LED colour.")

    led = bool(config.get("led", True))
    wood = _wood(tone)
    backing, _ = _material("Wall · dark backing", (0.041, 0.030, 0.023), 0.90)
    plaster = _plaster()
    metal, _ = _material("Mounts · satin blackened steel", (0.031, 0.026, 0.021), 0.39, 0.73)
    bronze, _ = _material("Handrail ends · aged bronze", (0.28, 0.151, 0.052), 0.30, 0.82)
    diffuser, shader = _material("LED · opal lens", (0.72, 0.62, 0.48), 0.34)
    shader.inputs["Emission Color"].default_value = (*light_color, 1)
    shader.inputs["Emission Strength"].default_value = watts * 0.7 if led else 0

    wall_x = -width / 2
    last_y = (count - 1) * run
    height = count * rise
    wall_front, wall_end = -0.75, last_y + 0.94
    wall_length = wall_end - wall_front
    wall_height = height + 1.37
    objects = [_box("Wall · structural backing", (wall_x - 0.21, (wall_front + wall_end) / 2, wall_height / 2),
                    (0.34, wall_length, wall_height), backing, 0.002)]
    panel_count = max(3, round(wall_length / 0.63))
    panel_pitch = wall_length / panel_count
    for index in range(panel_count):
        panel_y = wall_front + (index + 0.5) * panel_pitch
        objects.append(_box(f"Wall finish panel {index + 1:02}",
                            (wall_x - 0.02, panel_y, wall_height / 2),
                            (0.04, panel_pitch - 0.003, wall_height), plaster, 0.0008))

    depth = run + 0.028
    slot_width = width - 0.115
    slot_y = -(depth / 2 - 0.048)
    for index in range(count):
        y, z = index * run, (index + 1) * rise
        suffix = f"{index + 1:02}"
        baseline = z - thickness
        objects.append(_box(f"Concealed steel arm {suffix}", (wall_x + width * 0.26, y, baseline + thickness / 2),
                            (width * 0.65, min(0.15, run * 0.60), thickness * 0.48), metal, 0.001))
        center = (0.0, y, z - thickness / 2)
        objects.append(_tread(f"Timber tread {suffix}", center, width, depth, thickness, slot_y, slot_width, wood))
        objects.append(_box(f"Recessed LED lens {suffix}", (0.0, y + slot_y, baseline + 0.004),
                            (slot_width - 0.004, 0.020, 0.004), diffuser, 0.0008))
        if led and watts:
            _led_wash(f"LED wash {suffix}", (-0.028, y + slot_y, baseline - 0.01),
                      slot_width - 0.018, light_color, watts)

    landing_depth = 0.57
    objects.append(_box("Upper landing · timber edge",
                        (0.0, last_y + depth / 2 + landing_depth / 2 + 0.004, height - thickness / 2),
                        (width, landing_depth, thickness), wood, 0.003))

    if config.get("handrail", True):
        rail_x = wall_x + 0.078
        rail_z = 0.91
        start = Vector((rail_x, -0.085, rise + rail_z - 0.085 * rise / run))
        end = Vector((rail_x, last_y + 0.070, height + rail_z + 0.070 * rise / run))
        direction = (end - start).normalized()
        objects.append(_rod("Wall handrail · blackened steel", start, end, 0.023, metal))
        objects.append(_rod("Wall handrail · lower bronze cap", start - direction * 0.024, start, 0.023, bronze))
        objects.append(_rod("Wall handrail · upper bronze cap", end, end + direction * 0.024, 0.023, bronze))
        for index in range(1, count, 3):
            y, z = index * run, (index + 1) * rise + rail_z
            objects.append(_rod(f"Handrail bracket {index + 1:02}", (wall_x, y, z - 0.013),
                                (rail_x, y, z - 0.013), 0.011, bronze))
            objects.append(_rod(f"Handrail backplate {index + 1:02}", (wall_x - 0.003, y, z - 0.013),
                                (wall_x + 0.007, y, z - 0.013), 0.026, metal))

    target = (-0.16, last_y * 0.50, height * 0.63 + 0.15)
    scale = max(4.35, math.hypot(last_y, height) * 1.24 + 0.65)
    return {
        "objects": objects,
        "target": target,
        "camera": (target[0] + scale * 1.16, target[1] - scale * 1.02, target[2] + scale * 0.30),
        "ortho_scale": scale,
    }
