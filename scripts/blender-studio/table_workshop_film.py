"""Render a close-up of walnut, pigmented epoxy and the table's steel base."""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from monokosour_film import HEIGHT, SITE_ROOT, WIDTH, aim, render_outputs


NAME = "table-workshop"
FIRST, LAST = 1, 126


def animate_camera(scene):
    camera = scene.camera
    camera.animation_data_clear()
    camera.data.animation_data_clear()
    scene.frame_set(FIRST)
    overview_scale = camera.data.ortho_scale
    start = camera.location.copy()
    forward = camera.rotation_euler.to_matrix() @ Vector((0, 0, -1))
    product = bpy.data.collections["Product | editable parts"]
    tabletop_z = max(
        (obj.matrix_world @ Vector(corner)).z
        for obj in product.objects if obj.type == "MESH" and obj.name.startswith("Tabletop |")
        for corner in obj.bound_box
    )
    target_height = tabletop_z * 0.62
    overview_focus = start + forward * ((target_height - start.z) / forward.z)
    close_focus = Vector((0, -0.15, tabletop_z))
    camera_arm = start - overview_focus

    poses = (
        (FIRST, overview_focus, 0, 0, 1),
        (9, overview_focus, 0, 0, 1),
        (58, overview_focus, 15, 0.19, 0.98),
        (109, close_focus, 26, 0.88, 0.6),
        (LAST, close_focus, 26, 0.88, 0.6),
    )
    for frame, focus, angle, rise, crop in poses:
        orbit = Quaternion((0, 0, 1), radians(angle)) @ camera_arm
        camera.location = focus + orbit + Vector((0, 0, rise))
        aim(camera, focus)
        camera.data.ortho_scale = overview_scale * crop
        camera.keyframe_insert("location", frame=frame)
        camera.keyframe_insert("rotation_euler", frame=frame)
        camera.data.keyframe_insert("ortho_scale", frame=frame)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--private-dir", type=Path, required=True)
    parser.add_argument("--web-dir", type=Path, default=SITE_ROOT / "assets/media/blender")
    parser.add_argument("--poster-only", action="store_true")
    parser.add_argument("--reuse-poster", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    private = args.private_dir.resolve()
    native = private / "scenes" / f"{NAME}.blend"
    source = args.source.resolve(strict=True)
    if private.is_relative_to(SITE_ROOT) or source == native:
        raise ValueError("Write a new editable scene outside the website")

    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 12
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = 20
    scene.render.fps_base = 1
    scene.frame_start, scene.frame_end, scene.frame_step = FIRST, LAST, 1
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    animate_camera(scene)
    render_outputs(scene, native, args.web_dir.resolve(), NAME, FIRST,
                   poster_only=args.poster_only, reuse_poster=args.reuse_poster)


if __name__ == "__main__":
    main()
