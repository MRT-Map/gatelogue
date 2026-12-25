import bs4

from gatelogue_ingest.config import Config
from gatelogue_ingest.db import RailMode, RailTechMode, Technology
from gatelogue_ingest.downloader import get_wiki_html, get_wiki_link
from gatelogue_ingest.source import RailSource


class CVCExpress(RailSource):
    name = "MRT Wiki (Rail, CVCExpress)"
    html: bs4.BeautifulSoup

    def prepare(self, config: Config):
        self.html = get_wiki_html("CVCExpress", config)

    def build(self, config: Config):
        company = self.company(name="CVCExpress", link=get_wiki_link("CVCExpress"))

        for h3 in self.html.find_all("h3"):
            line_code_name: str = h3.find("span", class_="mw-headline").string  # pyrefly: ignore [missing-attribute]
            line_code, line_name = line_code_name.split(" -- ")
            line = self.line(
                code=line_code,
                name=line_name,
                company=company,
                tech_mode=RailTechMode(tech=Technology.TRAINCARTS, mode=RailMode.TRAIN),
                colour="#c00",
            )

            ul = h3.find_next("ul")
            builder = self.builder(line)
            for li in ul.find_all("li"):  # pyrefly: ignore [missing-attribute]
                name = li.string.strip()
                builder.add(self.station(codes=[name], name=name, company=company))

            builder.connect()
