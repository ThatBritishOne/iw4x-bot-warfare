"""Convert local IW4 radar IWI textures to PNG (requires Pillow)."""
import argparse
import io
import struct
from pathlib import Path
from zipfile import ZipFile

from PIL import Image


def convert(data):
    if len(data) < 32 or data[:3] != b'IWi' or data[3] not in (8, 9):
        raise ValueError('Unsupported IWI header')
    fmt = {12: b'DXT3', 13: b'DXT5'}.get(data[8])
    if fmt is None:
        raise ValueError(f'Unsupported texture format {data[8]:#x}')
    width, height, depth = struct.unpack_from('<HHH', data, 10)
    if not (0 < width <= 8192 and 0 < height <= 8192 and depth == 1):
        raise ValueError('Unsupported texture dimensions')
    end = struct.unpack_from('<I', data, 16)[0]
    size = ((width + 3) // 4) * ((height + 3) // 4) * 16
    if end != len(data) or end - size < 32:
        raise ValueError('Unexpected IWI payload length')
    # IW4 stores the largest mip last; DDS expects it first.
    header = struct.pack('<7I11I', 124, 0x81007, height, width, size, 0, 1, *([0] * 11))
    header += struct.pack('<II4s5I', 32, 4, fmt, 0, 0, 0, 0, 0)
    header += struct.pack('<5I', 0x1000, 0, 0, 0, 0)
    with Image.open(io.BytesIO(b'DDS ' + header + data[end-size:end])) as image:
        return image.convert('RGBA')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--raw', type=Path)
    source.add_argument('--game-dir', type=Path)
    parser.add_argument('--output', type=Path, default=Path('minimaps'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    seen = set()
    failures = 0

    def save(name, data):
        nonlocal failures
        name = name.replace('\\', '/').rsplit('/', 1)[-1].lower()
        if not name.startswith('compass_map_mp_') or not name.endswith('.iwi') or name in seen:
            return
        try:
            image = convert(data)
            target = args.output / (name[len('compass_map_'):-4] + '.png')
            image.save(target)
            seen.add(name)
            print(f'{target}: {image.width}x{image.height}')
        except (ValueError, OSError) as exc:
            failures += 1
            print(f'{name}: {exc}')

    if args.raw:
        for path in sorted(args.raw.glob('*.iwi')):
            save(path.name, path.read_bytes())
    else:
        for path in sorted(args.game_dir.rglob('*.iwd')):
            with ZipFile(path) as archive:
                for entry in archive.infolist():
                    name = entry.filename.replace('\\', '/').rsplit('/', 1)[-1].lower()
                    if name.startswith('compass_map_mp_') and name.endswith('.iwi') and name not in seen:
                        save(name, archive.read(entry))
    print(f'Converted {len(seen)} textures; {failures} failures')
    return int(bool(failures) or not seen)


if __name__ == '__main__':
    raise SystemExit(main())
