"""Use H3 as a hexagon tessellation for a fictional, local drawing plane."""

import h3

from .config import Sector

SCALE = 1110.0
RESOLUTION = 6


def polygon(sector: Sector) -> dict[str, object]:
    # Arbitrary ocean origin. These cells are never joined to real geography.
    cell = h3.latlng_to_cell((325 - sector.y) / SCALE, -150 + (sector.x - 500) / SCALE, RESOLUTION)

    def project(lat: float, lon: float) -> list[float]:
        return [round(500 + (lon + 150) * SCALE, 2), round(325 - lat * SCALE, 2)]

    return {
        "center": project(*h3.cell_to_latlng(cell)),
        "ring": [project(lat, lon) for lat, lon in h3.cell_to_boundary(cell)],
    }
