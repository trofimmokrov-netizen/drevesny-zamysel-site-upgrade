"""Render wood samples with a shared board, camera, and neutral studio lighting."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stair_button import SITE_ROOT, aim, area_light, material, slab


WOOD_MAPS = SITE_ROOT / "assets/images/blender/wood"
WOODS = {
    "american-white-oak": "American white oak",
    "hard-maple": "Sugar maple",
    "american-walnut": "American walnut",
}
SIZE = (480, 320)
MAX_BYTES = 40 * 1024
BOARD_SIZE = (2.62, 1.65, 0.18)


def wood_material(key, label):
    surface = material(label, (0.50, 0.50, 0.50))
    surface.use_fake_user = True
    nodes, links = surface.node_tree.nodes, surface.node_tree.links
    shader = nodes.get("Principled BSDF")
    coords = nodes.new("ShaderNodeTexCoord")
    coords.location = (-640, 60)
    for kind, socket, row in (
        ("base-color", "Base Color", 300),
        ("roughness", "Roughness", -20),
        ("normal", "Normal", -340),
    ):
        texture = nodes.new("ShaderNodeTexImage")
        texture.label = f"{label} / {kind}"
        texture.location = (-420, row)
        texture.image = bpy.data.images.load(str(WOOD_MAPS / f"{key}-{kind}.webp"), check_existing=True)
        texture.image.colorspace_settings.name = "sRGB" if kind == "base-color" else "Non-Color"
        texture.image.pack()
        texture.extension = "EXTEND"
        links.new(coords.outputs["UV"], texture.inputs["Vector"])

        output = texture.outputs["Color"]
        if kind == "normal":
            normal = nodes.new("ShaderNodeNormalMap")
            normal.location = (-160, row)
            normal.inputs["Strength"].default_value = 0.45
            links.new(output, normal.inputs["Color"])
            output = normal.outputs["Normal"]
        links.new(output, shader.inputs[socket])
    return surface


def map_board(board):
    mesh = board.data
    uv = mesh.uv_layers.active
    length, width, _ = BOARD_SIZE
    # Grain runs along V in the existing maps. Each long edge uses the same scale as the face.
    for face in mesh.polygons:
        for index in face.loop_indices:
            x, y, z = mesh.vertices[mesh.loops[index].vertex_index].co
            if abs(face.normal.z) > 0.5:
                uv.data[index].uv = (0.5 + y / width, 0.5 + x / length)
            elif abs(face.normal.y) > 0.5:
                uv.data[index].uv = (0.5 + z / width, 0.5 + x / length)
            else:
                uv.data[index].uv = (0.5 + z / width, 0.5 + y / length)


def make_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("Neutral studio")
    scene.world.color = (0.20, 0.20, 0.20)

    lens = bpy.data.cameras.new("Wood sample camera")
    lens.type = "ORTHO"
    lens.ortho_scale = 3.30
    camera = bpy.data.objects.new("Wood sample camera", lens)
    scene.collection.objects.link(camera)
    camera.location = (1.3, -4.5, 6.9)
    aim(camera, (0, 0, 0.08))
    scene.camera = camera

    area_light("Neutral key", (-3.5, -2.0, 4.5), 330, 4.2, (1.0, 1.0, 1.0))
    area_light("Neutral fill", (2.9, -1.0, 3.6), 145, 3.9, (1.0, 1.0, 1.0))
    area_light("Neutral rim", (0.0, 3.2, 4.0), 245, 4.1, (1.0, 1.0, 1.0))

    floor = material("Matte neutral gray", (0.17, 0.17, 0.17))
    floor.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = 0.86
    slab("Studio ground", (0, 0, -0.07), (30, 30, 0.12), floor, 0.01)

    surfaces = {key: wood_material(key, label) for key, label in WOODS.items()}
    board = slab("Wood sample", (0, 0, BOARD_SIZE[2] / 2), BOARD_SIZE, next(iter(surfaces.values())), 0.032)
    map_board(board)

    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.quality = 88
    return scene, board, surfaces


def render_samples(private, web):
    scene, board, surfaces = make_scene()
    scene.render.filepath = f"//wood-sample-{next(iter(surfaces))}.webp"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    bpy.ops.wm.save_as_mainfile(filepath=str(private / "scenes/wood-comparison.blend"), compress=True)

    with TemporaryDirectory(prefix=".wood-comparison-", dir=web) as temporary:
        outputs = []
        for key, surface in surfaces.items():
            board.data.materials[0] = surface
            output = Path(temporary) / f"wood-sample-{key}.webp"
            scene.render.filepath = str(output)
            bpy.ops.render.render(write_still=True)
            if output.stat().st_size > MAX_BYTES:
                raise RuntimeError(f"{output.name} exceeds the 40 KiB sample budget")
            outputs.append(output)

        for output in outputs:
            output.replace(web / output.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", type=Path, required=True)
    parser.add_argument("--web-dir", type=Path, default=SITE_ROOT / "assets/media/blender")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    private = args.private_dir.resolve()
    if private.is_relative_to(SITE_ROOT):
        parser.error("Keep the editable Blender file outside the public directory")

    web = args.web_dir.resolve()
    (private / "scenes").mkdir(parents=True, exist_ok=True)
    web.mkdir(parents=True, exist_ok=True)
    render_samples(private, web)


if __name__ == "__main__":
    main()
