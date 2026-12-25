from gatelogue_ingest.config import Config
from gatelogue_ingest.db import World
from gatelogue_ingest.source import RailSource
from gatelogue_ingest.sources.warp_api import WarpAPI


class NFLRWarp(RailSource):
    name = "MRT Warp API (Rail, nFLR)"

    def build(self, config: Config):
        company = self.company(name="nFLR")

        codes = []
        for warp in WarpAPI.from_user("7e96f1a3-d9be-4ca8-a2ac-a67f49c6095e"):
            if not warp.name.startswith("FLR"):
                continue
            if len(warp.name.split("-")) < 3:
                continue
            if not (
                (warp.name.split("-")[2][0].lower() in ("r", "w", "m", "n"))
                or (len(warp.name.split("-")[1]) == 4 and warp.name.split("-")[1][0].lower() == "n")
            ):
                continue
            code = warp.name.split("-")[1].lower()
            if code in ("nsg", "rvb", "ply"):
                continue
            if code == "dne" and warp.name.split("-")[2].lower() == "r5a":
                code = "dnw"
            code = {
                "n104": ["n104", "n203", "n300"],
                "n203": ["n104", "n203", "n300"],
                "n300": ["n104", "n203", "n300"],
                "hzc": ["hzc", "n213"],
                "n213": ["hzc", "n213"],
                "frg": ["frg", "n214"],
                "n214": ["frg", "n214"],
            }.get(code, [code])
            if code in codes:
                continue
            self.station(
                codes=code,
                company=company,
                world=World.NEW,
                coordinates=warp.coordinates,
                name=None
                if warp.welcome_message.startswith("Welcome")
                else warp.welcome_message.split("|")[0].split("]")[1].strip(),
            )
            codes.append(code)
