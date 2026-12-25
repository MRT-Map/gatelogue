from __future__ import annotations

from typing import TYPE_CHECKING

from gatelogue_ingest.db import World
from gatelogue_ingest.source import AirSource
from gatelogue_ingest.sources.dynmap_markers import DynmapMarkers

if TYPE_CHECKING:
    from gatelogue_ingest.config import Config


class DynmapAirports(AirSource):
    name = "MRT Dynmap (Air)"

    def build(self, config: Config):
        for json, world in ((DynmapMarkers.new, World.NEW), (DynmapMarkers.old, World.OLD)):
            json = json["airports"]["markers"]  # noqa: PLW2901
            for k, v in json.items():
                name = v["label"].split("(")[0]
                self.airport(
                    code=next(reversed(k.split("-"))),
                    world=world,
                    coordinates=(v["x"], v["z"]),
                    names=[name],
                )
