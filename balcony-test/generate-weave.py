"""Generate original seamless woven-fiber PBR maps; no external assets."""
import math
import random
import struct
import zlib
from pathlib import Path

size = 512
rng = random.Random(19)
height = []
for y in range(size):
    row = []
    for x in range(size):
        warp = math.sin(2 * math.pi * x / 16)
        weft = math.sin(2 * math.pi * y / 16)
        over = ((x // 16 + y // 16) % 2) * 2 - 1
        row.append(.5 + .16 * (warp if over > 0 else weft) + .05 * (warp + weft) + rng.uniform(-.045, .045))
    height.append(row)

def png(path, pixels, channels):
    def chunk(kind, data):
        return struct.pack('!I', len(data)) + kind + data + struct.pack('!I', zlib.crc32(kind + data))
    raw = b''.join(b'\0' + bytes(row) for row in pixels)
    header = struct.pack('!2I5B', size, size, 8, 2 if channels == 3 else 0, 0, 0, 0)
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))

maps = {name: [] for name in ['color', 'normal', 'roughness', 'ao']}
for y in range(size):
    rows = {name: [] for name in maps}
    for x in range(size):
        h = height[y][x]
        rows['color'].extend(int(v * (.78 + h * .3)) for v in (187, 161, 125))
        dx = (height[y][(x+1)%size] - height[y][(x-1)%size]) * 1.8
        dy = (height[(y+1)%size][x] - height[(y-1)%size][x]) * 1.8
        length = math.sqrt(dx*dx + dy*dy + 1)
        rows['normal'].extend(round((v / length * .5 + .5) * 255) for v in (-dx, dy, 1))
        rows['roughness'].append(int(220 + h * 28))
        rows['ao'].append(int(190 + h * 65))
    for name in maps:
        maps[name].append(rows[name])
out = Path(__file__).parent / 'weave'
out.mkdir(exist_ok=True)
for name, pixels in maps.items():
    png(out / (name + '.png'), pixels, 3 if name in ('color', 'normal') else 1)
