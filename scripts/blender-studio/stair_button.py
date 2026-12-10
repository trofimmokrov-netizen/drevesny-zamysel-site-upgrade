"""Render the staircase button animation as a transparent WebP sprite strip."""

import argparse
from array import array
from math import atan2
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector


SITE_ROOT = Path(__file__).resolve().parents[2]
WIDTH, HEIGHT, FRAMES = 128, 96, 13


def material(name, color, metallic=0):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*color, 1)
    result.use_nodes = True
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = 0.34
    shader.inputs["Metallic"].default_value = metallic
    return result


def slab(name, position, dimensions, surface, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=position)
    part = bpy.context.object
    part.name = name
    part.scale = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    edge = part.modifiers.new("Soft edges", "BEVEL")
    edge.width = bevel
    edge.segments = 4
    part.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    part.data.materials.append(surface)
    return part


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def area_light(name, position, energy, size, color):
    light = bpy.data.lights.new(name, "AREA")
    light.energy, light.size, light.color = energy, size, color
    obj = bpy.data.objects.new(name, light)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = position
    aim(obj, (0, 0, 0.62))


def make_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    oak = material("Warm oak", (0.65, 0.36, 0.15))
    steel = material("Graphite steel", (0.18, 0.21, 0.18), metallic=0.45)
    for index in range(4):
        position = Vector(((index - 1.5) * 0.55, 0, index * 0.32 + 0.18))
        tread = slab(f"Oak tread {index + 1}", position, (0.68, 1.05, 0.14), oak, 0.055)
        slab(f"Bracket {index + 1}", position - Vector((0, 0, 0.13)), (0.49, 0.72, 0.15), steel, 0.028)
        lift_start = 1 + index
        for frame, offset in ((1, 0), (lift_start, 0), (lift_start + 3, 0.24), (lift_start + 8, 0), (FRAMES, 0)):
            tread.location = position + Vector((-0.15 * offset, 0, offset))
            tread.keyframe_insert("location", frame=frame)

    beam = slab("Central stringer", (0, 0, 0.41), (2.16, 0.24, 0.19), steel, 0.046)
    beam.rotation_euler.y = -atan2(0.32, 0.55)

    lens = bpy.data.cameras.new("Button camera")
    camera = bpy.data.objects.new("Button camera", lens)
    scene.collection.objects.link(camera)
    camera.location = (2.0, -6.2, 3.2)
    aim(camera, (0, 0, 0.66))
    lens.type = "ORTHO"
    lens.ortho_scale = 2.64
    scene.camera = camera
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (0.24, 0.24, 0.24)
    area_light("Key", (-3, -4, 5), 480, 4, (1.0, 0.89, 0.71))
    area_light("Rim", (2.7, 2.2, 4), 550, 3, (1.0, 0.94, 0.84))
    area_light("Fill", (2, -4, 1.2), 125, 3, (0.81, 0.89, 1.0))

    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 12
    scene.render.film_transparent = True
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, FRAMES
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    return scene


def render_strip(scene, output, private):
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    private.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = "//stair-button-"
    bpy.ops.wm.save_as_mainfile(filepath=str(private / "stair-button.blend"), compress=True)

    with TemporaryDirectory(prefix="stair-button-", dir=private) as temporary:
        work = Path(temporary)
        scene.render.filepath = str(work / "frame-")
        bpy.ops.render.render(animation=True)

        strip = bpy.data.images.new("Stair button strip", width=WIDTH * FRAMES, height=HEIGHT, alpha=True)
        stride = WIDTH * 4
        frame_pixels = array("f", [0]) * (stride * HEIGHT)
        strip_pixels = array("f", [0]) * (stride * FRAMES * HEIGHT)
        for column, frame in enumerate(range(1, FRAMES + 1)):
            image = bpy.data.images.load(str(Path(scene.render.frame_path(frame=frame))))
            image.pixels.foreach_get(frame_pixels)
            for row in range(HEIGHT):
                start = (row * FRAMES + column) * stride
                strip_pixels[start:start + stride] = frame_pixels[row * stride:(row + 1) * stride]
            bpy.data.images.remove(image)
        strip.pixels.foreach_set(strip_pixels)
        strip.file_format = "WEBP"
        strip.filepath_raw = str(work / output.name)
        strip.save()
        (work / output.name).replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=SITE_ROOT / "assets/media/blender/stair-button.webp")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    private = args.private_dir.resolve()
    if private.is_relative_to(SITE_ROOT):
        raise ValueError("Keep the editable Blender file outside the public directory")
    render_strip(make_scene(), args.output.resolve(), private)


if __name__ == "__main__":
    main()
