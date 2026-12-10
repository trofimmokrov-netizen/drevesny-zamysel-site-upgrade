"""Prepare Blender's small, non-fragmented MP4 films for progressive playback."""

import argparse
from dataclasses import dataclass
from pathlib import Path
import struct
from tempfile import TemporaryDirectory


@dataclass(frozen=True)
class Box:
    kind: bytes
    start: int
    payload: int
    end: int


def boxes(data, start=0, end=None):
    end = len(data) if end is None else end
    while start < end:
        if end - start < 8:
            raise ValueError("truncated MP4 header")
        size, kind = struct.unpack_from(">I4s", data, start)
        header_size = 8
        if size == 1:
            header_size = 16
            if end - start < header_size:
                raise ValueError("truncated extended MP4 header")
            size, = struct.unpack_from(">Q", data, start + 8)
        if size == 0:
            size = end - start
        if not header_size <= size <= end - start:
            raise ValueError("invalid MP4 box length")
        yield Box(kind, start, start + header_size, start + size)
        start += size


def mp4_boxes(data):
    for box in boxes(data):
        yield box.kind, data[box.payload:box.end]


def index_and_media(data):
    root = tuple(boxes(data))
    indexes = [box for box in root if box.kind == b"moov"]
    media = [box for box in root if box.kind == b"mdat"]
    if not root or root[0].kind != b"ftyp" or len(indexes) != 1 or len(media) != 1:
        raise ValueError("expected one MP4 index and one media box")
    if any(box.kind in (b"moof", b"sidx", b"mfra") for box in root):
        raise ValueError("fragmented MP4 cannot be moved by this exporter")
    if media[0].payload == media[0].end:
        raise ValueError("empty MP4 media box")
    return indexes[0], media[0]


def chunk_entries(data, parent):
    """Yield the position and width of each absolute sample chunk offset."""
    for box in boxes(data, parent.payload, parent.end):
        if box.kind in (b"trak", b"mdia", b"minf", b"stbl"):
            yield from chunk_entries(data, box)
        elif box.kind in (b"stco", b"co64"):
            size = 4 if box.kind == b"stco" else 8
            if box.end - box.payload < 8:
                raise ValueError("truncated MP4 chunk offset table")
            count, = struct.unpack_from(">I", data, box.payload + 4)
            first = box.payload + 8
            if box.end - first != count * size:
                raise ValueError("invalid MP4 chunk offset count")
            for position in range(first, box.end, size):
                yield position, size


def progressive_mp4(data, *, check_only=False):
    index, media = index_and_media(data)
    shift = index.end - index.start if index.start > media.start else 0
    if shift and (check_only or data[index.start:index.start + 4] == b"\x00\x00\x00\x00"):
        raise ValueError("MP4 index must be before media data")

    metadata = bytearray(data[index.start:index.end]) if shift else None
    found = False
    for position, size in chunk_entries(data, index):
        found = True
        offset = int.from_bytes(data[position:position + size], "big")
        if not media.payload <= offset < media.end:
            raise ValueError("MP4 chunk offset is outside media data")
        if metadata is not None:
            relative = position - index.start
            metadata[relative:relative + size] = (offset + shift).to_bytes(size, "big")
    if not found:
        raise ValueError("missing MP4 chunk offsets")
    if metadata is None:
        return data
    return data[:media.start] + metadata + data[media.start:index.start] + data[index.end:]


def optimize_file(path):
    original = path.read_bytes()
    prepared = progressive_mp4(original)
    if prepared is original:
        return False
    progressive_mp4(prepared, check_only=True)
    with TemporaryDirectory(prefix="mp4-", dir=path.parent) as temp:
        staged = Path(temp) / path.name
        staged.write_bytes(prepared)
        staged.replace(path)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("films", nargs="+", type=Path)
    args = parser.parse_args()
    for path in args.films:
        try:
            changed = optimize_file(path)
        except (OSError, ValueError, OverflowError) as error:
            parser.exit(1, f"{path}: {error}\n")
        print(f"{'FASTSTART' if changed else 'OK'} {path}")


if __name__ == "__main__":
    main()
