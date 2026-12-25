from __future__ import annotations

import itertools
import re
from typing import TYPE_CHECKING, ClassVar, Generic, Literal, TypedDict, TypeVar
from uuid import UUID

import msgspec

from gatelogue_ingest.db import (
    BusTechMode,
    RailTechMode,
    SeaTechMode,
    World,
)
from gatelogue_ingest.downloader import get_wiki_link
from gatelogue_ingest.source import BusSource, RailSource, SeaSource, Source
from gatelogue_ingest.sources.line_builder import (
    BusLineBuilder,
    DirectionLabel,
    DirectionLabelSentinel,
    OneWay,
    RailLineBuilder,
    SeaLineBuilder,
)

if TYPE_CHECKING:
    from pathlib import Path

    from gatelogue_ingest.config import Config


class YamlRoute(msgspec.Struct):
    stations: list[str]
    forward_direction: DirectionLabel = DirectionLabelSentinel.DEFAULT_DIRECTION
    backward_direction: DirectionLabel = DirectionLabelSentinel.DEFAULT_DIRECTION

class YamlLine[TechMode: (BusTechMode, RailTechMode, SeaTechMode)](msgspec.Struct):
    name: str
    routing: list[YamlRoute] | None = None

    stations: list[str] | None = None
    forward_direction: DirectionLabel = DirectionLabelSentinel.DEFAULT_DIRECTION
    backward_direction: DirectionLabel = DirectionLabelSentinel.DEFAULT_DIRECTION

    colour: str | None = None
    tech_mode: TechMode | None = None
    code: str | None = None
    local: bool | None = None

    def __post_init__(self):
        if self.routing is not None and self.stations is not None:
            msg = "`routing` and `stations` are mutually exclusive"
            raise ValueError(msg)


class Yaml[TechMode: (BusTechMode, RailTechMode, SeaTechMode)](msgspec.Struct):
    company_name: str
    company_link: str | None = None
    lines: list[YamlLine[TechMode]] = msgspec.field(default_factory=list)
    coords: dict[str, tuple[int, int]] = msgspec.field(default_factory=dict)
    merge_codes: list[set[str]] = msgspec.field(default_factory=list)
    proximity: list[set[str]] = msgspec.field(default_factory=list)

    local: bool = False
    colour: str | None = None
    tech_mode: TechMode | None = None
    world: World = World.NEW


