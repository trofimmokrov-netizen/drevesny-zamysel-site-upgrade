"""List, check and export the Blender assets used by the website."""

import argparse
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from filecmp import cmp
from hashlib import sha256
import json
import os
from pathlib import Path
import shlex
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory, gettempdir

sys.dont_write_bytecode = True
from web_mp4 import mp4_boxes, progressive_mp4


SCRIPTS = Path(__file__).resolve().parent
SITE = SCRIPTS.parents[1]
MEDIA = Path("assets/media/blender")
WOOD = Path("assets/images/blender/wood")


@dataclass(frozen=True)
class Output:
    path: Path
    budget: int
    dimensions: tuple[int, int] | None = None


@dataclass(frozen=True)
class Asset:
    group: str
    outputs: tuple[Output, ...]
    script: str | None
    options: tuple[str, ...] = ()
    source: str | None = None
    seed: bool = False


def icon(name, script="home_button_icons.py"):
    options = ("--icon", name) if script == "home_button_icons.py" else ()
    return Asset("icons", (Output(MEDIA / f"{name}.webp", 36_000, (1664, 96)),), script, options)


def service(name):
    return Asset("services", (Output(MEDIA / f"service-{name}.webp", 35 * 1024, (288, 216)),),
                 "service_cards.py", ("--asset", name))


def film(name, script, source):
    return Asset("films", (
        Output(MEDIA / f"{name}.webp", 85_000, (864, 576)),
        Output(MEDIA / f"{name}.mp4", 500_000, (576, 384)),
    ), script, source=source)


def finish(name, script=None, seed=False):
    outputs = (
        Output(WOOD / f"{name}-base-color.webp", 60_000, (768, 768)),
        Output(WOOD / f"{name}-normal.webp", 110_000, (384, 384)),
        Output(WOOD / f"{name}-roughness.webp", 25_000, (384, 384)),
    )
    return Asset("finishes", outputs, script, seed=seed)


TREAD = Path("assets/models/stairs/stair-tread")
BASES = Path("stoly-iz-epoksidnoy-smoly/assets/models/table-bases")
ASSETS = {
    "stair-button": icon("stair-button", "stair_button.py"),
    "project-button": icon("project-button"),
    "contact-button": icon("contact-button"),
    "warranty-mark": icon("warranty-mark"),
    "service-lighting": service("lighting"),
    "service-renovation": service("renovation"),
    "studio-backdrop": Asset("backdrops", (Output(MEDIA / "studio-backdrop.webp", 22 * 1024, (640, 360)),),
                             "studio_backdrop.py"),
    "monokosour-assembly": film("monokosour-assembly", "monokosour_film.py", "monokosour.blend"),
    "cantilever-lighting": film("cantilever-lighting", "cantilever_lighting_film.py", "cantilever-preview.blend"),
    "table-workshop": film("table-workshop", "table_workshop_film.py", "river-table-preview.blend"),
    "warm-oak": finish("warm-oak", "warm_oak_finish.py", seed=True),
    "american-white-oak": finish("american-white-oak", "american_white_oak_finish.py", seed=True),
    "hard-maple": finish("hard-maple", "hard_maple_finish.py"),
    "natural-oak": finish("natural-oak"),
    "american-walnut": finish("american-walnut"),
    "smoked-oak": finish("smoked-oak"),
    "wood-comparison": Asset("samples", tuple(
        Output(MEDIA / f"wood-sample-{name}.webp", 40 * 1024, (480, 320))
        for name in ("american-white-oak", "hard-maple", "american-walnut")
    ), "wood_comparison.py"),
    "stair-tread": Asset("models", (Output(TREAD.with_suffix(".glb"), 22_000),
                                  Output(TREAD.with_suffix(".json"), 40_000)), "stair_tread.py"),
    "table-bases": Asset("models", (Output(BASES.with_suffix(".glb"), 70_000),
                                  Output(BASES.with_suffix(".json"), 130_000)), "table_bases.py"),
}


def webp_dimensions(data):
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP" or int.from_bytes(data[4:8], "little") + 8 != len(data):
        raise ValueError("invalid WebP container")
    kind, length = struct.unpack_from("<4sI", data, 12)
    if length > len(data) - 20:
        raise ValueError("truncated WebP image")
    payload = data[20:20 + length]
    if kind == b"VP8X" and len(payload) == 10:
        return tuple(1 + int.from_bytes(payload[offset:offset + 3], "little") for offset in (4, 7))
    if kind == b"VP8 " and len(payload) >= 10 and payload[3:6] == b"\x9d\x01\x2a":
        return tuple(value & 0x3FFF for value in struct.unpack_from("<HH", payload, 6))
    if kind == b"VP8L" and len(payload) >= 5 and payload[0] == 0x2F:
        bits, = struct.unpack_from("<I", payload, 1)
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    raise ValueError("invalid WebP frame header")


