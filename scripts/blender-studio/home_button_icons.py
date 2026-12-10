"""Render the homepage's plan, enquiry and warranty icons as transparent WebP strips."""

import argparse
from math import radians
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stair_button import FRAMES, HEIGHT, SITE_ROOT, WIDTH, aim, area_light, material, render_strip, slab


def group(name, pieces):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    for piece in pieces:
        piece.parent = obj
    return obj


def motion(obj, poses):
    for frame, x, y, angle in poses:
        obj.location = (x, y, 0)
        obj.rotation_euler.z = radians(angle)
        obj.keyframe_insert("location", frame=frame)
        obj.keyframe_insert("rotation_euler", frame=frame)


def project_icon():
    oak = material("Golden oak sample", (0.62, 0.32, 0.12))
    walnut = material("Dark oak sample", (0.30, 0.15, 0.065))
    paper = material("Ivory drawing paper", (0.92, 0.82, 0.62))
    ink = material("Graphite floor plan", (0.12, 0.20, 0.15))

    lower = slab("Deep oak sample", (0, 0, 0), (1.77, 1.12, 0.13), walnut, 0.054)
    upper = slab("Golden oak sample", (0, 0, 0.132), (1.74, 1.11, 0.13), oak, 0.054)
    drawing = [slab("Floor plan sheet", (0, 0, 0.247), (1.70, 1.09, 0.095), paper, 0.040)]
    for name, x, y, width, length in (
        ("North wall", 0, 0.31, 1.20, 0.054),
        ("West wall", -0.57, 0, 0.054, 0.63),
        ("East wall", 0.57, 0, 0.054, 0.63),
        ("South wall left", -0.40, -0.31, 0.36, 0.054),
        ("South wall right", 0.23, -0.31, 0.70, 0.054),
        ("Interior wall", 0.06, 0.15, 0.054, 0.33),
    ):
        drawing.append(slab(name, (x, y, 0.30), (width, length, 0.016), ink, 0.006))

    motion(group("Lower sample slide", [lower]), ((1, -0.10, -0.10, -5), (5, -0.21, -0.14, -17), (FRAMES, -0.10, -0.10, -5)))
    motion(group("Upper sample slide", [upper]), ((1, 0.02, -0.04, 2), (6, 0.19, -0.06, 12), (FRAMES, 0.02, -0.04, 2)))
    motion(group("Plan sheet slide", drawing), ((1, -0.03, 0.07, -7), (7, -0.10, 0.24, -12), (FRAMES, -0.03, 0.07, -7)))


def face(name, points, height, surface):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, y, height) for x, y in points], [], [tuple(range(len(points)))])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(surface)
    return obj


def contact_icon():
    back = material("Oak envelope backing", (0.50, 0.25, 0.09))
    kraft = material("Golden kraft sides", (0.68, 0.39, 0.16))
    edge = material("Warm kraft front", (0.88, 0.53, 0.23))
    paper = material("Ivory note", (0.98, 0.89, 0.71))
    ink = material("Graphite lettering", (0.15, 0.24, 0.19))

    slab("Envelope backing", (0, -0.17, 0), (1.90, 1.00, 0.14), back, 0.06)
    note = [slab("Message paper", (0, 0.17, 0.124), (1.51, 0.84, 0.08), paper, 0.042)]
    for index, width in enumerate((0.93, 0.68)):
        note.append(slab(f"Message line {index + 1}", (-0.48 + width / 2, 0.41 - 0.128 * index, 0.172),
                         (width, 0.054, 0.016), ink, 0.006))
    motion(group("Note slides out", note), ((1, 0, 0, 0), (3, 0, 0, 0), (8, -0.09, 0.26, 6), (FRAMES, 0, 0, 0)))

    face("Left fold", ((-0.94, -0.65), (0.16, -0.48), (-0.94, 0.29)), 0.209, kraft)
    face("Right fold", ((-0.15, -0.48), (0.94, -0.65), (0.94, 0.29)), 0.209, kraft)
    face("Front flap", ((-0.94, -0.65), (0.94, -0.65), (0, -0.08)), 0.222, edge)


def relief(name, points, height, surface, thickness, rounding):
    obj = face(name, points, height, surface)
    solidify = obj.modifiers.new("Backing", "SOLIDIFY")
    solidify.thickness = thickness
    bevel = obj.modifiers.new("Soft edges", "BEVEL")
    bevel.width = rounding
    bevel.segments = 4
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def warranty_icon():
    brass = material("Brushed brass rim", (0.73, 0.43, 0.17), metallic=0.52)
    oak = material("Warm oak plaque", (0.37, 0.16, 0.063))
    ivory = material("Ivory check", (0.94, 0.84, 0.65))
    shield = (
        (0, 0.80), (-0.58, 0.65), (-0.73, 0.49), (-0.61, -0.23),
        (-0.42, -0.51), (0, -0.81), (0.42, -0.51), (0.61, -0.23),
        (0.73, 0.49), (0.58, 0.65),
    )
    relief("Brass frame", shield, 0.07, brass, 0.18, 0.050)
    inset = [(0.84 * x, 0.84 * y) for x, y in shield]
    relief("Oak inlay", inset, 0.125, oak, 0.074, 0.028)
    mark = ((-0.43, -0.02), (-0.15, -0.36), (0.45, 0.26), (0.28, 0.43), (-0.15, -0.02), (-0.28, 0.13))
    tick = relief("Raised ivory check", mark, 0.203, ivory, 0.084, 0.032)
    motion(tick, ((1, 0, 0, 0), (5, 0.008, 0.088, 6), (9, 0, -0.018, -2), (FRAMES, 0, 0, 0)))


def studio(angle, scale):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    lens = bpy.data.cameras.new("Button camera")
    camera = bpy.data.objects.new("Button camera", lens)
    scene.collection.objects.link(camera)
    camera.location = angle
    aim(camera, (0, 0.06, 0.12))
    lens.type = "ORTHO"
    lens.ortho_scale = scale
    scene.camera = camera
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (0.24, 0.24, 0.24)
    area_light("Key", (-3.0, -4.0, 5.0), 480, 4, (1.0, 0.89, 0.71))
    area_light("Rim", (2.7, 2.2, 4.0), 550, 3, (1.0, 0.94, 0.84))
    area_light("Fill", (2.0, -4.0, 1.2), 125, 3, (0.81, 0.89, 1.0))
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


def main():
    models = {
        "project-button": (project_icon, (1.3, -3.2, 6.8), 3.12),
        "contact-button": (contact_icon, (0.63, -3.55, 6.5), 2.46),
        "warranty-mark": (warranty_icon, (0.9, -2.35, 7.3), 2.48),
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", type=Path, required=True)
    parser.add_argument("--web-dir", type=Path, default=SITE_ROOT / "assets/media/blender")
    parser.add_argument("--icon", choices=models)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    private = args.private_dir.resolve()
    if private.is_relative_to(SITE_ROOT):
        raise ValueError("Keep the editable Blender files outside the public directory")

    for name in (args.icon,) if args.icon else models:
        model, angle, scale = models[name]
        scene = studio(angle, scale)
        model()
        scene.frame_set(1)
        output = args.web_dir.resolve() / f"{name}.webp"
        scene_dir = private / name
        render_strip(scene, output, scene_dir)
        (scene_dir / "stair-button.blend").replace(scene_dir / f"{name}.blend")


if __name__ == "__main__":
    main()
