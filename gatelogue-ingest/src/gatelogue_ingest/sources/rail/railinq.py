import bs4

from gatelogue_ingest.config import Config
from gatelogue_ingest.db import RailMode, RailTechMode, Technology
from gatelogue_ingest.downloader import get_wiki_html, get_wiki_link
from gatelogue_ingest.source import RailSource


class RaiLinQ(RailSource):
    name = "MRT Wiki (Rail, RaiLinQ)"
    html: bs4.BeautifulSoup

    def prepare(self, config: Config):
        self.html = get_wiki_html("List of RaiLinQ lines", config)

    def build(self, config: Config):
        company = self.company(name="RaiLinQ", link=get_wiki_link("RaiLinQ"))

        for line_table in self.html.find_all("table"):
            if "border-radius: 11px" not in line_table.attrs.get("style", ""):
                continue
            if line_table.find("th") is None:
                continue
            # pyrefly: ignore [missing-attribute]
            line_code = line_table.find("th").find_all("span", style="color:white;")[0].b.string
            if line_code in ("IC 0300", "ST 3100", "ST 2000"):
                continue
                # pyrefly: ignore [missing-attribute]
            line_name = line_table.find("th").find_all("span", style="color:white;")[1].i.string

            line_colour = "#ff5500" if line_code.startswith("IC") else "#ffaa00"
            line = self.line(
                code=line_code,
                name=line_name,
                company=company,
                tech_mode=RailTechMode(tech=Technology.WARP, mode=RailMode.TRAIN),
                colour=line_colour,
            )

            builder = self.builder(line)
            for b in line_table.p.find_all("b"):  # pyrefly: ignore [missing-attribute]
                name = str(b.string)
                if name == "Wazamawazi Queen Maxima (Low Level)":
                    name = "Wazamawazi Queen Maxima"
                elif name == "Spruce Valley Airfield":
                    name = "Spring Valley Airfield"
                builder.add(self.station(codes=[name], name=name, company=company))

            builder.connect()
