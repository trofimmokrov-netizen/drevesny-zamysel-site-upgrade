"""Build editable product scenes and publish the selected web exports."""

import argparse
import importlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
ASSETS = {
    "monokosour": "monocosour",
    "cantilever": "cantilever",
    "river-table": "river_table",
    "spiral": "spiral",
    "stringers": "stringers",
    "concrete-cladding": "concrete_cladding",
    "wood-finishes": "wood_finishes",
}
TASKS = ("scene", "stills", "animation", "model", "cutout", "textures")


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset", choices=("all", *ASSETS), nargs="+", default=("all",))
    parser.add_argument("--private-dir", type=Path, required=True,
                        help="Directory outside the website for .blend files and render frames.")
    parser.add_argument("--config", type=Path, help="JSON file keyed by asset name.")
    parser.add_argument("--tasks", choices=TASKS, nargs="+", default=TASKS)
    parser.add_argument("--engine", choices=("cycles", "eevee"), default="cycles")
    parser.add_argument("--device", choices=("cpu", "cuda", "optix"), default="cpu")
    parser.add_argument("--quality", choices=("preview", "web"), default="web")
    parser.add_argument("--samples", type=int, help="Override the render sample count.")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def material(name, color, roughness):
    value = bpy.data.materials.new(name)
    value.use_nodes = True
    shader = value.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    return value


def studio_floor(collection):
    # A continuous sweep avoids a hard horizon behind the product.
    cross_section = [(-12, 0), (5.8, 0)]
    cross_section.extend(
        (5.8 + 3 * math.sin(angle), 3 * (1 - math.cos(angle)))
        for angle in (index * math.pi / 48 for index in range(1, 25))
    )
    cross_section.append((8.8, 10))
    vertices = [(x, y, z - 0.008) for y, z in cross_section for x in (-19, 19)]
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(cross_section) - 1)]
    mesh = bpy.data.meshes.new("Studio sweep")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = True
    surface = bpy.data.objects.new("Warm stone backdrop", mesh)
    surface.data.materials.append(material("Warm plaster | studio", (0.25, 0.205, 0.158), 0.74))
    collection.objects.link(surface)
    return surface


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def area_light(collection, name, location, target, power, color, size, size_y=None):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = color
    data.shape = "DISK" if size_y is None else "RECTANGLE"
    data.size = size
    if size_y is not None:
        data.size_y = size_y
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = location
    aim(obj, target)


def stage(asset, design):
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "METERS"
    world = bpy.data.worlds.new("Soft warm studio environment")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.55, 0.59, 0.66, 1)
    background.inputs["Strength"].default_value = 0.34 if asset != "cantilever" else 0.19
    scene.world = world

    product = bpy.data.collections.new("Product | editable parts")
    stage_collection = bpy.data.collections.new("Studio | camera and lighting")
    scene.collection.children.link(product)
    scene.collection.children.link(stage_collection)
    for obj in design["objects"]:
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)
        product.objects.link(obj)
    ground = studio_floor(stage_collection)

    target = Vector(design["target"])
    direction = (Vector(design["camera"]) - target).normalized()
    side = Vector((-direction.y, direction.x, 0)).normalized()
    front = Vector((direction.x, direction.y, 0)).normalized()
    key_power = {
        "monokosour": 1160, "cantilever": 540, "river-table": 820,
        "spiral": 1050, "stringers": 1120, "concrete-cladding": 1020, "wood-finishes": 660,
    }[asset]
    area_light(stage_collection, "Key | large warm window",
               target + 3 * front + 2.4 * side + Vector((0, 0, 4.0)), target,
               key_power, (1.0, 0.85, 0.70), 4.2, 3.2)
    area_light(stage_collection, "Fill | soft neutral",
               target + 3.6 * front - 2.85 * side + Vector((0, 0, 2.1)), target,
               key_power * 0.37, (0.80, 0.88, 1.0), 4.4)
    area_light(stage_collection, "Rim | warm strip",
               target - 3.0 * front - 0.9 * side + Vector((0, 0, 4.0)), target,
               key_power * 0.79, (1.0, 0.72, 0.47), 3.4, 1.2)

    data = bpy.data.cameras.new("Product | main view")
    data.type = "ORTHO"
    data.ortho_scale = design["ortho_scale"]
    camera = bpy.data.objects.new(data.name, data)
    stage_collection.objects.link(camera)
    camera.location = design["camera"]
    aim(camera, target)
    scene.camera = camera
    scene.render.fps = 24
    scene["studio_asset"] = asset
    return ground


