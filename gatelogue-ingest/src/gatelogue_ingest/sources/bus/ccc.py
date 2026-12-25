import difflib
import re

from gatelogue_ingest.config import Config
from gatelogue_ingest.db import World
from gatelogue_ingest.downloader import get_wiki_link, get_wiki_text
from gatelogue_ingest.source import BusSource
from gatelogue_ingest.sources.warp_api import WarpAPI


class CCC(BusSource):
    name = "MRT Wiki (Bus, Caravacan Caravan Company)"
    text: str

    def prepare(self, config: Config):
        self.text = get_wiki_text("Caravacan Caravan Company", config)

    def build(self, config: Config):
        company = self.company(name="Caravacan Caravan Company", link=get_wiki_link("Caravacan Caravan Company"))
        stop_names = []

        line = None
        stops = []

        for ln in self.text.split("\n"):
            if (match := re.search(r"'''Line (.*?)'''", ln)) is not None:
                line_code = match.group(1)
                line = self.line(code=line_code, company=company, name=line_code, colour="#800")
                continue
            if ln.strip() == "" and line is not None:
                if len(stops) != 0:
                    builder = self.builder(line)
                    builder.add(*stops)
                    builder.connect()
                line = None
                stops.clear()
                continue
            if line is None:
                continue

            name = ln.removeprefix("* ")
            stop = self.stop(codes=[name], name=name, company=company)
            stops.append(stop)
            stop_names.append(name)

        ###

        names = []
        for warp in WarpAPI.from_user("7adc9642-5f67-4264-88e3-3c8bd93261c0"):
            if not warp.name.startswith("CCC"):
                continue

            warp_name = warp.name.split("_")[1]
            name = {
                "JuanCarlosI": "Caravaca - Juan Carlos I",
                "MWAirport": "Miu Wan TTL T1",
                "MWAirport2": "Miu Wan TTL T2",
                "EFAirfield": "Ellerton Fosby Airport",
                "ottia": "Ottia Islands",
            }.get(warp_name, difflib.get_close_matches(warp_name, stop_names, 1, 0.0)[0])
            if name in names:
                continue

            self.stop(codes=[name], company=company, world=World.NEW, coordinates=warp.coordinates)
            names.append(name)
