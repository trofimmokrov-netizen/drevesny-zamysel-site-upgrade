"""Sectional illustration of a cast concrete stair with timber cladding."""

import math

from cantilever import WOOD_TONES, _box, _material, _wood
from stringers import _prism


def _concrete():
    material, shader = _material("Concrete · fine exposed aggregate", (0.28, 0.26, 0.235), 0.83)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    coordinate = nodes.new("ShaderNodeTexCoord")
    tone = nodes.new("ShaderNodeTexNoise")
    tone.label = "Cast concrete · broad mottling"
    tone.inputs["Scale"].default_value = 5.8
    tone.inputs["Detail"].default_value = 3.8
    links.new(coordinate.outputs["Object"], tone.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.14, 0.127, 0.113, 1)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (0.41, 0.386, 0.346, 1)
    links.new(tone.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])

    grit = nodes.new("ShaderNodeTexNoise")
    grit.label = "Millimetre-scale surface pores"
    grit.inputs["Scale"].default_value = 172
    grit.inputs["Detail"].default_value = 2.4
    grit.inputs["Roughness"].default_value = 0.72
    links.new(coordinate.outputs["Object"], grit.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.0026
    links.new(grit.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def _slab_outline(count, rise, run, landing_depth, concrete_depth):
    profile = [(0.0, 0.0)]
    for index in range(count):
        y = index * run
        top = (index + 1) * rise
        profile.extend([(y, top), (y + run, top)])

    landing_start = count * run
    landing_end = landing_start + landing_depth
    height = count * rise
    underside = height - concrete_depth
    floor_contact = concrete_depth * run / rise
    profile.extend([
        (landing_end, height),
        (landing_end, underside),
        (landing_start, underside),
        (floor_contact, 0.0),
    ])
    return list(reversed(profile))


def build(config: dict) -> dict:
    """Build a stair section showing timber, backing, and the original concrete."""
    count = int(config.get("tread_count", config.get("steps", 11)))
    width = float(config.get("width", 1.32))
    rise = float(config.get("rise", 0.177))
    run = float(config.get("run", 0.278))
    concrete_depth = float(config.get("concrete_depth", 0.32))
    clad_ratio = float(config.get("cladding_ratio", 0.54))
    coverage = int(config.get("covered_steps", count))
    tone = config.get("wood_tone", "oak")
    if not (4 <= count <= 25 and 0.80 <= width <= 2.2 and 0.135 <= rise <= 0.235 and 0.23 <= run <= 0.39):
        raise ValueError("Check stair count, width, rise and run.")
    if not (0.20 <= concrete_depth <= min(0.55, (count - 1) * rise) and 0.25 <= clad_ratio <= 0.80):
        raise ValueError("Check concrete depth and section coverage.")
    if not (1 <= coverage <= count and tone in WOOD_TONES):
        raise ValueError("Choose the number of clad steps and a supported timber finish.")

    concrete = _concrete()
    wood = _wood(tone)
    plywood, _ = _material("Cladding backing · pale birch plywood", (0.42, 0.262, 0.136), 0.66)
    adhesive, _ = _material("Bonding bed · neutral mortar", (0.102, 0.093, 0.081), 0.92)
    landing_depth = 0.49
    height = count * rise
    landing_start = count * run
    structural_total = landing_start + landing_depth
    objects = [_prism("Continuous cast-concrete stair · exposed side",
                      _slab_outline(count, rise, run, landing_depth, concrete_depth),
                      0.0, width, concrete, 0.005)]

    clad_width = width * clad_ratio
    clad_left = width / 2 - clad_width
    backing_x = clad_left + clad_width / 2
    timber_x = backing_x + 0.004
    bond_thickness = 0.003
    backing_thickness = 0.011
    tread_thickness = 0.037
    riser_thickness = 0.018
    nosing = 0.020
    buildup = bond_thickness + backing_thickness + tread_thickness

    for index in range(coverage):
        number = index + 1
        y = index * run
        z = number * rise
        objects.extend([
            _box(f"Bonding bed {number:02}", (backing_x, y + run / 2, z + bond_thickness / 2),
                 (clad_width, run - 0.003, bond_thickness), adhesive, 0.0004),
            _box(f"Plywood backing {number:02}",
                 (backing_x, y + run / 2, z + bond_thickness + backing_thickness / 2),
                 (clad_width, run - 0.003, backing_thickness), plywood, 0.0007),
            _box(f"Finished timber tread {number:02}",
                 (timber_x, y + (run - nosing - 0.003) / 2, z + buildup - tread_thickness / 2),
                 (clad_width + 0.008, run + nosing - 0.003, tread_thickness), wood, 0.0024),
        ])
        bottom = index * rise + (buildup if index else 0.004)
        top = z + bond_thickness + backing_thickness
        if index:
            front = y - riser_thickness
            # The next riser rests on the finished previous tread.
            bottom -= 0.001
        else:
            front = y - riser_thickness - 0.0005
        objects.append(_box(f"Finished timber riser {number:02}", (timber_x, front + riser_thickness / 2, (top + bottom) / 2),
                            (clad_width + 0.008, riser_thickness, top - bottom), wood, 0.0016))

    if coverage == count:
        landing_y = landing_start + landing_depth / 2
        objects.extend([
            _box("Upper landing · bonding bed", (backing_x, landing_y, height + bond_thickness / 2),
                 (clad_width, landing_depth - 0.005, bond_thickness), adhesive, 0.0004),
            _box("Upper landing · plywood backing",
                 (backing_x, landing_y, height + bond_thickness + backing_thickness / 2),
                 (clad_width, landing_depth - 0.005, backing_thickness), plywood, 0.0007),
            _box("Upper landing · finished timber",
                 (timber_x, landing_y, height + buildup - tread_thickness / 2),
                 (clad_width + 0.008, landing_depth - 0.005, tread_thickness), wood, 0.0024),
        ])

    target = (0.0, structural_total * 0.50, height * 0.51)
    scale = max(4.2, math.hypot(structural_total, height) * 1.22 + 0.55, width * 2.15)
    return {
        "objects": objects,
        "target": target,
        "camera": (scale * 0.93, target[1] - scale * 1.09, target[2] + scale * 0.66),
        "ortho_scale": scale,
    }
