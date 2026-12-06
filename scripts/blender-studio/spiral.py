"""Editable presentation model of an oak spiral staircase around a steel mast."""

import math

import bpy
from mathutils import Vector

from monocosour import _box, _cylinder, _dimension, _oak, _surface


def _mesh(name, vertices, faces, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    return obj


def _polar(radius, angle, z):
    return (radius * math.cos(angle), radius * math.sin(angle), z)


def _tread(name, angle, half_width, inner_radius, outer_radius, top_z, oak, endgrain):
    """Create one closed annular sector with a smooth outer edge."""
    subdivisions = 14
    thickness = 0.057
    vertices = []
    for z in (-thickness, 0):
        for index in range(subdivisions + 1):
            position = half_width * (2 * index / subdivisions - 1)
            vertices.extend((_polar(inner_radius, position, z), _polar(outer_radius, position, z)))
    layer = 2 * (subdivisions + 1)
    faces = []
    for index in range(subdivisions):
        inner, outer = 2 * index, 2 * index + 1
        faces.extend((
            (inner + layer, outer + layer, outer + layer + 2, inner + layer + 2),
            (inner + 2, outer + 2, outer, inner),
            (outer, outer + 2, outer + layer + 2, outer + layer),
            (inner + 2, inner, inner + layer, inner + layer + 2),
        ))
    faces.extend(((0, 1, layer + 1, layer),
                  (layer - 1, layer - 2, 2 * layer - 2, 2 * layer - 1)))
    obj = _mesh(name, vertices, faces, oak)
    obj.data.materials.append(endgrain)
    for index in range(subdivisions):
        obj.data.polygons[4 * index + 2].material_index = 1

    bevel = obj.modifiers.new("Мягкая кромка дуба", "BEVEL")
    bevel.width = 0.005
    bevel.segments = 3
    bevel.harden_normals = True
    normals = obj.modifiers.new("Нормали плоскостей", "WEIGHTED_NORMAL")
    normals.keep_sharp = True
    obj.rotation_euler.z = angle
    obj.location.z = top_z
    return obj


def _helix(name, radius, start_angle, stop_angle, start_z, pitch, width, height, material):
    """Sweep a capped oval profile along a continuous helical path."""
    ring_count = max(48, math.ceil((stop_angle - start_angle) * 29))
    sides = 16
    vertices = []
    for ring in range(ring_count + 1):
        angle_offset = (stop_angle - start_angle) * ring / ring_count
        angle = start_angle + angle_offset
        center = Vector(_polar(radius, angle, start_z + pitch * angle_offset))
        radial = Vector((math.cos(angle), math.sin(angle), 0))
        tangent = Vector((-radius * math.sin(angle), radius * math.cos(angle), pitch))
        binormal = tangent.cross(radial).normalized()
        for index in range(sides):
            profile_angle = 2 * math.pi * index / sides
            point = (center + radial * (0.5 * width * math.cos(profile_angle))
                     + binormal * (0.5 * height * math.sin(profile_angle)))
            vertices.append(point)

    faces = []
    for ring in range(ring_count):
        for index in range(sides):
            current = ring * sides + index
            neighbor = ring * sides + (index + 1) % sides
            faces.append((current, neighbor, neighbor + sides, current + sides))
    faces.append(tuple(reversed(range(sides))))
    faces.append(tuple(range(ring_count * sides, (ring_count + 1) * sides)))
    obj = _mesh(name, vertices, faces, material)
    for polygon in obj.data.polygons[:-2]:
        polygon.use_smooth = True
    return obj


def _framing(objects):
    """Fit the complete product into the studio's 3:2 landscape frame."""
    bpy.context.view_layer.update()
    offset = Vector((4.8, -5.3, 3.05))
    view = offset.to_track_quat("Z", "Y")
    right, up, depth = (view @ Vector(axis) for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    points = [obj.matrix_world @ Vector(vertex) for obj in objects for vertex in obj.bound_box]

    def extent(axis):
        values = [point.dot(axis) for point in points]
        start, stop = min(values), max(values)
        return (start + stop) / 2, stop - start

    center_x, width = extent(right)
    center_y, height = extent(up)
    center_z, _ = extent(depth)
    target = center_x * right + center_y * up + center_z * depth
    scale = max(width / 0.88, 1.5 * height / 0.89)
    return target, target + offset, scale


def build(config):
    """Construct a compact spiral stair as a visual study; dimensions are in metres."""
    steps = _dimension(config, "steps", 15, 10, 20)
    if not steps.is_integer():
        raise ValueError("steps must be a whole number")
    count = int(steps)
    rise = _dimension(config, "rise", 0.181, 0.155, 0.205)
    outer_radius = _dimension(config, "outer_radius", 1.05, 0.78, 1.35)
    sweep = math.radians(_dimension(config, "sweep", 300, 235, 395))
    grain_color = tuple(float(channel) for channel in config.get("wood_color", (0.220, 0.097, 0.039)))
    if len(grain_color) != 3 or not all(0 <= channel <= 1 for channel in grain_color):
        raise ValueError("wood_color must contain three scene-linear RGB values from 0 to 1")
    oak = _oak(grain_color, "Винтовая лестница · морёный дуб", (1.7, 101.0, 28.0))
    endgrain = _oak(grain_color, "Винтовая лестница · торец дуба", (1.8, 24.0, 14.0), rings=True)
    steel, _ = _surface("Винтовая лестница · сатиновый графит", (0.042, 0.048, 0.056), 0.33, 0.42)
    bronze, _ = _surface("Винтовая лестница · тёплая шлифованная бронза", (0.32, 0.173, 0.079), 0.33, 0.70)
    hardware, _ = _surface("Винтовая лестница · метизы", (0.069, 0.071, 0.079), 0.31, 0.77)

    start = math.radians(-118)
    pitch = rise * (count - 1) / sweep
    angular_step = sweep / (count - 1)
    top = count * rise
    inner_radius = 0.115
    post_radius = outer_radius - 0.076
    handrail_height = 0.89
    objects = [
        _cylinder("Круглая нижняя опора", (0, 0, 0.014), 0.188, 0.028, steel, sides=48),
        _cylinder("Кожух основания", (0, 0, 0.055), 0.105, 0.061, steel, sides=36),
        _cylinder("Центральная стальная стойка", (0, 0, (top + 0.065) / 2), 0.069, top + 0.065, steel, sides=64),
        _cylinder("Бронзовая заглушка центральной стойки", (0, 0, top + 0.068), 0.072, 0.014, bronze, sides=40),
    ]
    for index in range(6):
        angle = index * math.tau / 6
        objects.append(_cylinder("Анкер круглого основания", _polar(0.149, angle, 0.032),
                                 0.012, 0.012, hardware, sides=6))

    for index in range(count):
        angle = start + index * angular_step
        z = (index + 1) * rise
        label = f"{index + 1:02d}"
        is_landing = index == count - 1
        objects.append(_tread("Дубовая верхняя площадка" if is_landing else f"Радиальная дубовая ступень {label}",
                              angle, angular_step * (0.63 if is_landing else 0.53),
                              inner_radius, outer_radius, z, oak, endgrain))
        objects.extend((
            _cylinder(f"Монтажная втулка {label}", (0, 0, z - 0.088), 0.126, 0.064, steel, sides=36),
            _cylinder(f"Шов втулки {label}", (0, 0, z - 0.124), 0.129, 0.009, bronze, sides=36),
        ))
        bracket_length = 0.68 * outer_radius - 0.098
        bracket = _box(f"Кронштейн ступени {label}", _polar(0.098 + bracket_length / 2, angle, z - 0.080),
                       (bracket_length, 0.102, 0.046), steel, 0.003)
        bracket.rotation_euler.z = angle
        objects.append(bracket)

        flange = _box(f"Фланец ограждения {label}", _polar(post_radius, angle, z + 0.005),
                      (0.055, 0.054, 0.010), steel, 0.002)
        flange.rotation_euler.z = angle
        post = _box(f"Стойка ограждения {label}", _polar(post_radius, angle, z + handrail_height / 2),
                    (0.022, 0.025, handrail_height), steel, 0.002)
        post.rotation_euler.z = angle
        objects.extend((post, flange))

    before_first = angular_step * 0.25
    after_last = angular_step * 0.41
    rail_start, rail_stop = start - before_first, start + sweep + after_last
    for height in (0.27, 0.53):
        objects.append(_helix("Спиральный ригель", post_radius, rail_start, rail_stop,
                              rise + height - pitch * before_first, pitch, 0.015, 0.015, steel))
    objects.append(_helix("Бронзовый спиральный поручень", post_radius, rail_start, rail_stop,
                          rise + handrail_height - pitch * before_first, pitch, 0.052, 0.039, bronze))

    target, camera, scale = _framing(objects)
    return {"objects": objects, "target": tuple(target), "camera": tuple(camera),
            "ortho_scale": scale, "detail_offset": (0.12, -0.02, -0.09)}