class Yaml2Source[Builder: (RailLineBuilder, BusLineBuilder, SeaLineBuilder)](Source):
    name = "Gatelogue"

    file_path: ClassVar[Path]
    TechMode: ClassVar[type[BusTechMode | SeaTechMode | RailTechMode]]

    def _company(self, **kwargs) -> UUID:
        raise NotImplementedError

    def _line(self, **kwargs) -> UUID:
        raise NotImplementedError

    def _station(self, **kwargs) -> UUID:
        raise NotImplementedError

    def _platform(self, **kwargs) -> UUID:
        raise NotImplementedError

    def _connection(self, **kwargs) -> UUID:
        raise NotImplementedError

    def _builder(self, line: UUID) -> Builder:
        raise NotImplementedError

    def build(self, _config: Config):
        with self.file_path.open() as f:
            file = msgspec.yaml.decode(f.read(), type=Yaml[self.TechMode])

        company = self._company(
            name=file.company_name,
            link=None if file.company_link is None else get_wiki_link(file.company_link),
        )

        for codes in file.merge_codes:
            self._station(
                codes=codes,
                company=company,  # pyrefly: ignore [bad-argument-type]
            )

        for line in file.lines:
            line_node = self._line(
                code=line.code or line.name,
                name=line.name,
                colour=line.colour or file.colour,
                local=line.local or file.local,
                tech_mode=line.tech_mode or file.tech_mode,  # pyrefly: ignore [bad-argument-type]
                company=company,  # pyrefly: ignore [bad-argument-type]
            )
            # pyrefly: ignore [bad-argument-type]
            routing = line.routing or [YamlRoute(line.stations, line.forward_direction, line.backward_direction)]
            for route in routing:
                builder = self._builder(line_node)
                one_way: dict[str, OneWay] = {}
                platform_codes: dict[str, tuple[str | None, str | None]] = {}

                for station in route.stations:
                    if (
                        matches := re.match(
                            R"(?P<name>[^@%<>]+)\s*?(?:@(?P<code>[^@%<>]*)|)\s*?(?:%(?P<one_way>[^@%<>]*)|)\s*?(?:<(?P<forward_code>[^@%<>]*)\s*?>(?P<backward_code>[^@%<>]*)|)",
                            station,
                        )
                    ) is None:
                        msg = f"Invalid line `{station}`"
                        raise ValueError(msg)
                    name = matches["name"].strip()
                    code = name if (c := matches["code"]) is None else c.strip()
                    if (direction := matches["one_way"]) is not None:
                        direction = direction.strip()
                        if direction == "forwards":
                            one_way[name] = OneWay.FORWARDS
                        elif direction == "backwards":
                            one_way[name] = OneWay.BACKWARDS
                        else:
                            raise ValueError(f"Unknown direction {direction}")
                    if (forward_code := matches["forward_code"]) is not None and (
                        backward_code := matches["backward_code"]
                    ) is not None:
                        forward_code, backward_code = forward_code.strip(), backward_code.strip()
                        forward_code = None if forward_code == "-" else forward_code
                        backward_code = None if backward_code == "-" else backward_code
                        platform_codes[name] = forward_code, backward_code
                    builder.add(
                        self._station(
                            codes=[code],
                            name=name,
                            company=company,  # pyrefly: ignore [bad-argument-type]
                        )
                    )
                self.routing(
                    line_node,
                    builder,
                    line,
                    route,
                    self._ConnectParams(
                        one_way=one_way,
                        platform_codes=platform_codes,
                        forward_direction=line.forward_direction,
                        backward_direction=line.backward_direction,
                    ),
                )

        for code, (x, z) in file.coords.items():
            self._station(
                codes=[code],
                company=company,  # pyrefly: ignore [bad-argument-type]
                world=file.world,
                coordinates=(x, z),
            )

        for set_ in file.proximity:
            for code1, code2 in itertools.combinations(set_, 2):
                st1 = self._station(
                    codes={code1},
                    company=company,  # pyrefly: ignore [bad-argument-type]
                )
                st2 = self._station(
                    codes={code2},
                    company=company,  # pyrefly: ignore [bad-argument-type]
                )
                x1, y1 = file.coords[code1]
                x2, y2 = file.coords[code2]
                self.proximity(
                    node1=st1,
                    node2=st2,
                    distance=((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5,
                    explicit=True,
                )

    class _ConnectParams(TypedDict, total=False):
        one_way: dict[str, OneWay] | None
        platform_codes: dict[str, tuple[str | None, str | None]] | None
        forward_direction: str | None
        backward_direction: str | None

    def routing(
        self,
        line_node: UUID,
        builder: Builder,
        line_yaml: YamlLine,
        route_yaml: YamlRoute,
        cp: _ConnectParams,
    ):
        builder.connect(**cp)


class BusYaml2Source(Yaml2Source[BusLineBuilder], BusSource):
    TechMode = BusTechMode

    def _company(self, **kwargs) -> UUID:
        return self.company(**kwargs)

    def _line(self, **kwargs) -> UUID:
        return self.line(**kwargs)

    def _station(self, **kwargs) -> UUID:
        return self.stop(**kwargs)

    def _platform(self, **kwargs) -> UUID:
        if "station" in kwargs:
            kwargs["stop"] = kwargs["station"]
            del kwargs["station"]
        return self.berth(**kwargs)

    def _connection(self, **kwargs) -> UUID:
        return self.connection(**kwargs)

    def _builder(self, line: UUID) -> BusLineBuilder:
        return self.builder(line)

class SeaYaml2Source(Yaml2Source[SeaLineBuilder], SeaSource):
    TechMode = SeaTechMode

    def _company(self, **kwargs) -> UUID:
        return self.company(**kwargs)

    def _line(self, **kwargs) -> UUID:
        return self.line(**kwargs)

    def _station(self, **kwargs) -> UUID:
        return self.stop(**kwargs)

    def _platform(self, **kwargs) -> UUID:
        if "station" in kwargs:
            kwargs["stop"] = kwargs["station"]
            del kwargs["station"]
        return self.dock(**kwargs)

    def _connection(self, **kwargs) -> UUID:
        return self.connection(**kwargs)

    def _builder(self, line: UUID) -> SeaLineBuilder:
        return self.builder(line)


class RailYaml2Source(Yaml2Source[RailLineBuilder], RailSource):
    TechMode = RailTechMode

    def _company(self, **kwargs) -> UUID:
        return self.company(**kwargs)

    def _line(self, **kwargs) -> UUID:
        return self.line(**kwargs)

    def _station(self, **kwargs) -> UUID:
        return self.station(**kwargs)

    def _platform(self, **kwargs) -> UUID:
        return self.platform(**kwargs)

    def _connection(self, **kwargs) -> UUID:
        return self.connection(**kwargs)

    def _builder(self, line: UUID) -> RailLineBuilder:
        return self.builder(line)