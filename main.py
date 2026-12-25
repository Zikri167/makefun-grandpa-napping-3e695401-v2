#!/usr/bin/env python3
"""Entry program for the grandpa birthday-surprise illustration.

The artwork ships next to this script as ``artwork.png``. Running the
script copies those exact bytes to ``/output/entry.png`` so the judging
harness can pick the picture up from its standard location. Only the
Python standard library is used, and the image is never re-encoded:
what was reviewed is byte-for-byte what gets delivered.
"""

from pathlib import Path
import os
import shutil
import struct
import sys

# The eight magic bytes every PNG file starts with.
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

# Where the harness expects the finished entry image.
OUTPUT_PATH = Path("/output/entry.png")


def artwork_path() -> Path:
    """Return the path of the artwork sitting beside this script."""
    return Path(__file__).resolve().parent / "artwork.png"


# The competition wants one square picture at exactly this size.
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024


def check_png(path: Path) -> int:
    """Check the PNG signature and IHDR dimensions; return the byte size.

    The first chunk of a PNG is always IHDR: after the 8-byte signature
    come a 4-byte length, the letters ``IHDR``, then width and height as
    big-endian 32-bit integers. Reading them directly keeps this script
    dependency-free while still catching a wrong-sized export.
    """
    if not path.is_file():
        raise FileNotFoundError(f"artwork not found: {path}")
    with path.open("rb") as handle:
        header = handle.read(24)
    if header[: len(PNG_SIGNATURE)] != PNG_SIGNATURE:
        raise ValueError(f"{path} does not start with a PNG signature")
    if header[12:16] != b"IHDR":
        raise ValueError(f"{path} is missing its IHDR chunk")
    width, height = struct.unpack(">II", header[16:24])
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"{path} is {width}x{height}, "
            f"expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    size = path.stat().st_size
    if size == 0:
        raise ValueError(f"{path} is empty")
    return size


def deliver(source: Path, destination: Path) -> int:
    """Copy ``source`` to ``destination``, creating folders as needed.

    The copy lands in a temporary sibling file first and is then moved
    over the destination in one rename, so a reader can never observe a
    half-written entry image.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = destination.with_name(destination.name + ".tmp")
    shutil.copyfile(source, staging)
    os.replace(staging, destination)
    return destination.stat().st_size


def main() -> int:
    source = artwork_path()
    try:
        expected = check_png(source)
        written = deliver(source, OUTPUT_PATH)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if written != expected:
        print(
            f"error: wrote {written} bytes, expected {expected}",
            file=sys.stderr,
        )
        return 1
    print(f"wrote {OUTPUT_PATH} ({written} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
