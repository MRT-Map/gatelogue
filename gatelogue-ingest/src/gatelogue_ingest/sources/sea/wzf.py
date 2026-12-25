import re

import bs4

from gatelogue_ingest.config import Config
from gatelogue_ingest.downloader import get_wiki_html, get_wiki_link
from gatelogue_ingest.source import SeaSource


class WZF(SeaSource):
    name = "MRT Wiki (Sea, West Zeta Ferry)"
    html: bs4.BeautifulSoup

    def prepare(self, config: Config):
        self.html = get_wiki_html("West Zeta Ferry", config)

    def build(self, config: Config):
        company = self.company(name="West Zeta Ferry", link=get_wiki_link("West Zeta Ferry"))

        for table in self.html.find_all("table"):
            if "Status" not in table.th.string:  # pyrefly: ignore [missing-attribute]
                continue
            span = table.previous_sibling.previous_sibling.find(  # pyrefly: ignore [missing-attribute]
                "span", class_="mw-headline"
            ) or table.previous_sibling.previous_sibling.previous_sibling.previous_sibling.find(  # pyrefly: ignore [missing-attribute]
                "span", class_="mw-headline"
            )
            if (result := re.search(r"Line (?P<code>.*?) \((?P<name>.*)\)", span.string)) is None:
                continue
            line_name = result.group("name")
            line_code = result.group("code")
            line = self.line(code=line_code, name=line_name, company=company)
            line_colour = None

            builder = self.builder(line)
            for tr in table.find_all("tr"):
                if len(tr("td")) != 4:
                    continue
                code = next(tr("td")[1].strings)
                name = "".join(tr("td")[2].strings)
                if "planned" in name:
                    continue
                builder.add(self.stop(codes=[code], name=name, company=company))

                line_colour = tr("td")[1].attrs["style"].split(":")[1]  # pyrefly: ignore [missing-attribute]

            self.gd.execute("UPDATE SeaLineSource SET colour = ?1 WHERE i = ?2", (line_colour, line))

            builder.connect()
