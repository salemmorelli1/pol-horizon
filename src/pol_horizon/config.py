"""The positions describe a fictional map in drawing units, independent of real traffic."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Domain = Literal["maritime", "aviation"]
DOMAINS: tuple[Domain, ...] = ("maritime", "aviation")
WEEK = 168
HOURS = 72
START = datetime(2026, 8, 3, tzinfo=UTC)


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, allow_inf_nan=False)
    seed: int = Field(default=2026, ge=0, le=2**32 - 1)
    weeks: int = Field(default=20, ge=6, le=52)
    strength: float = Field(default=3.0, gt=0, le=100)


@dataclass(frozen=True)
class Sector:
    code: str
    name: str
    x: int
    y: int
    capacity: int
    base: float
    peak: int


SECTORS: dict[Domain, tuple[Sector, ...]] = {
    "maritime": (
        Sector("M01", "Port Meridian", 466, 331, 42, 28, 9),
        Sector("M02", "North Sound", 510, 140, 30, 18, 8),
        Sector("M03", "West Quay", 260, 244, 34, 22, 16),
        Sector("M04", "Breakwater", 705, 216, 23, 13, 12),
        Sector("M05", "South Inlet", 376, 491, 26, 16, 7),
        Sector("M06", "Outer Roads", 816, 395, 18, 10, 3),
        Sector("M07", "Beacon Shoal", 615, 499, 19, 12, 18),
    ),
    "aviation": (
        Sector("A01", "Meridian Field", 255, 314, 56, 37, 8),
        Sector("A02", "North Ridge", 382, 136, 29, 17, 10),
        Sector("A03", "West Valley", 111, 170, 20, 11, 12),
        Sector("A04", "Bay Crossing", 558, 271, 40, 24, 17),
        Sector("A05", "South Reach", 219, 492, 26, 16, 19),
        Sector("A06", "East Approach", 797, 355, 32, 20, 8),
        Sector("A07", "Channel Gate", 484, 472, 34, 23, 14),
    ),
}
