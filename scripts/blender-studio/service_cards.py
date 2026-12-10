"""Render editable lighting and renovation studies for the service cards."""

import argparse
from math import radians
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stair_button import SITE_ROOT, aim, area_light, material, slab


SIZE = (288, 216)
OAK_MAPS = SITE_ROOT / "assets/images/blender/wood"


def oak_material():
    oak = material("Honey-oiled oak", (0.43, 0.23, 0.085))
    nodes, links = oak.node_tree.nodes, oak.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Coat Weight"].default_value = 0.12
    shader.inputs["Coat Roughness"].default_value = 0.38
    coords = nodes.new("ShaderNodeTexCoord")
    coords.location = (-580, 40)
    for kind, socket, row in (("base-color", "Base Color", 230), ("roughness", "Roughness", -90)):
        texture = nodes.new("ShaderNodeTexImage")
        texture.label = f"Honey oak · {kind}"
        texture.location = (-350, row)
        texture.image = bpy.data.images.load(str(OAK_MAPS / f"warm-oak-{kind}.webp"), check_existing=True)
        texture.image.colorspace_settings.name = "sRGB" if kind == "base-color" else "Non-Color"
        texture.image.pack()
        links.new(coords.outputs["Generated"], texture.inputs["Vector"])
        links.new(texture.outputs["Color"], shader.inputs[socket])
    return oak


def configure_scene(camera_position, subject, scale, background):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    lens = bpy.data.cameras.new("Service card camera")
    camera = bpy.data.objects.new("Service card camera", lens)
    scene.collection.objects.link(camera)
    camera.location = camera_position
    aim(camera, subject)
    lens.type = "ORTHO"
    lens.ortho_scale = scale
    scene.camera = camera
    scene.world = bpy.data.worlds.new("Evergreen studio")
    scene.world.color = (0.20, 0.25, 0.22)
    area_light("Soft key", (-3.7, -4.8, 5.2), 380, 4.5, (1.0, 0.87, 0.72))
    area_light("Top rim", (3.6, 2.5, 4.6), 520, 3.2, (0.99, 0.97, 0.82))
    area_light("Cool fill", (2.2, -4.1, 2.7), 180, 3.5, (0.76, 0.89, 1.0))

    backdrop = material("Matte evergreen studio", background)
    backdrop.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = 0.72
    slab("Studio ground", (0, 0, -0.07), (30, 30, 0.12), backdrop, 0.01)

    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.quality = 86
    return scene, backdrop


def lighting_study(backdrop):
    oak = oak_material()
    track = material("Recessed graphite profile", (0.045, 0.055, 0.053), metallic=0.50)
    lens = material("Amber diffuser", (0.91, 0.48, 0.13))
    shader = lens.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Emission Color"].default_value = (1.0, 0.53, 0.16, 1.0)
    shader.inputs["Emission Strength"].default_value = 2.8
    slab("Evergreen stair wall", (0, 0.73, 1.9), (24, 0.15, 5), backdrop, 0.014)
    for index in range(3):
        x = (index - 1) * 0.59
        z = 0.40 + index * 0.38
        slab(f"Oak tread {index + 1}", (x, 0, z), (0.74, 1.24, 0.145), oak, 0.026)
        slab(f"Recessed track {index + 1}", (x - 0.337, -0.013, z - 0.07), (0.056, 1.17, 0.045), track, 0.011)
        slab(f"Amber lens {index + 1}", (x - 0.356, -0.013, z - 0.073), (0.025, 1.11, 0.018), lens, 0.007)
        light = bpy.data.lights.new(f"Warm light under tread {index + 1}", "AREA")
        light.shape = "RECTANGLE"
        light.energy = 21
        light.size, light.size_y = 0.07, 0.98
        light.color = (1.0, 0.54, 0.19)
        emitter = bpy.data.objects.new(light.name, light)
        bpy.context.scene.collection.objects.link(emitter)
        emitter.location = (x - 0.34, -0.02, z - 0.102)
        aim(emitter, (x - 0.59, 0.01, z - 0.48))


def screw(name, x, y, z, steel):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.065, depth=0.035, location=(x, y, z))
    head = bpy.context.object
    head.name = name
    head.data.materials.append(steel)
    stem = slab(f"{name} stem", (x, y, z - 0.061), (0.042, 0.042, 0.106), steel, 0.011)
    stem.rotation_euler.z = radians(30)


def renovation_study(_backdrop):
    oak = oak_material()
    steel = material("Graphite powder-coated steel", (0.105, 0.125, 0.123), metallic=0.38)
    fastener = material("Brushed steel fasteners", (0.42, 0.44, 0.41), metallic=0.67)
    tread = slab("Replacement oak tread", (0.08, 0.05, 0.99), (1.35, 1.66, 0.17), oak, 0.034)
    tread.rotation_euler.z = radians(-8)
    slab("Steel mounting plate", (0, 0, 0.50), (1.10, 1.39, 0.072), steel, 0.023)
    for side in (-1, 1):
        y = side * 0.45
        brace = slab("Diagonal support brace", (0.10, y, 0.25), (1.02, 0.115, 0.095), steel, 0.018)
        brace.rotation_euler.y = radians(-23)
        slab("Rear fixing flange", (0.49, y, 0.23), (0.12, 0.27, 0.46), steel, 0.023)
        screw("Fixing bolt", -0.52, side * 0.58, 0.69, fastener)


def render_study(asset, definition, private, web, backdrop):
    model, position, target, scale = definition
    name = f"service-{asset}"
    scene, background = configure_scene(position, target, scale, backdrop)
    model(background)
    scene.render.filepath = f"//{name}.webp"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    bpy.ops.wm.save_as_mainfile(filepath=str(private / f"{name}.blend"), compress=True)
    with TemporaryDirectory(prefix=f".{name}-", dir=web) as temporary:
        output = Path(temporary) / f"{name}.webp"
        scene.render.filepath = str(output)
        bpy.ops.render.render(write_still=True)
        if output.stat().st_size > 35 * 1024:
            raise RuntimeError(f"{name} exceeds the 35 KiB card budget")
        output.replace(web / output.name)


def main():
    models = {
        "lighting": (lighting_study, (-2.9, -5.3, 2.42), (0.02, 0.08, 0.75), 2.65),
        "renovation": (renovation_study, (-3.4, -5.1, 3.28), (0.02, 0.03, 0.52), 2.65),
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", type=Path, required=True)
    parser.add_argument("--web-dir", type=Path, default=SITE_ROOT / "assets/media/blender")
    parser.add_argument("--asset", choices=models)
    parser.add_argument("--backdrop", nargs=3, type=float, default=(0.035, 0.067, 0.051), metavar=("R", "G", "B"),
                        help="Linear RGB for the studio surface, each component between 0 and 1")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    private = args.private_dir.resolve()
    if private.is_relative_to(SITE_ROOT):
        raise ValueError("Keep the editable Blender files outside the public directory")
    if not all(0 <= channel <= 1 for channel in args.backdrop):
        parser.error("--backdrop channels must be between 0 and 1")

    scenes = private / "scenes"
    scenes.mkdir(parents=True, exist_ok=True)
    web = args.web_dir.resolve()
    web.mkdir(parents=True, exist_ok=True)
    for asset in (args.asset,) if args.asset else models:
        render_study(asset, models[asset], scenes, web, args.backdrop)


if __name__ == "__main__":
    main()
