"""Stair on two continuous timber stringers with point-fixed glass guards."""

import math

import bpy
from mathutils import Matrix, Vector

from cantilever import WOOD_TONES, _box, _finish, _material, _rod, _wood


def _prism(name, profile, x, thickness, material, radius, grain_angle=None):
    """Extrude a counterclockwise YZ profile, aligning local X to timber grain."""
    origin = Vector((x, sum(y for y, z in profile) / len(profile), sum(z for y, z in profile) / len(profile)))
    points = [Vector((x + offset, y, z)) - origin
              for offset in (-thickness / 2, thickness / 2) for y, z in profile]
    orientation = None
    if grain_angle is not None:
        cosine, sine = math.cos(grain_angle), math.sin(grain_angle)
        orientation = Matrix(((0, -1, 0), (cosine, 0, -sine), (sine, 0, cosine)))
        points = [orientation.transposed() @ point for point in points]

    size = len(profile)
    faces = [tuple(reversed(range(size))), tuple(range(size, size * 2))]
    for index in range(size):
        following = (index + 1) % size
        faces.append((index, following, following + size, index + size))

    mesh = bpy.data.meshes.new(f"{name} · solid section")
    mesh.from_pydata(points, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = origin
    if orientation is not None:
        obj.rotation_euler = orientation.to_euler()
    return _finish(obj, name, material, radius)


def _side_stringer(name, x, start, end, top_at, section_depth, thickness, grain_angle, wood):
    lower_at_start = top_at(start) - section_depth
    lower_at_end = top_at(end) - section_depth
    lower = [(start, max(0.0, lower_at_start))]
    if lower_at_start < 0:
        floor_exit = start - lower_at_start / math.tan(grain_angle)
        lower.append((floor_exit, 0.0))
    profile = lower + [(end, lower_at_end), (end, top_at(end)), (start, top_at(start))]
    return _prism(name, profile, x, thickness, wood, 0.0045, grain_angle)


def _glass():
    material, shader = _material("Guard · clear low-iron laminated glass", (0.925, 0.963, 0.94), 0.055)
    shader.inputs["IOR"].default_value = 1.48
    shader.inputs["Transmission Weight"].default_value = 1.0
    material.diffuse_color = (0.82, 0.93, 0.90, 0.26)
    return material


def _glass_fitting(label, side, board_edge, glass_x, y, z, metal, bronze):
    """Attach the glass to the board face with a cushioned standoff."""
    behind = glass_x - side * 0.012
    beyond = glass_x + side * 0.009
    return [
        _rod(f"{label} · barrel", (board_edge - side * 0.003, y, z),
             (behind, y, z), 0.022, metal),
        _rod(f"{label} · back cushion", (behind, y, z),
             (glass_x - side * 0.006, y, z), 0.023, metal),
        _rod(f"{label} · outer cap", (beyond - side * 0.002, y, z),
             (beyond + side * 0.011, y, z), 0.023, bronze),
    ]


def _guard(label, side, board_edge, start, end, top_at, glass, metal, bronze, handrail):
    glass_x = board_edge + side * 0.034
    count = max(1, math.ceil((end - start) / 0.93))
    pitch = (end - start) / count
    objects = []
    for index in range(count):
        front = start + index * pitch + 0.007
        back = start + (index + 1) * pitch - 0.007
        front_z = top_at(front)
        back_z = top_at(back)
        name = f"{label} glass {index + 1:02}"
        profile = [(front, front_z - 0.116), (back, back_z - 0.116),
                   (back, back_z + 0.935), (front, front_z + 0.935)]
        objects.append(_prism(name, profile, glass_x, 0.014, glass, 0.0007))
        for mount, fraction in enumerate((0.23, 0.77), start=1):
            y = front + (back - front) * fraction
            objects.extend(_glass_fitting(f"{name} fitting {mount}", side, board_edge, glass_x, y,
                                          top_at(y) - 0.063, metal, bronze))

    if handrail:
        low = Vector((glass_x, start - 0.008, top_at(start - 0.008) + 0.944))
        high = Vector((glass_x, end + 0.008, top_at(end + 0.008) + 0.944))
        axis = (high - low).normalized()
        objects.extend([
            _rod(f"{label} handrail · blackened steel", low, high, 0.017, metal),
            _rod(f"{label} handrail · lower bronze cap", low - axis * 0.011, low, 0.017, bronze),
            _rod(f"{label} handrail · upper bronze cap", high, high + axis * 0.011, 0.017, bronze),
        ])
    return objects


def build(config: dict) -> dict:
    """Build the rising flight along +Y, with the inside clear width along X."""
    count = int(config.get("tread_count", config.get("steps", 13)))
    width = float(config.get("width", 1.08))
    rise = float(config.get("rise", 0.178))
    run = float(config.get("run", 0.273))
    tread_thickness = float(config.get("tread_thickness", 0.064))
    beam_thickness = float(config.get("beam_thickness", 0.102))
    beam_tone = config.get("beam_wood", "smoked-oak")
    tread_tone = config.get("wood_tone", "walnut")
    guard_sides = config.get("guard_sides", "both")
    if not (4 <= count <= 26 and 0.68 <= width <= 1.85 and 0.135 <= rise <= 0.235 and 0.22 <= run <= 0.39):
        raise ValueError("Check stringer stair count, clear width, rise and run.")
    if not (0.045 <= tread_thickness <= 0.62 * rise and 0.076 <= beam_thickness <= 0.18):
        raise ValueError("Check tread and side-stringer thickness.")
    if beam_tone not in WOOD_TONES or tread_tone not in WOOD_TONES:
        raise ValueError("Choose walnut, oak or smoked-oak for both timber finishes.")
    if guard_sides not in {"both", "left", "right", "none"}:
        raise ValueError("Glass guards can be both, left, right or none.")

    board_wood = _wood(beam_tone)
    tread_wood = _wood(tread_tone)
    metal, _ = _material("Hardware · blackened steel", (0.043, 0.033, 0.027), 0.36, 0.78)
    bronze, _ = _material("Hardware · brushed champagne bronze", (0.41, 0.255, 0.109), 0.31, 0.86)
    glass = _glass() if guard_sides != "none" else None
    slope = rise / run
    pitch_angle = math.atan(slope)
    tread_depth = run + 0.025
    first_nose = -tread_depth / 2
    landing_start = count * run - tread_depth / 2
    landing_height = (count + 1) * rise

    def top_at(y):
        return rise + 0.047 + (y - first_nose) * slope

    board_start = first_nose - 0.035
    board_end = landing_start + 0.09
    # This continuous board encloses the hidden ends of the treads. Its lower edge
    # clears the back underside of each tread, without the stepped cutouts of a sawtooth beam.
    board_depth = tread_depth * slope + tread_thickness + 0.071
    board_center = (width + beam_thickness) / 2
    total_width = width + 2 * beam_thickness
    objects = []
    for side, label in ((-1, "Left"), (1, "Right")):
        objects.append(_side_stringer(f"{label} continuous timber stringer", side * board_center,
                                      board_start, board_end, top_at, board_depth, beam_thickness,
                                      pitch_angle, board_wood))
        if guard_sides in {"both", label.lower()}:
            objects.extend(_guard(label, side, side * total_width / 2, first_nose + 0.031,
                                  landing_start - 0.032, top_at, glass, metal, bronze,
                                  config.get("handrail", True)))

    for index in range(count):
        center = (0, index * run, (index + 1) * rise - tread_thickness / 2)
        objects.append(_box(f"Mortised timber tread {index + 1:02}", center,
                            (width + 0.031, tread_depth, tread_thickness), tread_wood, 0.003))
    landing_depth = 0.59
    objects.append(_box("Upper landing · timber", (0, landing_start + landing_depth / 2, landing_height - 0.055),
                        (width, landing_depth, 0.11), tread_wood, 0.004))

    flight_length = landing_start + landing_depth - first_nose
    scale = max(4.65, math.hypot(flight_length, landing_height) * 1.31 + 0.52, total_width * 2.4)
    target = (0.0, (first_nose + landing_start + landing_depth) / 2, (landing_height + 0.94) * 0.49)
    return {
        "objects": objects,
        "target": target,
        "camera": (scale * 1.02, target[1] - scale * 0.88, target[2] + scale * 0.36),
        "ortho_scale": scale,
    }