def mp4_dimensions(data):
    progressive_mp4(data, check_only=True)
    root = dict(mp4_boxes(memoryview(data)))
    if b"ftyp" not in root or not root.get(b"mdat"):
        raise ValueError("missing MP4 content")
    videos = []
    for kind, body in mp4_boxes(root[b"moov"]):
        if kind != b"trak":
            continue
        track = dict(mp4_boxes(body))
        media = dict(mp4_boxes(track[b"mdia"]))
        handler = bytes(media[b"hdlr"][8:12])
        if handler == b"soun":
            raise ValueError("web film must be silent")
        if handler != b"vide":
            continue
        samples = dict(mp4_boxes(dict(mp4_boxes(media[b"minf"]))[b"stbl"]))[b"stsd"]
        if not any(codec in (b"avc1", b"avc3") for codec, _ in mp4_boxes(samples[8:])):
            raise ValueError("web film must use H.264")
        width, height = struct.unpack(">II", track[b"tkhd"][-8:])
        videos.append((width / 65536, height / 65536))
    if len(videos) != 1:
        raise ValueError("expected one video track")
    return videos[0]


def check_glb(data):
    magic, version, size, chunk_size, chunk_type = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, chunk_type) != (b"glTF", 2, len(data), b"JSON") or chunk_size > len(data) - 20:
        raise ValueError("invalid GLB 2.0 container")
    model = json.loads(data[20:20 + chunk_size])
    if not isinstance(model, dict) or not model.get("meshes") or not model.get("scenes"):
        raise ValueError("GLB has no 3D geometry")
    if any("uri" in item for kind in ("buffers", "images") for item in model.get(kind, ())):
        raise ValueError("web GLB must embed all resources")


def inspect(path, output):
    size = path.stat().st_size
    if not 0 < size <= output.budget:
        raise ValueError(f"{size:,} bytes exceed the {output.budget:,}-byte limit or are empty")
    data = path.read_bytes()
    suffix = path.suffix
    dimensions = None
    if suffix == ".webp":
        dimensions = webp_dimensions(data)
    elif suffix == ".mp4":
        dimensions = mp4_dimensions(data)
    elif suffix == ".glb":
        check_glb(data)
    elif suffix == ".json":
        geometry = json.loads(data)
        if not isinstance(geometry, dict) or not geometry:
            raise ValueError("geometry JSON must be a non-empty object")
    else:
        raise ValueError(f"unsupported format {suffix}")
    if dimensions != output.dimensions:
        raise ValueError(f"expected dimensions {output.dimensions}, found {dimensions}")
    return size


def invalid_outputs(asset, path_for, verbose=False):
    errors = []
    for output in asset.outputs:
        try:
            size = inspect(path_for(output.path), output)
        except (OSError, ValueError, KeyError, TypeError, struct.error) as error:
            errors.append(f"{output.path.as_posix()}: {error}")
        else:
            if verbose:
                print(f"OK {output.path.as_posix()} ({size:,} / {output.budget:,} bytes)")
    return errors


def require_contained(path, root):
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"Output resolves outside {root}: {path}")
    return path


@contextmanager
def publication_lock(root):
    """Keep the backup and replacement of each bundle together across processes."""
    key = sha256(os.path.normcase(str(root.resolve())).encode()).hexdigest()
    path = Path(gettempdir()) / f"drevesny-blender-publish-{key}.lock"
    # Keep one shared lock file. File handles release the OS lock on process exit.
    with path.open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            yield


def publish(replacements):
    """Prepare every copy before replacing anything and roll back failed writes."""
    with ExitStack() as stack:
        staged = []
        for source, target in replacements:
            if target.is_file() and cmp(source, target, shallow=False):
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            copies = Path(stack.enter_context(TemporaryDirectory(prefix="blender-publish-", dir=target.parent)))
            pending = copies / "new"
            shutil.copyfile(source, pending)
            backup = copies / "old" if target.exists() else None
            if backup is not None:
                shutil.copyfile(target, backup)
            staged.append((pending, target, backup))
        completed = []
        try:
            for pending, target, backup in staged:
                pending.replace(target)
                completed.append((target, backup))
        except OSError:
            for target, backup in reversed(completed):
                if backup is None:
                    target.unlink(missing_ok=True)
                else:
                    backup.replace(target)
            raise


def blender_command(args, asset, build, source):
    command = [args.blender, "--background", "--disable-autoexec", "--python-exit-code", "1",
               "--python", str(SCRIPTS / asset.script), "--"]
    private = build / "private"
    web = build / "web"
    if asset.script == "stair_tread.py":
        command.extend(("--scene", str(private / "scenes/stair-tread.blend"), "--models-dir", str(web)))
    else:
        command.extend(("--private-dir", str(private)))
        if asset.script == "stair_button.py":
            command.extend(("--output", str(web / asset.outputs[0].path.name)))
        else:
            command.extend(("--web-dir", str(web)))
    if source:
        command.extend(("--source", str(source)))
    if args.seed is not None:
        command.extend(("--seed", str(args.seed)))
    if args.backdrop is not None:
        command.extend(("--backdrop", *map(str, args.backdrop)))
    return command + list(asset.options)


