"""Hospital access-control zones, independent of ROS.

Coordinates are in the SLAM ``map`` frame.  BEMO starts at Gazebo world
(1.5, 7.0), so these rectangles are the room floor bounds from the hospital world
translated by (-1.5, -7.0).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .grid_tools import GridInfo


@dataclass(frozen=True)
class RestrictedZone:
    name: str
    required_authorization: int
    min_x: float
    min_y: float
    max_x: float
    max_y: float

    def contains(self, x: float, y: float) -> bool:
        return self.min_x <= x <= self.max_x and self.min_y <= y <= self.max_y


# Level 1 is ordinary hospital access.  Level 2 adds ICU access and level 3
# adds Operating Theatre access.  Authorization 0 is the explicit unrestricted
# override requested by the project specification.
RESTRICTED_ZONES = (
    RestrictedZone("ICU", 2, 16.60, -6.90, 22.40, -1.60),
    RestrictedZone("Operating_Theatre", 3, 12.60, 1.60, 22.40, 6.90),
)


def has_access(authorization: int, required: int) -> bool:
    """Return whether a numeric authorization grants the required clearance."""
    authorization = int(authorization)
    required = int(required)
    return authorization == 0 or authorization >= required


def _clean_zone_name(name: object) -> str:
    return str(name).strip().lower().replace(" ", "_").replace("-", "_")


def zones_containing(x: float, y: float, margin: float = 0.0) -> frozenset[str]:
    """Return names of restricted zones containing (x, y) within ``margin`` metres."""
    return frozenset(
        z.name for z in RESTRICTED_ZONES
        if (z.min_x - margin <= x <= z.max_x + margin
            and z.min_y - margin <= y <= z.max_y + margin)
    )


def zone_for_place(place: str | None) -> RestrictedZone | None:
    if not place:
        return None
    cleaned = _clean_zone_name(place)
    for zone in RESTRICTED_ZONES:
        if cleaned == zone.name.lower():
            return zone
    return None


def access_denial(place: str | None, authorization: int) -> str | None:
    """Explain why ``place`` is forbidden, or return None when access is valid."""
    zone = zone_for_place(place)
    if zone is None or has_access(authorization, zone.required_authorization):
        return None
    return ("%s requires authorization %d; task has authorization %d"
            % (zone.name, zone.required_authorization, authorization))


def apply_restricted_zones(blocked: np.ndarray, info: GridInfo,
                           authorization: int,
                           exempt_zones=()) -> np.ndarray:
    """Overlay every unauthorized zone on a copy of an obstacle grid.

    Cell centres are tested against each rectangle.  The original SLAM-derived
    grid is never changed, which keeps mapping independent from access policy.
    """
    result = blocked.copy()
    exempt = {
        _clean_zone_name(z)
        for z in (() if exempt_zones is None else exempt_zones)
    }
    x_centres = info.origin_x + (np.arange(info.width) + 0.5) * info.resolution
    y_centres = info.origin_y + (np.arange(info.height) + 0.5) * info.resolution
    for zone in RESTRICTED_ZONES:
        if (has_access(authorization, zone.required_authorization)
                or zone.name.lower() in exempt):
            continue
        cols = (x_centres >= zone.min_x) & (x_centres <= zone.max_x)
        rows = (y_centres >= zone.min_y) & (y_centres <= zone.max_y)
        result[np.ix_(rows, cols)] = True
    return result
