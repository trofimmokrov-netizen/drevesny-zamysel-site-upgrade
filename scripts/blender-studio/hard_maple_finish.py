"""Build a seamless sugar maple material and reference board in Blender."""

import argparse
from pathlib import Path
import sys

import numpy as np

sys.dont_write_bytecode = True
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
    studio.bake_finish(
        slug=SLUG, title=TITLE, maps=generate_maps(5127),
        private_dir=options.private_dir, web_dir=options.web_dir,
        diffuse_color=(0.77, 0.63, 0.45),
    )


if __name__ == "__main__":
    main()
