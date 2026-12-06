"""Render Blender's native assembly keyframes as a lightweight web video."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import bpy


def render_assembly(scene, destination, ffmpeg, frame_range, dimensions=(720, 480), frame_step=1):
    """Render a technical view with diffuse materials, preserving the source scene."""
    first, last = frame_range
    width, height = dimensions
    if not scene.camera or first >= last or frame_step < 1:
        raise ValueError("An active camera, an increasing frame range and a positive frame step are required.")
    if min(dimensions) <= 0 or width % 2 or height % 2:
        raise ValueError("H.264 output dimensions must be positive and even.")

    destination = Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    original_frame = scene.frame_current
    overrides = (
        (scene, {"frame_start": first, "frame_end": last, "frame_step": frame_step}),
        (scene.render, {
            "engine": "BLENDER_WORKBENCH", "resolution_x": width, "resolution_y": height,
            "resolution_percentage": 100, "film_transparent": False, "use_file_extension": True,
            "threads_mode": "FIXED", "threads": 2,
        }),
        (scene.render.image_settings, {
            "file_format": "PNG", "color_mode": "RGB", "color_depth": "8", "compression": 15,
        }),
        (scene.display, {"render_aa": "8"}),
        (scene.display.shading, {
            "light": "STUDIO", "studio_light": "paint.sl", "color_type": "MATERIAL",
            "show_shadows": False, "show_cavity": True, "cavity_type": "BOTH",
            "curvature_ridge_factor": 1.15, "curvature_valley_factor": 0.90,
            "cavity_ridge_factor": 0.85, "cavity_valley_factor": 1.36,
            "show_object_outline": False, "show_specular_highlight": True,
        }),
    )
    saved_settings = [(scene.render, "filepath", scene.render.filepath)]
    saved_settings.extend(
        (owner, name, getattr(owner, name)) for owner, values in overrides for name in values
    )

    try:
        for owner, values in overrides:
            for name, value in values.items():
                setattr(owner, name, value)
        with TemporaryDirectory(prefix="dw-assembly-") as work:
            folder = Path(work)
            scene.render.filepath = str(folder / "frame-")
            bpy.ops.render.render(animation=True)

            for sample, frame in enumerate(range(first, last + 1, frame_step)):
                source = folder / f"frame-{frame:04d}.png"
                source.rename(folder / f"sample-{sample:04d}.png")

            fps = scene.render.fps / scene.render.fps_base
            encoded = folder / "assembly.mp4"
            subprocess.run([
                str(ffmpeg), "-y", "-loglevel", "error", "-framerate", str(fps / frame_step),
                "-i", str(folder / "sample-%04d.png"), "-vf", f"fps={fps}",
                "-an", "-map_metadata", "-1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-preset", "fast", "-crf", "21", "-threads", "2", "-movflags", "+faststart",
                str(encoded),
            ], check=True)
            shutil.copyfile(encoded, destination)
    finally:
        for owner, name, value in saved_settings:
            setattr(owner, name, value)
        scene.frame_set(original_frame)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--frame-step", type=int, default=1)
    arguments = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    path = render_assembly(scene, arguments.output, arguments.ffmpeg,
                           (scene.frame_start, scene.frame_end), frame_step=arguments.frame_step)
    print(f"ASSEMBLY VIDEO {path}")


if __name__ == "__main__":
    main()
