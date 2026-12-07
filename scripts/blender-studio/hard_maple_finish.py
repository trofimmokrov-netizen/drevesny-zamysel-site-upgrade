"""Build a seamless sugar maple material and reference board in Blender."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import warm_oak_finish as studio


SLUG = "hard-maple"
TITLE = "Sugar maple | Acer saccharum"


def generate_maps(seed):
    rng = np.random.default_rng(seed)
    axis = (np.arange(studio._SIZE, dtype=np.float32) + 0.5) / studio._SIZE
    u, v = axis[None, :], axis[:, None]
    noise = studio._value_noise
    broad = noise(rng, u, v, 4, 3)
    grain_flow = 0.008 * np.sin(2 * np.pi * v) + 0.012 * broad
    fibers = noise(rng, u, v, 102, 10, grain_flow)
    streaks = noise(rng, u, v, 31, 5, grain_flow)
    small_pores = noise(rng, u, v, 199, 98, grain_flow * 0.65)
    rings = 0.5 + 0.5 * np.cos(2 * np.pi * (36 * (u + grain_flow) + streaks * 0.26))
    latewood = rings ** 6
    fine_pores = np.maximum(0, small_pores - 0.42) ** 2

    # Diffuse pores and narrow growth-ring lines keep the surface fine and even.
    light = 1.0 + 0.065 * broad + 0.045 * streaks + 0.05 * fibers - 0.079 * latewood - 0.12 * fine_pores
    cream = np.array([0.89, 0.80, 0.66], dtype=np.float32)
    color = np.clip(light[..., None] * cream, 0, 0.99)
    rough = np.clip(0.38 + 0.029 * fibers + 0.035 * fine_pores + 0.022 * latewood, 0.3, 0.49)
    relief = 0.11 * fibers - 0.22 * fine_pores - 0.085 * latewood
    return {
        "base-color": color,
        "roughness": np.repeat(rough[..., None], 3, axis=-1),
        "normal": studio._normal_map(relief),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", required=True, type=Path)
    parser.add_argument("--web-dir", type=Path, default=studio._SITE / "assets/images/blender/wood")
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    private = options.private_dir.resolve()
    if private.is_relative_to(studio._SITE):
        raise ValueError("Keep Blender source files outside the public directory")
    maps_directory = private / "renders" / "wood-finishes" / SLUG
    scenes = private / "scenes"
    web = options.web_dir.resolve()
    for directory in (maps_directory, scenes, web):
        directory.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    packed = {}
    with TemporaryDirectory(prefix=f"{SLUG}-", dir=web) as temporary:
        staging = Path(temporary)
        for kind, data in generate_maps(5127).items():
            image = studio._image(bpy, f"{TITLE} · {kind}", data, kind)
            studio._save_map(image, maps_directory / f"{SLUG}-{kind}.png", "PNG")
            image.pack()
            packed[kind] = image
            delivery = image if kind == "base-color" else studio._image(
                bpy, f"{TITLE} web · {kind}", studio._half_size(data, kind), kind
            )
            target = staging / f"{SLUG}-{kind}.webp"
            studio._save_map(delivery, target, "WEBP", 94 if kind == "normal" else 87)
            if delivery != image:
                bpy.data.images.remove(delivery)
            print(f"{kind}: {target.stat().st_size} bytes", flush=True)

        material = studio._pack_material(bpy, packed)
        material.name = TITLE
        material.diffuse_color = (0.77, 0.63, 0.45, 1)
        studio._studio_sample(bpy, material)
        for obj in bpy.context.scene.objects:
            if obj.name.startswith("Honey oak"):
                obj.name = obj.name.replace("Honey oak", "Sugar maple").replace("Flat-sawn workshop sample", "Workshop sample")
                obj.data.name = obj.name
        bpy.context.scene.world.name = "Neutral sugar maple sample environment"
        bpy.ops.wm.save_as_mainfile(filepath=str(scenes / f"{SLUG}.blend"), compress=True)
        for target in staging.iterdir():
            target.replace(web / target.name)


if __name__ == "__main__":
    main()
