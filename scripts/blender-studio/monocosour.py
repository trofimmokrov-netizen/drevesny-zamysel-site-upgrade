"""Editable visual model of an open staircase on a single steel spine."""

import math

import bpy
from mathutils import Vector


def _surface(name, color, roughness, metallic=0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return material, shader


def _oak(color, name, scale, rings=False):
    material, shader = _surface(name, color, 0.39)
    shader.inputs["Coat Weight"].default_value = 0.19
    shader.inputs["Coat Roughness"].default_value = 0.38
    nodes, links = material.node_tree.nodes, material.node_tree.links

    coordinates = nodes.new("ShaderNodeTexCoord")
    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = scale
    links.new(coordinates.outputs["Generated"], stretch.inputs[0])

    variation = nodes.new("ShaderNodeObjectInfo")
    grain_shift = nodes.new("ShaderNodeVectorMath")
    grain_shift.operation = "ADD"
    links.new(stretch.outputs["Vector"], grain_shift.inputs[0])
    links.new(variation.outputs["Random"], grain_shift.inputs[1])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 1.0
    grain.inputs["Detail"].default_value = 3.2
    grain.inputs["Roughness"].default_value = 0.68
    links.new(grain_shift.outputs["Vector"], grain.inputs["Vector"])

    broad_scale = nodes.new("ShaderNodeVectorMath")
    broad_scale.operation = "MULTIPLY"
    broad_scale.inputs[1].default_value = tuple(1.0 if factor < 3.0 else factor / 7.0 for factor in scale)
    links.new(coordinates.outputs["Generated"], broad_scale.inputs[0])
    broad_grain = nodes.new("ShaderNodeTexNoise")
    broad_grain.inputs["Scale"].default_value = 1.0
    broad_grain.inputs["Detail"].default_value = 1.6
    links.new(broad_scale.outputs["Vector"], broad_grain.inputs["Vector"])
    grain_mix = nodes.new("ShaderNodeMixRGB")
    grain_mix.inputs[0].default_value = 0.46
    links.new(grain.outputs["Fac"], grain_mix.inputs[1])
    links.new(broad_grain.outputs["Fac"], grain_mix.inputs[2])

    signal = grain_mix.outputs[0]
    if rings:
        growth = nodes.new("ShaderNodeTexWave")
        growth.wave_type = "RINGS"
        growth.rings_direction = "X"
        growth.inputs["Scale"].default_value = 4.5
        growth.inputs["Distortion"].default_value = 4.0
        links.new(coordinates.outputs["Generated"], growth.inputs["Vector"])
        blend = nodes.new("ShaderNodeMixRGB")
        blend.inputs[0].default_value = 0.35
        links.new(signal, blend.inputs[1])
        links.new(growth.outputs["Color"], blend.inputs[2])
        signal = blend.outputs[0]

    tones = nodes.new("ShaderNodeValToRGB")
    tones.color_ramp.interpolation = "EASE"
    for stop, position, multiplier in (
        (tones.color_ramp.elements[0], 0.30, 0.40),
        (tones.color_ramp.elements.new(0.51), 0.51, 0.96),
        (tones.color_ramp.elements[-1], 0.72, 1.51),
    ):
        stop.position = position
        stop.color = (*(min(1.0, channel * multiplier) for channel in color), 1.0)
    links.new(signal, tones.inputs[0])
    links.new(tones.outputs["Color"], shader.inputs["Base Color"])

    pores = nodes.new("ShaderNodeBump")
    pores.inputs["Strength"].default_value = 0.20
    pores.inputs["Distance"].default_value = 0.00055
    links.new(grain.outputs["Fac"], pores.inputs["Height"])
    links.new(pores.outputs["Normal"], shader.inputs["Normal"])
    return material


def _box(name, center, size, material, bevel=0.004, endgrain=None):
    """Make a box at its true size, retaining non-destructive edge rounding."""
    x, y, z = (dimension * 0.5 for dimension in size)
    vertices = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
                (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = center
    obj.data.materials.append(material)
    if endgrain:
        obj.data.materials.append(endgrain)
        obj.data.polygons[3].material_index = 1
        obj.data.polygons[5].material_index = 1
    edges = obj.modifiers.new("Скругление кромок", "BEVEL")
    edges.width = bevel
    edges.segments = 3
    edges.harden_normals = True
    normals = obj.modifiers.new("Нормали плоскостей", "WEIGHTED_NORMAL")
    normals.keep_sharp = True
    return obj


def _beam(name, start, end, width, depth, material, bevel=0.004):
    start, end = Vector(start), Vector(end)
    axis = end - start
    beam = _box(name, (start + end) / 2.0, (width, depth, axis.length), material, bevel)
    beam.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    return beam


def _cylinder(name, center, radius, length, material, axis=(0, 0, 1), sides=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=length, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = Vector(axis).to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(material)
    if sides > 6:
        for polygon in obj.data.polygons:
            polygon.use_smooth = len(polygon.vertices) == 4
    return obj


def _place_during_animation(objects, offset, start, stop):
    for obj in objects:
        installed = obj.location.copy()
        obj.keyframe_insert(data_path="location", frame=1, group="Сборка")
        obj.location = installed + Vector(offset)
        obj.keyframe_insert(data_path="location", frame=2, group="Сборка")
        if start > 2:
            obj.keyframe_insert(data_path="location", frame=start, group="Сборка")
        obj.location = installed
        obj.keyframe_insert(data_path="location", frame=stop, group="Сборка")


def _dimension(config, name, default, minimum, maximum):
    value = float(config.get(name, default))
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return value


def _frame_product(scene, objects, aspect):
    """Keep the staircase and displaced assembly parts in the same camera frame."""
    offset = Vector((-5.7, -3.4, 1.8))
    view = offset.to_track_quat("Z", "Y")
    right = view @ Vector((1, 0, 0))
    up = view @ Vector((0, 1, 0))
    toward_camera = view @ Vector((0, 0, 1))
    points = []
    for frame in (1, 2):
        scene.frame_set(frame)
        points.extend(obj.matrix_world @ Vector(vertex) for obj in objects for vertex in obj.bound_box)
    scene.frame_set(1)

    def limits(axis):
        values = [point.dot(axis) for point in points]
        return min(values), max(values)

    left, right_edge = limits(right)
    bottom, top_edge = limits(up)
    near, far = limits(toward_camera)
    target = (right * (left + right_edge) + up * (bottom + top_edge) + toward_camera * (near + far)) / 2.0
    scale = max((right_edge - left) / 0.88, (top_edge - bottom) * aspect / 0.87)
    return target, target + offset, scale


def build(config):
    """Create the product; dimensions are in metres, colors are scene-linear RGB."""
    step_count = int(_dimension(config, "steps", 14, 8, 18))
    width = _dimension(config, "width", 1.10, 0.80, 1.55)
    rise = _dimension(config, "rise", 0.181, 0.155, 0.20)
    run = _dimension(config, "run", 0.270, 0.235, 0.320)
    tread_thickness = _dimension(config, "tread_thickness", 0.064, 0.052, 0.073)
    color = tuple(float(channel) for channel in config.get("oak_color", (0.172, 0.071, 0.027)))
    if len(color) != 3 or not all(0.0 <= channel <= 1.0 for channel in color):
        raise ValueError("oak_color must contain three RGB values from 0 to 1")
    oak = _oak(color, "Дуб · продольное волокно", (2.1, 121.0, 34.0))
    endgrain = _oak(color, "Дуб · торцевой срез", (2.0, 38.0, 25.0), rings=True)
    rail_oak = _oak(color, "Дуб · волокно поручня", (18.0, 18.0, 2.8))
    graphite, _ = _surface("Сталь · графитовое порошковое покрытие", (0.030, 0.032, 0.035), 0.29, 0.25)
    hardware, _ = _surface("Крепёж · чернёная сталь", (0.055, 0.060, 0.068), 0.30, 0.72)
    bronze, _ = _surface("Втулки · шлифованная бронза", (0.28, 0.15, 0.061), 0.30, 0.76)
    objects = []

    slope = rise / run
    flight = (step_count - 1) * run
    top = step_count * rise
    depth = 0.160
    vertical_half_depth = 0.5 * depth * math.sqrt(1.0 + slope * slope)
    bracket_height = 0.039
    axis_origin = rise - tread_thickness - bracket_height - vertical_half_depth

    def spine_z(y):
        return axis_origin + y * slope

    toe_y = max(run * 0.68, (0.024 + vertical_half_depth - axis_origin) / slope)
    end_y = flight + 0.205
    foot_length = toe_y + 0.22
    steel = [
        _box("Нижняя опорная плита", (0, toe_y * 0.32, 0.011), (0.30, foot_length, 0.022), graphite),
        _box("Переходник нижней опоры", (0, toe_y + 0.035, 0.047), (0.162, 0.18, 0.058), graphite),
        _beam("Сварной центральный монокосоур", (0, toe_y, spine_z(toe_y)),
              (0, end_y, spine_z(end_y)), 0.184, depth, graphite, 0.006),
    ]
    for side in (-1, 1):
        steel.append(_cylinder("Анкер нижней опоры", (side * 0.106, -0.035, 0.028), 0.010, 0.012, hardware, sides=6))
        steel.append(_cylinder("Анкер нижней опоры", (side * 0.106, toe_y * 0.67, 0.028), 0.010, 0.012, hardware, sides=6))
    objects.extend(steel)
    _place_during_animation(steel, (0.18, -0.32, 0.16), 2, 24)

    tread_depth = run + 0.038
    for index in range(step_count):
        y = index * run
        top_z = (index + 1) * rise
        underside = top_z - tread_thickness
        label = f"{index + 1:02d}"
        cap = _box(f"Кронштейн ступени {label} · монтажная пластина",
                   (0, y, underside - 0.007), (width * 0.50, 0.181, 0.014), graphite, 0.002)
        shoe_low = spine_z(y) + vertical_half_depth - 0.019 if y >= toe_y else 0.020
        shoe_high = underside - 0.013
        mount = _box(f"Кронштейн ступени {label} · подставка",
                     (0, y, (shoe_low + shoe_high) / 2),
                     (0.146, 0.092, shoe_high - shoe_low), graphite, 0.002)
        bolts = [
            _cylinder(f"Винт крепления ступени {label}", (side * width * 0.185, y + 0.047, underside - 0.016),
                      0.0065, 0.006, hardware, sides=6)
            for side in (-1, 1)
        ]
        tread = _box(f"Дубовая ступень {label}", (0, y, top_z - tread_thickness * 0.5),
                     (width, tread_depth, tread_thickness), oak, 0.0075, endgrain)
        objects.extend((mount, cap, *bolts, tread))
        plate_start = 19 + index * 2
        _place_during_animation((mount, cap, *bolts), (0.31, 0.05, 0.09), plate_start, plate_start + 13)
        _place_during_animation((tread,), (-0.46, 0.05, 0.27), plate_start + 12, plate_start + 28)

    platform_start = flight + tread_depth / 2 + 0.006
    platform_depth = 0.43
    platform = _box("Дубовая верхняя площадка", (0, platform_start + platform_depth / 2, top - tread_thickness / 2),
                    (width, platform_depth, tread_thickness), oak, 0.007, endgrain)
    landing_plate = _box("Стыковочная пластина площадки", (0, platform_start + 0.065, top - tread_thickness - 0.025),
                         (0.40, 0.205, 0.05), graphite, 0.004)
    objects.extend((platform, landing_plate))
    _place_during_animation((platform, landing_plate), (-0.25, 0.25, 0.34), 62, 78)

    rail_x = width / 2 - 0.076
    rail_height = 0.91
    post_indices = range(0, step_count, 3)
    post_indices = sorted(set(post_indices) | {step_count - 1})
    for index in post_indices:
        y = index * run
        base = (index + 1) * rise
        post = _box("Стойка ограждения", (rail_x, y, base + rail_height / 2),
                    (0.034, 0.034, rail_height), graphite, 0.003)
        flange = _box("Фланец стойки", (rail_x, y, base + 0.004), (0.074, 0.073, 0.008), graphite, 0.002)
        objects.extend((post, flange))
        _place_during_animation((post, flange), (0.22, 0.0, 0.44), 59 + index, 77 + index)

    infill = []
    for height in (0.25, 0.41, 0.57, 0.73):
        start = Vector((rail_x, 0, rise + height))
        end = Vector((rail_x, flight, top + height))
        vector = end - start
        cable = _cylinder("Ригель ограждения", (start + end) / 2,
                          0.005, vector.length, hardware, vector, 12)
        infill.append(cable)
        for point in (start, end):
            infill.append(_cylinder("Бронзовая втулка ригеля", point, 0.008, 0.024, bronze, vector, 12))

    front_margin = 0.112
    handrail = _beam("Дубовый поручень",
                     (rail_x, -front_margin, rise + rail_height - front_margin * slope),
                     (rail_x, flight + front_margin, top + rail_height + front_margin * slope),
                     0.062, 0.050, rail_oak, 0.010)
    infill.append(handrail)
    objects.extend(infill)
    _place_during_animation(infill, (0.22, 0.0, 0.44), 80, 101)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 113
    aspect = _dimension(config, "render_aspect", 16 / 9, 1.0, 2.4)
    target, camera, scale = _frame_product(scene, objects, aspect)
    return {
        "objects": objects,
        "target": tuple(target),
        "camera": tuple(camera),
        "ortho_scale": scale,
        "animation": True,
        "animation_range": (2, 113),
        "frame": 1,
    }
