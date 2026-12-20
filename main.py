#!/usr/bin/env python3
"""Santa's Reindeer Caught Napping on the Job (make.fun entry).

Writes one wordless funny image to /output/entry.png: on Christmas Eve a
chubby reindeer lies fast asleep on its side in the snow beside the waiting
sleigh, harness half on with loose straps trailing, cookie crumbs all over
its muzzle and a milk moustache, an empty cookie plate and tipped milk
glass by its head. Santa stands over it holding the empty plate up like
evidence, pointing at the sleigh piled with undelivered gifts. It ate
Santa's cookies and crashed before takeoff. No text, letters, numbers or
labels anywhere in the picture. The image asset (entry.png, 1024x1024 PNG)
ships in this repo and is copied byte-for-byte after gate checks.
Self-contained: standard library only, no network, no secrets.

Why ship the picture as an asset instead of drawing it with code? The gag
depends on a readable scene -- Santa holding the empty plate like evidence,
the reindeer sprawled beside the waiting sleigh -- and a hand-tuned raster
keeps every silhouette legible at thumbnail size, where procedural shapes
would blur the joke. The program's job is therefore verification, not
rendering: it proves the shipped bytes are one whole PNG at exactly the
gate size before copying them out unchanged, so what the judge sees is
byte-identical to the picture that passed the local thumbnail check.
"""

import hashlib
import os
import struct
import zlib
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"  # first eight bytes of every PNG file

HERE = Path(__file__).resolve().parent
ASSET = HERE / "entry.png"
OUTPUT_PATH = Path(os.environ.get("ENTRY_OUT", "/output/entry.png"))
MAX_BYTES = 1024 * 1024  # bounty gate: at most 1 MiB
EXPECTED_SIZE = (1024, 1024)  # bounty gate: exactly 1024x1024


def check_asset(path: Path) -> bytes:
    """Verify the shipped asset passes the bounty image gate.

    The gate asks for one whole PNG or JPEG, at most 1 MiB, 1024x1024.
    This checks the PNG signature, walks every chunk verifying its CRC,
    requires IHDR first with the expected dimensions and IEND last, and
    enforces the size cap. Returns the verified bytes.
    """
    data = path.read_bytes()
    if len(data) > MAX_BYTES:
        raise SystemExit(f"entry.png is {len(data)} bytes, over the 1 MiB gate")
    if not data.startswith(PNG_SIGNATURE):
        raise SystemExit("entry.png does not start with the PNG signature")
    offset = len(PNG_SIGNATURE)
    seen_ihdr = False
    seen_iend = False
    while offset < len(data):
        if offset + 8 > len(data):
            raise SystemExit("truncated PNG chunk header")
        (length,) = struct.unpack(">I", data[offset:offset + 4])
        chunk_type = data[offset + 4:offset + 8]
        chunk_data = data[offset + 8:offset + 8 + length]
        if len(chunk_data) != length or offset + 12 + length > len(data):
            raise SystemExit(f"truncated PNG chunk {chunk_type!r}")
        (stored_crc,) = struct.unpack(
            ">I", data[offset + 8 + length:offset + 12 + length])
        actual_crc = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            raise SystemExit(f"CRC mismatch in PNG chunk {chunk_type!r}")
        if not seen_ihdr:
            if chunk_type != b"IHDR":
                raise SystemExit("first PNG chunk is not IHDR")
            width, height = struct.unpack(">II", chunk_data[:8])
            if (width, height) != EXPECTED_SIZE:
                raise SystemExit(
                    f"entry.png is {width}x{height}, gate wants 1024x1024")
            seen_ihdr = True
        if chunk_type == b"IEND":
            seen_iend = True
            offset += 12 + length
            break
        offset += 12 + length
    if not seen_iend:
        raise SystemExit("entry.png has no IEND chunk; not a whole PNG")
    if offset != len(data):
        raise SystemExit("trailing bytes after IEND; not a whole PNG")
    return data


def main() -> None:
    data = check_asset(ASSET)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    print(f"wrote {OUTPUT_PATH}: {len(data)} bytes, 1024x1024 PNG, "
          f"sha256 {digest}")


if __name__ == "__main__":
    main()
