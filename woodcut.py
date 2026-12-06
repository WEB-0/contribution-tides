"""Displacement fields for the Met's JP1847, in the 600 by 403 print coordinate system."""
from base64 import b64encode
from math import exp
from pathlib import Path
from random import Random
import struct
import zlib

ART = Path(__file__).resolve().parent / "art" / "JP1847.jpg"

# Each knot gives a center, two influence radii and an inverse sampling vector.
# The two fields trace a loop: first the swell advances, then its lip curls down.
SWELL = [
    (202, 93, 87, 63, -18, 12), (320, 120, 64, 56, -40, -8),
    (150, 215, 95, 48, -12, 11), (157, 326, 91, 51, 15, -12),
    (397, 356, 121, 32, 15, -4), (543, 257, 55, 70, 9, 10),
]
CURL = [
    (183, 95, 78, 53, 1, 20), (305, 128, 73, 59, 10, -22),
    (121, 209, 98, 41, 9, -8), (169, 323, 86, 57, -6, -15),
    (389, 355, 111, 30, -2, 7), (534, 253, 69, 64, 8, -6),
]


def data_uri(mime, data):
    return f"data:{mime};base64," + b64encode(data).decode("ascii")


def displacement(knots):
    """Encode a small, smoothly interpolated RG direction field as a PNG."""
    width, height = 151, 102
    rows = bytearray()
    for row in range(height):
        rows.append(0)  # PNG scanline with no predictor.
        y = 403 * row / (height - 1)
        for column in range(width):
            x = 600 * column / (width - 1)
            dx = dy = 0
            for cx, cy, rx, ry, vx, vy in knots:
                weight = exp(-((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2)
                dx += weight * vx
                dy += weight * vy
            # Keep the print edges, signature and distant Mount Fuji anchored.
            edge = max(0, min(1, x / 28, (600 - x) / 28, y / 21, (403 - y) / 19))
            fuji = 1 - exp(-((x - 380) / 51) ** 4 - ((y - 276) / 30) ** 4)
            def channel(component):
                return max(0, min(255, round(128 + 2.55 * component * edge * fuji)))
            rows.extend((channel(dx), channel(dy), 128))

    def chunk(tag, contents):
        return (struct.pack(">I", len(contents)) + tag + contents
                + struct.pack(">I", zlib.crc32(tag + contents)))

    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
    return data_uri("image/png", png)


def spray():
    rng = Random(1847)
    tips = [(249, 62), (281, 82), (300, 92), (332, 114), (349, 133), (333, 153), (317, 166)]
    drops = []
    for i in range(28):
        x, y = tips[i % len(tips)]
        x += rng.uniform(-3, 3)
        y += rng.uniform(-3, 3)
        reach = rng.uniform(13, 41)
        lift = rng.uniform(5, 22)
        fall = rng.uniform(7, 31)
        duration = rng.choice([2.4, 3.2])  # Both divide the full 9.6 s loop.
        delay = rng.uniform(-duration, 0)
        drops.append(f'<g transform="translate({x:.1f} {y:.1f})">'
                     f'<circle r="{rng.uniform(.45,1.15):.2f}" fill="#fff7df" stroke="#797b71" stroke-width=".27">'
                     f'<animateMotion dur="{duration}s" begin="{delay:.2f}s" repeatCount="indefinite" '
                     f'path="M0 0 Q{reach*.52:.1f} {-lift:.1f} {reach:.1f} {fall:.1f}"/>'
                     f'<animate attributeName="opacity" dur="{duration}s" begin="{delay:.2f}s" '
                     f'values="0;.94;.85;0" keyTimes="0;.15;.7;1" repeatCount="indefinite"/>'
                     f'</circle></g>')
    return "\n".join(drops)


def motion_fields(recent):
    strength = .61 + .39 * (1 - exp(-recent / 14))
    return dict(print_image=data_uri("image/jpeg", ART.read_bytes()),
                swell_map=displacement(SWELL), curl_map=displacement(CURL),
                swell_peak=f"{80 * strength:.2f}", swell_low=f"{-49 * strength:.2f}",
                curl_peak=f"{72 * strength:.2f}", curl_low=f"{-63 * strength:.2f}",
                spray=spray())
