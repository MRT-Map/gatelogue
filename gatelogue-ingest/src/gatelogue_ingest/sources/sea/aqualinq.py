import re

import bs4

from gatelogue_ingest.config import Config
from gatelogue_ingest.db import SeaMode, SeaTechMode, Technology
from gatelogue_ingest.downloader import get_wiki_html, get_wiki_link
from gatelogue_ingest.source import SeaSource


class AquaLinQ(SeaSource):
    name = "MRT Wiki (Sea, AquaLinQ)"
    html: bs4.BeautifulSoup

    def prepare(self, config: Config):
        self.html = get_wiki_html("AquaLinQ", config)

    def build(self, config: Config):
        company = self.company(name="AquaLinQ", link=get_wiki_link("AquaLinQ"))

        for h3 in self.html.find_all("h3"):
            # pyrefly: ignore [missing-attribute]
            if (match := re.search(r"([^:]*): (.*)", h3.find("span", class_="mw-headline").string)) is None:
                continue
            line_code = match.group(1)
            line_name = match.group(2)
            line = self.line(
                code=line_code,
                company=company,
                name=line_name,
                tech_mode=SeaTechMode(tech=Technology.WARP, mode=SeaMode.FERRY),
            )

            # pyrefly: ignore [missing-attribute]
            p: bs4.Tag = h3.next_sibling.next_sibling.next_sibling.next_sibling.next_sibling

            builder = self.builder(line)
            for b in (
                (a.strip() for a in p.strings if a.strip())
                if line_code == "AQ1800"
                else (b.string for b in p.find_all("b") if b.string)
            ):
                builder.add(self.stop(codes=[b], name=b, company=company))

            builder.connect()
