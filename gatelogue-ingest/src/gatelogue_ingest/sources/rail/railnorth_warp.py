from gatelogue_ingest.config import Config
from gatelogue_ingest.db import World
from gatelogue_ingest.source import RailSource
from gatelogue_ingest.sources.warp_api import WarpAPI


class RailNorthWarp(RailSource):
    name = "MRT Warp API (Rail, RailNorth)"

    def build(self, config: Config):
        company = self.company(name="RailNorth")

        codes = []
        for warp in WarpAPI.from_user("f65bc7cb-ce43-477c-baf7-1b4c72798bd0"):
            if not warp.name.startswith("RN"):
                continue
            code = warp.name.split("-")[1].upper()
            if code in codes:
                continue
            self.station(
                codes=[code],
                company=company,
                world=World.NEW,
                coordinates=warp.coordinates,
            )
            codes.append(code)
