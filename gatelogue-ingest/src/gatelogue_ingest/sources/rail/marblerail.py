import bs4

from gatelogue_ingest.config import Config
from gatelogue_ingest.db import RailMode, RailTechMode, Technology
from gatelogue_ingest.downloader import get_wiki_html, get_wiki_link
from gatelogue_ingest.source import RailSource


class MarbleRail(RailSource):
    name = "MRT Wiki (Rail, MarbleRail)"
    html: bs4.BeautifulSoup

    def prepare(self, config: Config):
        self.html = get_wiki_html("MarbleRail", config)

    def build(self, config: Config):
        company = self.company(name="MarbleRail", link=get_wiki_link("MarbleRail"))

        for line_table in self.html.find_all("table"):
            if line_table.caption is None:
                continue
            line_name: str = line_table.caption.string.split("(")[0].strip()  # pyrefly: ignore [missing-attribute]
            if line_name not in ("Meridia Line",):
                continue
            line = self.line(
                code=line_name,
                name=line_name,
                company=company,
                tech_mode=RailTechMode(tech=Technology.TRAINCARTS, mode=RailMode.TRAIN),
                colour="#cc00cc",
            )

            builder = self.builder(line)
            for tr in line_table.find_all("tr"):
                if len(tr("td")) != 5:
                    continue
                if tr("td")[4].string.strip() != "Opened":  # pyrefly: ignore [missing-attribute]
                    continue
                code: str = tr("td")[0].string  # pyrefly: ignore [bad-assignment]
                name = tr("td")[1].string

                builder.add(self.station(codes=[code], name=name, company=company))

            builder.connect()
