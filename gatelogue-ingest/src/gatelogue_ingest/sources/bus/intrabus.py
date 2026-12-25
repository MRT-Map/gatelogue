import bs4

from gatelogue_ingest.config import Config
from gatelogue_ingest.downloader import get_wiki_html, get_wiki_link
from gatelogue_ingest.source import BusSource
from gatelogue_ingest.sources.line_builder import OneWay


class IntraBus(BusSource):
    name = "MRT Wiki (Bus, IntraBus)"
    html: bs4.BeautifulSoup

    def prepare(self, config: Config):
        self.html = get_wiki_html("IntraBus", config)

    def build(self, config: Config):
        company = self.company(name="IntraBus", link=get_wiki_link("IntraBus"))

        for table in self.html.find_all("table"):
            if not table("th") or "Route Number" not in table.strings:
                continue
            shift = 1 if "Replacement For" in table.strings else 0
            for tr in table("tr")[1::2]:
                line_code: str = tr("td")[0].find("span").string  # pyrefly: ignore [missing-attribute]
                line = self.line(code=line_code, company=company)

                builder = self.builder(line)
                for li in tr("td")[1 + shift]("li"):
                    if li.find("s") is not None:
                        continue
                    if (name_tag := li.find("b")) is None:
                        continue
                    name: str = next(name_tag.strings)
                    if (more := li.find("i")) is not None:
                        name += " " + more.string.strip()  # pyrefly: ignore [missing-attribute]
                    builder.add(self.stop(codes=[name], name=name, company=company))

                if len(builder.station_list) == 0:
                    continue
                if line_code in ("313", "425"):
                    builder.connect_circle(one_way={"*": OneWay.FORWARDS})
                elif line_code == "419":
                    builder.connect(
                        one_way={
                            "Shenghua International Airport Terminal 1": OneWay.FORWARDS,
                            "Shenghua International Airport Terminal 2": OneWay.FORWARDS,
                        }
                    )
                    builder.connect_to("Shenghua Michigan Avenue", one_way=OneWay.FORWARDS)
                else:
                    builder.connect()