def configure_render(scene, engine, dimensions, samples):
    scene.render.engine = "BLENDER_EEVEE" if engine == "eevee" else "CYCLES"
    if engine == "cycles":
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        scene.cycles.adaptive_threshold = 0.045
        scene.cycles.max_bounces = 8
        scene.cycles.transparent_max_bounces = 8
    elif hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = samples
    scene.render.resolution_x, scene.render.resolution_y = dimensions
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"


def configure_device(scene, arguments):
    if arguments.engine != "cycles" or arguments.device == "cpu":
        return
    backend = arguments.device.upper()
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = backend
    preferences.refresh_devices()
    devices = [device for device in preferences.devices if device.type == backend]
    if not devices:
        raise RuntimeError(f"No {backend} device is available. Use --device cpu.")
    for device in preferences.devices:
        device.use = device.type == backend
    scene.cycles.device = "GPU"
    print(f"STUDIO DEVICE {backend}: {', '.join(device.name for device in devices)}", flush=True)


def render_still(scene, destination, ffmpeg):
    destination.parent.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.color_mode = "RGBA" if scene.render.film_transparent else "RGB"
    if destination.suffix == ".webp":
        try:
            scene.render.image_settings.file_format = "WEBP"
        except TypeError:
            intermediate = destination.with_suffix(".png")
            scene.render.image_settings.file_format = "PNG"
            scene.render.filepath = str(intermediate)
            bpy.ops.render.render(write_still=True)
            subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(intermediate),
                            "-quality", "84", str(destination)], check=True)
            intermediate.unlink()
            return
        scene.render.image_settings.quality = 85
    else:
        scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(destination)
    bpy.ops.render.render(write_still=True)


def make_stills(asset, design, scene, directory, arguments):
    frame = design.get("frame", 1)
    scene.frame_set(frame)
    if arguments.quality == "preview":
        render_still(scene, directory / f"{asset}.webp", arguments.ffmpeg)
        return
    render_still(scene, directory / f"{asset}.webp", arguments.ffmpeg)

    camera = scene.camera
    original_location = camera.location.copy()
    original_rotation = camera.rotation_euler.copy()
    full_scale = camera.data.ortho_scale
    target = Vector(design["target"])
    offsets = {
        "monokosour": (0.0, 0.02, -0.02),
        "cantilever": (-0.10, -0.15, -0.10),
        "river-table": (0.02, 0.10, 0.24),
    }
    offset = Vector(design.get("detail_offset", offsets.get(asset, (0, 0, 0))))
    camera.location += offset
    if asset == "river-table":
        camera.location.z += 1.2
    aim(camera, target + offset)
    camera.data.ortho_scale = full_scale * (0.43 if asset == "river-table" else 0.51)
    scene.render.resolution_x = 990
    scene.render.resolution_y = 660
    render_still(scene, directory / f"{asset}-detail.webp", arguments.ffmpeg)
    camera.location = original_location
    camera.rotation_euler = original_rotation
    camera.data.ortho_scale = full_scale


