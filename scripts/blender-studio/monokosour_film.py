"""Render a silent web film from the editable monostring stair assembly scene."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from web_mp4 import optimize_file


SITE_ROOT = Path(__file__).resolve().parents[2]
NAME = "monokosour-assembly"
WIDTH, HEIGHT = 864, 576
FIRST, ASSEMBLED, LAST = 2, 113, 132


def aim(camera, point):
    camera.rotation_euler = (point - camera.location).to_track_quat("-Z", "Y").to_euler()


def frame_product(scene):
    product = bpy.data.collections["Product | editable parts"]
    camera = scene.camera
    camera.animation_data_clear()
    camera.data.type = "ORTHO"
    camera.data.shift_x = 0
    camera.data.shift_y = 0

    scene.frame_set(ASSEMBLED)
    points = [obj.matrix_world @ Vector(corner) for obj in product.objects
              if obj.type == "MESH" and not obj.hide_render for corner in obj.bound_box]
    lower = Vector(min(point[axis] for point in points) for axis in range(3))
    upper = Vector(max(point[axis] for point in points) for axis in range(3))
    center = (lower + upper) / 2
    views = ((FIRST, (7.2, -4.5, 3.4)), (LAST, (7.0, -5.0, 3.65)))
    for frame, offset in views:
        camera.location = center + Vector(offset)
        aim(camera, center)
        camera.keyframe_insert("location", frame=frame)
        camera.keyframe_insert("rotation_euler", frame=frame)

    # Include the raised parts during assembly and allow room for the slow orbit.
    max_x, max_y = 0.0, 0.0
    for frame in (FIRST, 18, 30, 44, 58, 72, 86, 100, ASSEMBLED, LAST):
        scene.frame_set(frame)
        to_camera = camera.matrix_world.inverted()
        for obj in product.objects:
            if obj.type != "MESH" or obj.hide_render:
                continue
            to_view = to_camera @ obj.matrix_world
            for corner in obj.bound_box:
                point = to_view @ Vector(corner)
                max_x = max(max_x, abs(point.x))
                max_y = max(max_y, abs(point.y))
    camera.data.ortho_scale = 2 * max(max_x, max_y * WIDTH / HEIGHT) * 1.12


def configure(scene, engine):
    scene.render.engine = engine
    if engine == "BLENDER_EEVEE":
        scene.eevee.taa_render_samples = 16
    else:
        scene.cycles.samples = 8
        scene.cycles.use_denoising = True
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = 20
    scene.render.fps_base = 1
    scene.frame_start, scene.frame_end, scene.frame_step = FIRST, LAST, 1
    scene.render.film_transparent = False
    frame_product(scene)


def render_outputs(scene, native, output, name, poster_frame, poster_only=False, reuse_poster=False):
    bpy.context.preferences.filepaths.save_version = 0
    native.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    poster = output / f"{name}.webp"
    with TemporaryDirectory(prefix=f"{name}-", dir=native.parent) as temporary:
        work = Path(temporary)
        scene.frame_set(poster_frame)
        if not reuse_poster or not poster.is_file():
            scene.render.image_settings.media_type = "IMAGE"
            scene.render.image_settings.file_format = "WEBP"
            scene.render.image_settings.quality = 86
            scene.render.filepath = str(work / poster.name)
            bpy.ops.render.render(write_still=True)
            (work / poster.name).replace(poster)

        # Keep the cover at full size and deliver a lighter movie for mobile browsers.
        source_fps, video_fps = scene.render.fps, 15
        scene.render.resolution_x, scene.render.resolution_y = 576, 384
        if scene.render.engine == "BLENDER_EEVEE":
            scene.eevee.taa_render_samples = 6
        scene.render.frame_map_old, scene.render.frame_map_new = source_fps, video_fps
        scene.frame_start = max(1, round(scene.frame_start * video_fps / source_fps))
        scene.frame_end = round(scene.frame_end * video_fps / source_fps)
        scene.render.fps = video_fps
        scene.frame_set(round(poster_frame * video_fps / source_fps))

        scene.render.image_settings.media_type = "VIDEO"
        scene.render.image_settings.file_format = "FFMPEG"
        encoder = scene.render.ffmpeg
        encoder.format = "MPEG4"
        encoder.codec = "H264"
        encoder.audio_codec = "NONE"
        encoder.constant_rate_factor = "MEDIUM"
        encoder.ffmpeg_preset = "GOOD"
        scene.render.filepath = f"//{name}-"
        bpy.ops.wm.save_as_mainfile(filepath=str(native), compress=True)
        if poster_only:
            return

        scene.render.filepath = str(work / f"{name}-")
        bpy.ops.render.render(animation=True)
        video, = work.glob("*.mp4")
        optimize_file(video)
        video.replace(output / f"{name}.mp4")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--private-dir", type=Path, required=True)
    parser.add_argument("--web-dir", type=Path, default=SITE_ROOT / "assets/media/blender")
    parser.add_argument("--engine", choices=("BLENDER_EEVEE", "CYCLES"), default="BLENDER_EEVEE")
    parser.add_argument("--poster-only", action="store_true")
    parser.add_argument("--reuse-poster", action="store_true")
    arguments = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    private = arguments.private_dir.resolve()
    if private.is_relative_to(SITE_ROOT):
        raise ValueError("Keep Blender files outside the public directory")
    source = arguments.source.resolve(strict=True)
    native = private / "scenes" / f"{NAME}.blend"
    if source == native:
        raise ValueError("Use the original monokosour source scene")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    configure(scene, arguments.engine)
    render_outputs(scene, native, arguments.web_dir.resolve(), NAME, ASSEMBLED,
                   poster_only=arguments.poster_only, reuse_poster=arguments.reuse_poster)


if __name__ == "__main__":
    main()