def render(name, asset, args):
    errors = invalid_outputs(asset, lambda path: args.output_root / path)
    if not errors and not (args.force or args.seed is not None or args.backdrop is not None):
        print(f"SKIP {name}: existing outputs pass the checks")
        return

    source = (args.private_dir / "scenes" / asset.source).resolve(strict=True) if asset.source else None
    if source and source.is_relative_to(SITE):
        raise ValueError(f"Source scene belongs outside the website: {source}")
    if args.dry_run:
        print(shlex.join(blender_command(args, asset, args.private_dir / "<temporary build>", source)))
        return

    args.private_dir.mkdir(parents=True, exist_ok=True)
    print(f"RENDER {name}", flush=True)
    with TemporaryDirectory(prefix=f"build-{name}-", dir=args.private_dir) as temporary:
        build = Path(temporary)
        subprocess.run(blender_command(args, asset, build, source), cwd=SITE, check=True)
        errors = invalid_outputs(asset, lambda path: build / "web" / path.name, verbose=True)
        if errors:
            raise ValueError("\n".join(errors))
        scenes = list((build / "private").rglob("*.blend"))
        if not scenes:
            raise ValueError("Generator did not produce an editable Blender scene")

        replacements = [(build / "web" / item.path.name, require_contained(args.output_root / item.path, args.output_root))
                        for item in asset.outputs]
        saved_scenes = []
        for scene in scenes:
            with scene.open("rb") as stream:
                revision = sha256(stream.read()).hexdigest()
            saved = require_contained(args.private_dir / "generated" / name / revision / scene.name, args.private_dir)
            replacements.append((scene, saved))
            saved_scenes.append(saved)
        with publication_lock(args.output_root):
            publish(replacements)
        for saved in saved_scenes:
            print(f"SCENE {saved}")


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("list", "check", "render"))
    parser.add_argument("assets", nargs="*", metavar="ASSET_OR_GROUP")
    parser.add_argument("--blender", default=shutil.which("blender") or "blender")
    parser.add_argument("--private-dir", type=Path, help="Private Blender scene library outside the website")
    parser.add_argument("--output-root", type=Path, default=SITE, help="Website root or a separate export preview directory")
    parser.add_argument("--force", action="store_true", help="Render again even if the existing outputs are valid")
    parser.add_argument("--dry-run", action="store_true", help="Show render commands without writing files")
    parser.add_argument("--seed", type=int, help="Change the grain seed for warm-oak or american-white-oak")
    parser.add_argument("--backdrop", type=float, nargs=3, metavar=("R", "G", "B"), help="Linear RGB for service renders")
    args = parser.parse_args()
    args.output_root = args.output_root.resolve()

    groups = {asset.group for asset in ASSETS.values()}
    missing = set(args.assets) - ASSETS.keys() - groups
    if missing:
        parser.error(f"Unknown assets or groups: {', '.join(sorted(missing))}")
    selected = {name: asset for name, asset in ASSETS.items()
                if not args.assets or name in args.assets or asset.group in args.assets}
    if args.command == "render":
        if not args.assets or args.private_dir is None:
            parser.error("render requires an asset or group and --private-dir")
        args.private_dir = args.private_dir.resolve()
        if args.private_dir.is_relative_to(SITE) or args.private_dir.is_relative_to(args.output_root):
            parser.error("Editable scenes require a private library outside the website and export root")
        archived = [name for name, asset in selected.items() if not asset.script]
        if archived:
            parser.error(f"These assets can only be checked: {', '.join(archived)}")
        if args.seed is not None and (args.seed < 0 or any(not asset.seed for asset in selected.values())):
            parser.error("--seed requires a non-negative integer and an oak generator with seed support")
        if args.backdrop is not None and (not all(0 <= channel <= 1 for channel in args.backdrop)
                                          or any(asset.group != "services" for asset in selected.values())):
            parser.error("--backdrop requires service renders and three components from 0 to 1")
    return args, selected


def main():
    args, selected = arguments()
    if args.command == "list":
        for name, asset in selected.items():
            print(f"{asset.group:9} {name:23} {asset.script or 'check only'}")
            for output in asset.outputs:
                print(f"  {output.path.as_posix()}")
    elif args.command == "check":
        errors = [error for asset in selected.values()
                  for error in invalid_outputs(asset, lambda path: args.output_root / path, verbose=True)]
        if errors:
            raise ValueError("\n".join(errors))
    else:
        for name, asset in selected.items():
            render(name, asset, args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Blender assets: {error}")