def export_table(scene, design, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    scene.frame_set(design.get("frame", 1))
    bpy.ops.object.select_all(action="DESELECT")
    replacements = design.get("web_materials", {})
    original = []
    for obj in design["objects"]:
        if obj.type != "MESH":
            continue
        obj.select_set(True)
        for slot in obj.material_slots:
            source = slot.material
            if source and source.name in replacements:
                original.append((slot, source))
                slot.material = replacements[source.name]
    try:
        result = bpy.ops.export_scene.gltf(
            filepath=str(destination), export_format="GLB", use_selection=True,
            export_apply=True, export_animations=False, export_extras=False,
        )
        if "FINISHED" not in result:
            raise RuntimeError(f"GLB export failed for {destination}")
    finally:
        for slot, source in original:
            slot.material = source


def build_asset(asset, config, arguments):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    scene = bpy.context.scene
    if asset == "monokosour":
        config = {"render_aspect": 1.5, **config}
    module = importlib.import_module(ASSETS[asset])
    design = module.build(config)
    backdrop = stage(asset, design)
    preview = arguments.quality == "preview"
    dimensions = (690, 460) if preview else (1440, 960)
    configure_render(scene, arguments.engine, dimensions, arguments.samples or (16 if preview else 36))
    configure_device(scene, arguments)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(arguments.private_dir / "renders" / f"{asset}-")
    if design.get("animation"):
        scene.frame_start, scene.frame_end = design["animation_range"]
    scene.frame_set(design.get("frame", 1))
    work = arguments.private_dir / ("preview" if preview else "renders") / asset
    work.mkdir(parents=True, exist_ok=True)
    images = work if preview else SITE / "assets" / "images" / "blender"

    if "scene" in arguments.tasks:
        bpy.ops.file.pack_all()
        source = arguments.private_dir / "scenes" / f"{asset}{'-preview' if preview else ''}.blend"
        source.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(source), compress=True)
    if "stills" in arguments.tasks:
        make_stills(asset, design, scene, images, arguments)
    if asset == "river-table" and "model" in arguments.tasks:
        models = work if preview else SITE / "assets" / "models" / "blender"
        export_table(scene, design, models / f"{asset}.glb")
    if asset == "river-table" and "cutout" in arguments.tasks and not preview:
        backdrop.hide_render = True
        scene.render.film_transparent = True
        configure_render(scene, arguments.engine, (960, 640), 40)
        render_still(scene, images / f"{asset}-cutout.png", arguments.ffmpeg)
    if "textures" in arguments.tasks and asset == "wood-finishes":
        textures = module.export_textures(config, work / "textures")
        if not preview:
            samples = images / "wood"
            samples.mkdir(parents=True, exist_ok=True)
            for maps in textures.values():
                for path in maps.values():
                    if path.name.endswith("-base-color.webp"):
                        (samples / path.name).write_bytes(path.read_bytes())
    if design.get("animation") and "animation" in arguments.tasks:
        from assembly import render_assembly

        videos = work if preview else SITE / "assets" / "media" / "blender"
        render_assembly(scene, videos / f"{asset}-assembly.mp4", arguments.ffmpeg,
                        design["animation_range"], dimensions=(384, 256) if preview else (720, 480),
                        frame_step=4 if preview else 1)
    print(f"STUDIO FINISHED {asset}", flush=True)


def main():
    arguments = parse_arguments()
    arguments.private_dir = arguments.private_dir.resolve()
    if arguments.private_dir == SITE or arguments.private_dir.is_relative_to(SITE):
        raise ValueError("The private Blender directory must be outside the website.")
    if arguments.samples is not None and not 1 <= arguments.samples <= 1024:
        raise ValueError("Render samples must be between 1 and 1024.")
    if os.name == "nt" and arguments.ffmpeg != "ffmpeg":
        arguments.ffmpeg = str(Path(arguments.ffmpeg).resolve(strict=True))
    projects = json.loads(arguments.config.read_text(encoding="utf-8-sig")) if arguments.config else {}
    if not isinstance(projects, dict) or set(projects) - set(ASSETS):
        raise ValueError("Expected configuration keyed by asset name.")
    assets = ASSETS if "all" in arguments.asset else dict.fromkeys(arguments.asset)
    for asset in assets:
        config = projects.get(asset, {})
        if not isinstance(config, dict):
            raise ValueError(f"{asset} configuration must be an object.")
        build_asset(asset, config, arguments)


if __name__ == "__main__":
    main()
