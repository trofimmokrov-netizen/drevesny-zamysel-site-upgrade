"""Bake a procedural quartersawn American white oak (Quercus alba) visualization."""

import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import warm_oak_finish as studio


_SLUG = "american-white-oak"


def _medullary_rays(rng, size):
    """Draw periodic transverse ray flecks with varied lengths and apertures."""
    rays = np.zeros((size, size), dtype=np.float32)
    for _ in range(330):
        x_center, y_center = rng.random(2)
        length = rng.uniform(0.0045, 0.046) ** 1.17 * 1.58
        height = rng.uniform(0.0015, 0.0042)
        slope = rng.uniform(-0.15, 0.15)
        x_pad = int(np.ceil(length * size)) + 1
        y_pad = int(np.ceil((height + abs(slope) * length) * size)) + 1
        x_index = np.arange(int(x_center * size) - x_pad, int(x_center * size) + x_pad + 1)
        y_index = np.arange(int(y_center * size) - y_pad, int(y_center * size) + y_pad + 1)
        x = (x_index[None, :] + 0.5) / size - x_center
        y = (y_index[:, None] + 0.5) / size - y_center
        axial = x / length
        cross = (y - slope * x - rng.uniform(-0.22, 0.22) * height * axial ** 2) / height
        ellipse = np.clip(1 - axial ** 2 - cross ** 2, 0, 1)
        fill = ellipse ** 0.72 * rng.uniform(0.33, 1.0)
        indices = np.ix_(y_index % size, x_index % size)
        rays[indices] = np.maximum(rays[indices], fill)
    return rays


def generate_maps(seed):
    """Return visual albedo, roughness and normal maps for a repeating wood tile."""
    size = studio._SIZE
    rng = np.random.default_rng(seed)
    axis = (np.arange(size, dtype=np.float32) + 0.5) / size
    u, v = axis[None, :], axis[:, None]
    grain_field = studio._value_noise
    wide_tone = grain_field(rng, u, v, 4, 3)
    grain_motion = grain_field(rng, u, v, 6, 8)
    shift = 0.007 * np.sin(2 * np.pi * v + rng.uniform(-np.pi, np.pi)) + 0.014 * wide_tone + 0.004 * grain_motion
    annual_variation = grain_field(rng, u, v, 12, 4, shift)
    longitudinal = grain_field(rng, u, v, 61, 13, shift)
    growth = 37 * (u + shift) + 0.26 * annual_variation
    boundary = 0.5 + 0.5 * np.cos(2 * np.pi * growth)
    earlywood = boundary ** 6
    fine = grain_field(rng, u, v, 286, 97, shift)
    early_pores = np.clip((fine - 0.13) / 0.87, 0, 1) ** 2 * earlywood
    late_pores = np.clip((fine - 0.53) / 0.47, 0, 1) ** 2 * (1 - earlywood)
    rays = _medullary_rays(rng, size)
    ray_tone = rays * (0.12 + 0.21 * annual_variation)

    shade = 0.97 + 0.11 * wide_tone + 0.10 * longitudinal - 0.11 * earlywood - 0.24 * early_pores - 0.06 * late_pores
    base = shade[..., None] * np.array([0.79, 0.72, 0.56], dtype=np.float32)
    base += ray_tone[..., None] * np.array([1.0, 0.93, 0.75], dtype=np.float32)
    base = np.clip(base, 0.055, 0.96)
    rough = np.clip(0.40 + 0.07 * early_pores + 0.046 * earlywood + 0.035 * longitudinal - 0.07 * rays, 0.24, 0.58)
    relief = 0.11 * longitudinal - 0.25 * early_pores - 0.074 * earlywood - 0.044 * late_pores + 0.08 * rays
    return {
        "base-color": base,
        "roughness": np.repeat(rough[..., None], 3, axis=-1),
        "normal": studio._normal_map(relief),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", type=Path, required=True, help="Local library outside the website")
    parser.add_argument("--web-dir", type=Path, default=studio._SITE / "assets/images/blender/wood")
    parser.add_argument("--seed", type=int, default=98174)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    studio.bake_finish(
        slug=_SLUG, title="American white oak", maps=generate_maps(args.seed),
        private_dir=args.private_dir, web_dir=args.web_dir, cut="Quartersawn",
        material_name="White oak | Quercus alba visualization", diffuse_color=(0.55, 0.44, 0.26),
    )


if __name__ == "__main__":
    main()
