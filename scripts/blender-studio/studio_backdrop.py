"""Render a quiet evergreen relief behind the workshop's video cards."""

import argparse
from math import cos, sin, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stair_button import SITE_ROOT, aim, material


NAME = "studio-backdrop"
SIZE = (640, 360)
LIMIT = 22 * 1024


def stained_oak():
    surface = material("Matte evergreen oak", (0.014, 0.028, 0.019))
    nodes, links = surface.node_tree.nodes, surface.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = 0.57
    shader.inputs["Emission Color"].default_value = (0.003, 0.007, 0.005, 1)
    shader.inputs["Emission Strength"].default_value = 1

    coordinates = nodes.new("ShaderNodeTexCoord")
    grain_scale = nodes.new("ShaderNodeMapping")
    grain_scale.inputs["Rotation"].default_value = (0, 0, -0.61)
    grain_scale.inputs["Scale"].default_value = (2.5, 37, 1)
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 5.3
    grain.inputs["Detail"].default_value = 3

    shades = nodes.new("ShaderNodeValToRGB")
    shades.color_ramp.elements[0].position = 0.20
    shades.color_ramp.elements[0].color = (0.010, 0.020, 0.014, 1)
    shades.color_ramp.elements[1].position = 0.82
    shades.color_ramp.elements[1].color = (0.026, 0.048, 0.033, 1)
    links.new(coordinates.outputs["Generated"], grain_scale.inputs["Vector"])
    links.new(grain_scale.outputs["Vector"], grain.inputs["Vector"])
    links.new(grain.outputs["Fac"], shades.inputs["Fac"])
    links.new(shades.outputs["Color"], shader.inputs["Base Color"])
    return surface


def carved_field(scene):
    columns, rows = 336, 188
    vertices = []
    quads = []
    for row in range(rows):
        y = 5.1 * (row / (rows - 1) - 0.5)
        for column in range(columns):
            x = 9.2 * (column / (columns - 1) - 0.5)
            edge = min(1, max(0, (x + 0.18 - 0.21 * y) / 3.5))
            strength = edge * edge * (3 - 2 * edge)
            axis = -0.57 * x + 0.82 * y + 0.085 * sin(0.85 * x + 0.45 * y)
            groove = (0.5 + 0.5 * cos(tau * axis / 0.168)) ** 1.75
            grain_depth = 0.026 * strength * (0.8 + 0.2 * sin(1.7 * x - 0.7 * y))
            vertices.append((x, y, -grain_depth * groove))

            if row and column:
                index = row * columns + column
                quads.append((index - columns - 1, index - columns, index, index - 1))

    mesh = bpy.data.meshes.new("Carved oak surface")
    mesh.from_pydata(vertices, [], quads)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = True
    field = bpy.data.objects.new("Evergreen rib relief", mesh)
    field.data.materials.append(stained_oak())
    scene.collection.objects.link(field)


def studio_light(scene, name, position, target, energy, size, color):
    light = bpy.data.lights.new(name, "AREA")
    light.energy, light.size, light.color = energy, size, color
    lamp = bpy.data.objects.new(name, light)
    scene.collection.objects.link(lamp)
    lamp.location = position
    aim(lamp, target)


def make_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    carved_field(scene)
    studio_light(scene, "Warm grazing light", (5.1, 1.85, 1.2), (1.35, 0.08, 0), 118, 2.2, (1.0, 0.94, 0.84))
    studio_light(scene, "Low ambient fill", (0, -1.7, 4.7), (0, 0, 0), 88, 6, (0.85, 0.95, 1.0))

    lens = bpy.data.cameras.new("Relief camera")
    lens.type, lens.ortho_scale = "ORTHO", 8.0
    camera = bpy.data.objects.new("Relief camera", lens)
    scene.collection.objects.link(camera)
    camera.location = (0, 0, 8)
    scene.camera = camera

    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.quality = 80
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", type=Path, required=True)
    parser.add_argument("--web-dir", type=Path, default=SITE_ROOT / "assets/media/blender")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    private = args.private_dir.resolve()
    if private.is_relative_to(SITE_ROOT):
        raise ValueError("Keep the editable Blender file outside the public directory")
    scenes = private / "scenes"
    scenes.mkdir(parents=True, exist_ok=True)
    web = args.web_dir.resolve()
    web.mkdir(parents=True, exist_ok=True)

    scene = make_scene()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    scene.render.filepath = f"//{NAME}.webp"
    bpy.ops.wm.save_as_mainfile(filepath=str(scenes / f"{NAME}.blend"), compress=True)
    with TemporaryDirectory(prefix=f".{NAME}-", dir=web) as temporary:
        output = Path(temporary) / f"{NAME}.webp"
        scene.render.filepath = str(output)
        bpy.ops.render.render(write_still=True)
        if output.stat().st_size > LIMIT:
            raise RuntimeError(f"{NAME} exceeds the 22 KiB backdrop budget")
        output.replace(web / output.name)


if __name__ == "__main__":
    main()
