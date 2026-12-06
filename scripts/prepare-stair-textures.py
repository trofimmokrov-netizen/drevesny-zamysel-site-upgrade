"""Prepare web copies of a seamless Blender wood finish."""

import argparse
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

from PIL import Image


SITE_TEXTURES = Path(__file__).resolve().parents[1] / "assets/images/blender/wood"
MAPS = {
    "base-color": (768, 82),
    "normal": (384, 83),
    "roughness": (384, 80),
}


def source_file(folder, stem, required):
    for extension in (".webp", ".png"):
        candidate = folder / (stem + extension)
        if candidate.is_file():
            return candidate
    if required:
        raise FileNotFoundError(f"Missing {stem}.webp or {stem}.png in {folder}")
    return None


def prepare(folder, output, finish):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", finish):
        raise ValueError(f"Invalid finish name: {finish}")
    folder = folder.resolve(strict=True)
    if folder == output.resolve():
        raise ValueError("Choose a source directory outside the web textures directory.")
    sources = {kind: source_file(folder, f"{finish}-{kind}", required=kind == "base-color") for kind in MAPS}
    output.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix=".stair-textures-", dir=output) as temp:
        staged = []
        for kind, (limit, quality) in MAPS.items():
            source = sources[kind]
            if source is None:
                continue
            name = f"{finish}-{kind}.webp"
            destination = Path(temp) / name
            with Image.open(source) as image:
                image.load()
                if image.width != image.height or image.width < 128:
                    raise ValueError(f"Expected a square tile of at least 128 px: {source}")
                if kind == "base-color" and image.format == "WEBP" and image.width <= limit:
                    shutil.copyfile(source, destination)
                else:
                    tile = image.convert("RGB")
                    tile.thumbnail((limit, limit), Image.Resampling.LANCZOS)
                    if kind == "normal":
                        tile.save(destination, format="WEBP", lossless=True, method=5)
                    else:
                        tile.save(destination, format="WEBP", quality=quality, method=5)
            staged.append(destination)
        for texture in staged:
            target = output / texture.name
            if target.is_file() and target.read_bytes() == texture.read_bytes():
                continue
            result = texture.replace(target)
            print(f"{result.name} {result.stat().st_size} B")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", default=SITE_TEXTURES, type=Path)
    parser.add_argument("--finish", required=True, nargs="+")
    args = parser.parse_args()
    for finish in args.finish:
        prepare(args.source, args.output, finish)


if __name__ == "__main__":
    main()
