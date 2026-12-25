from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID

from gatelogue_ingest.sources.yaml2source import RailYaml2Source, YamlLine, YamlRoute

if TYPE_CHECKING:
    from gatelogue_ingest.sources.line_builder import RailLineBuilder


class ErzLinkTrams(RailYaml2Source):
    name = "Gatelogue (Rail, ErzLink Trams)"
    file_path = Path(__file__).parent / "erzlink_trams.yaml"

    # pyrefly: ignore [bad-override]
    def routing(
        self,
        line_node: UUID,
        builder: RailLineBuilder,
        line_yaml: YamlLine,
        route_yaml: YamlRoute,
        cp: RailYaml2Source._ConnectParams,
    ):
        if line_yaml.code == "0":
            builder.connect_circle(**cp)
        elif line_yaml.code == "X2a":
            builder.connect(until="Euneva Interchange", **cp)
            builder.skip(until="Shellwater Plaza")
            builder.connect(**cp)
        else:
            super().routing(line_node, builder, line_yaml, route_yaml, cp)
