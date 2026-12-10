"""Animate the cantilever stair's own lights from daylight to a step-by-step evening scene."""

import argparse
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from monokosour_film import SITE_ROOT, WIDTH, HEIGHT, render_outputs


NAME = "cantilever-lighting"
FIRST, LAST = 1, 120


def keys(target, property_name, values):
    for frame, value in values:
        setattr(target, property_name, value)
        target.keyframe_insert(data_path=property_name, frame=frame)


def animate_lighting(scene):
    scene.frame_set(FIRST)
    studio = bpy.data.collections["Studio | camera and lighting"]
    for obj in studio.objects:
        if obj.type != "LIGHT":
            continue
        energy = obj.data.energy
        evening = energy * (0.18 if "fill" in obj.name.lower() else 0.095)
        keys(obj.data, "energy", ((FIRST, energy), (16, energy), (65, evening)))

    background = scene.world.node_tree.nodes.get("Background")
    if background:
        strength = background.inputs["Strength"]
        daylight = strength.default_value
        keys(strength, "default_value", ((FIRST, daylight), (16, daylight), (65, daylight * 0.25)))

    product = bpy.data.collections["Product | editable parts"]
    lamps = sorted((obj for obj in scene.objects if obj.type == "LIGHT" and obj.name.startswith("LED wash")),
                   key=lambda obj: obj.name)
    lenses = {obj.name.rsplit(" ", 1)[-1]: obj for obj in product.objects if obj.name.startswith("Recessed LED lens")}
    if len(lamps) != 13 or len(lenses) != len(lamps):
        raise ValueError("The source should contain 13 matching LED strips and lights")

    for index, obj in enumerate(lamps):
        start = 38 + 4 * index
        scene.frame_set(FIRST)
        energy = obj.data.energy
        keys(obj.data, "energy", ((FIRST, 0), (start, 0), (start + 8, max(energy * 1.4, 5))))

        lens = lenses[obj.name.rsplit(" ", 1)[-1]]
        material = lens.active_material.copy()
        material.name = "Animated LED " + str(index + 1).zfill(2)
        lens.active_material = material
        for node in material.node_tree.nodes:
            if node.type == "EMISSION":
                strength = node.inputs["Strength"]
            elif node.type == "BSDF_PRINCIPLED":
                strength = node.inputs["Emission Strength"]
            else:
                continue
            intensity = max(strength.default_value, 2.8)
            keys(strength, "default_value", ((FIRST, 0), (start, 0), (start + 8, intensity)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--private-dir", type=Path, required=True)
    parser.add_argument("--web-dir", type=Path, default=SITE_ROOT / "assets/media/blender")
    parser.add_argument("--poster-only", action="store_true")
    parser.add_argument("--reuse-poster", action="store_true")
    arguments = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    private = arguments.private_dir.resolve()
    native = private / "scenes" / f"{NAME}.blend"
    if private.is_relative_to(SITE_ROOT) or arguments.source.resolve(strict=True) == native:
        raise ValueError("Write a new editable scene outside the public directory")

    bpy.ops.wm.open_mainfile(filepath=str(arguments.source.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 12
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = 20
    scene.render.fps_base = 1
    scene.frame_start, scene.frame_end, scene.frame_step = FIRST, LAST, 1
    animate_lighting(scene)
    render_outputs(scene, native, arguments.web_dir.resolve(), NAME, 99,
                   poster_only=arguments.poster_only, reuse_poster=arguments.reuse_poster)


if __name__ == "__main__":
    main()
