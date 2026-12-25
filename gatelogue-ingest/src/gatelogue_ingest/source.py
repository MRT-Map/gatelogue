from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Unpack
from uuid import UUID

import rich

from gatelogue_ingest.db import (
    DB,
    AirAirlineParams,
    AirAirportParams,
    AirFlightParams,
    AirGateParams,
    AirTechMode,
    BusBerthParams,
    BusCompanyParams,
    BusConnectionParams,
    BusLineParams,
    BusStopParams,
    NodeLocationParams,
    NodeType,
    RailCompanyParams,
    RailConnectionParams,
    RailLineParams,
    RailPlatformParams,
    RailStationParams,
    SeaCompanyParams,
    SeaConnectionParams,
    SeaDockParams,
    SeaLineParams,
    SeaStopParams,
)
from gatelogue_ingest.logging import ERROR, INFO1
from gatelogue_ingest.sources.air import hardcode

if TYPE_CHECKING:
    from gatelogue_ingest.sources.line_builder import (
        BusLineBuilder,
        RailLineBuilder,
        SeaLineBuilder,
    )

if TYPE_CHECKING:
    from gatelogue_ingest.config import Config


class Source:
    name: ClassVar[str]
    priority: ClassVar[int] = -1
    report_ignore: tuple[NodeType, ...] = ()
    gd: DB

    def __init__(self, config: Config, gd: DB):
        self.gd = gd
        rich.print(INFO1 + f"Preparing raw data for {self.name}")

        self.prepare(config)

    def prepare(self, config: Config):
        pass

    def build(self, config: Config):
        raise NotImplementedError

    def report(self):
        nodes = self.gd.execute_fetchall(
            "SELECT i, type FROM AllNodeSources WHERE src = ?1", (self.priority,), _ty=tuple[UUID, NodeType]
        )

        if len(nodes) == 0:
            rich.print(ERROR + f"{self.name} yielded no results")

        # for i, ty in nodes:
        #     if ty in self.report_ignore:
        #         continue
        #     report(self.gd, i, ty, prefix=self.name)

    def node(self) -> UUID:
        return self.gd.execute_fetchone(
            "INSERT INTO NodeSource (src) VALUES ($src) RETURNING i", dict(src=self.priority)
        )[0]

    def located_node(self, **kwargs: Unpack[NodeLocationParams]) -> UUID:
        kwargs.setdefault("world", None)
        # pyrefly: ignore[bad-typed-dict-key]
        kwargs["x"] = kwargs["coordinates"][0] if "coordinates" in kwargs else None
        # pyrefly: ignore[bad-typed-dict-key]
        kwargs["y"] = kwargs["coordinates"][1] if "coordinates" in kwargs else None

        self.gd.execute(
            "INSERT INTO NodeLocationSource (i, src, world, x, y) VALUES ($i, $src, $world, $x, $y) RETURNING i",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def proximity(self, **kwargs):
        if kwargs["node1"] > kwargs["node2"]:
            kwargs["node1"], kwargs["node2"] = kwargs["node2"], kwargs["node1"]
        self.gd.execute(
            "INSERT INTO ProximitySource (node1, node2, src, distance, explicit) VALUES ($node1, $node2, $src, $distance, $explicit)",
            dict(src=self.priority, **kwargs),
        )

    def shared_facility(self, **kwargs):
        if kwargs["node1"] > kwargs["node2"]:
            kwargs["node1"], kwargs["node2"] = kwargs["node2"], kwargs["node1"]
        self.gd.execute(
            "INSERT INTO SharedFacilitySource (node1, node2, src) VALUES ($node1, $node2, $src)",
            dict(src=self.priority, **kwargs),
        )


class AirSource(Source):
    def airline(self, **kwargs: Unpack[AirAirlineParams]) -> UUID:
        kwargs["name"] = hardcode.AIRLINE_ALIASES.get(kwargs["name"].strip(), kwargs["name"].strip())
        kwargs.setdefault("link", None)

        self.gd.execute(
            "INSERT INTO AirAirlineSource (i, src, name, link) VALUES ($i, $src, $name, $link)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def airport(self, **kwargs: Unpack[AirAirportParams]) -> UUID:
        kwargs["code"] = hardcode.AIRPORT_ALIASES.get(kwargs["code"].strip(), kwargs["code"].strip())
        kwargs["names"] = list(set(kwargs["names"]))
        kwargs["tech_modes"] = list(set(kwargs.get("tech_modes", [])))
        kwargs.setdefault("link", None)

        self.gd.execute(
            "INSERT INTO AirAirportSource (i, src, code, names, tech_modes, link) VALUES ($i, $src, $code, $names, $tech_modes, $link)",
            dict(i=(i := self.located_node(**kwargs)), src=self.priority, **kwargs),
        )
        return i

    def gate(self, **kwargs: Unpack[AirGateParams]) -> UUID:
        (airport_code,) = self.gd.execute_fetchone(
            "SELECT code FROM AirAirportSource WHERE i = ?1", (kwargs["airport"],), _ty=tuple[str]
        )
        kwargs.setdefault("code", None)
        if kwargs["code"] is not None:
            kwargs["code"] = kwargs["code"].strip()
        kwargs["code"] = (
            d.get(kwargs["code"], kwargs["code"])  # pyrefly: ignore [no-matching-overload]
            if (d := hardcode.GATE_ALIASES.get(airport_code)) is not None
            else kwargs["code"]
        )
        if (
            airport_code in hardcode.DUPLICATE_GATE_NUM
            and kwargs["code"] is not None
            and not kwargs["code"].startswith("T")
        ):
            rich.print(ERROR + self.name + f": Received gate code without terminal `{airport_code} {kwargs['code']}`")
        kwargs.setdefault("airline", None)
        kwargs.setdefault("width", None)
        kwargs.setdefault("tech_mode", None)

        self.gd.execute(
            "INSERT INTO AirGateSource (i, src, airport, airline, code, width, tech_mode) VALUES ($i, $src, $airport, $airline, $code, $width, $tech_mode)",
            dict(i=(i := self.located_node(**kwargs)), src=self.priority, **kwargs),
        )
        return i

    def flight(self, **kwargs: Unpack[AirFlightParams]) -> UUID:
        kwargs.setdefault("aircraft", None)
        kwargs.setdefault("duration", None)
        self.gd.execute(
            'INSERT INTO AirFlightSource (i, src, "from", "to", airline, aircraft, code, duration) VALUES ($i, $src, $from_, $to, $airline, $aircraft, $code, $duration)',
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def connect(
        self,
        *,
        airline: UUID,
        flight_code1: str,
        flight_code2: str | None,
        airport1_code: str = "",
        airport2_code: str = "",
        gate1_code: str | None = None,
        gate2_code: str | None = None,
        airport1_name: str | None = None,
        airport2_name: str | None = None,
        aircraft_name: str | None = None,
        tech_mode: AirTechMode | None = None,
    ):
        if tech_mode is None:
            if (
                result := self.gd.execute("SELECT tech_mode FROM Aircraft WHERE name = ?1", (aircraft_name,)).fetchone()
            ) is None:
                raise RuntimeError(f"Cannot find aircraft with name {aircraft_name}")
            (tech_mode,) = result

        # pyrefly: ignore [bad-argument-type]
        airport1 = self.airport(code=airport1_code, names=None if airport1_name is None else {airport1_name})
        gate1 = self.gate(code=gate1_code, airport=airport1, tech_mode=tech_mode, airline=airline)

        # pyrefly: ignore [bad-argument-type]
        airport2 = self.airport(code=airport2_code, names=None if airport2_name is None else {airport2_name})
        gate2 = self.gate(code=gate2_code, airport=airport2, tech_mode=tech_mode, airline=airline)

        self.flight(airline=airline, code=flight_code1, from_=gate1, to=gate2, aircraft=aircraft_name)
        if flight_code2 is not None:
            self.flight(airline=airline, code=flight_code2, from_=gate2, to=gate1, aircraft=aircraft_name)


class BusSource(Source):
    def company(self, **kwargs: Unpack[BusCompanyParams]) -> UUID:
        kwargs.setdefault("link", None)
        kwargs.setdefault("colour", None)

        self.gd.execute(
            "INSERT INTO BusCompanySource (i, src, name, link, colour) VALUES ($i, $src, $name, $link, $colour)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def line(self, **kwargs: Unpack[BusLineParams]) -> UUID:
        kwargs.setdefault("name", None)
        kwargs.setdefault("colour", None)
        kwargs.setdefault("tech_mode", None)
        kwargs.setdefault("local", None)

        self.gd.execute(
            "INSERT INTO BusLineSource (i, src, company, code, name, colour, tech_mode, local) VALUES ($i, $src, $company, $code, $name, $colour, $tech_mode, $local)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def stop(self, **kwargs: Unpack[BusStopParams]) -> UUID:
        kwargs["codes"] = list(set(kwargs.get("codes", [])))
        kwargs.setdefault("name", None)
        kwargs["tech_modes"] = list(set(kwargs.get("tech_modes", [])))

        self.gd.execute(
            "INSERT INTO BusStopSource (i, src, company, codes, name, tech_modes) VALUES ($i, $src, $company, $codes, $name, $tech_modes)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def berth(self, **kwargs: Unpack[BusBerthParams]) -> UUID:
        kwargs.setdefault("code", None)
        kwargs.setdefault("tech_mode", None)

        self.gd.execute(
            "INSERT INTO BusBerthSource (i, src, stop, code, tech_mode) VALUES ($i, $src, $stop, $code, $tech_mode)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def connection(self, **kwargs: Unpack[BusConnectionParams]) -> UUID:
        kwargs.setdefault("direction", None)
        kwargs.setdefault("duration", None)

        self.gd.execute(
            'INSERT INTO BusConnectionSource (i, src, line, "from", "to", direction, duration) VALUES ($i, $src, $line, $from_, $to, $direction, $duration)',
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def builder(self, line: UUID) -> BusLineBuilder:
        from gatelogue_ingest.sources.line_builder import BusLineBuilder

        return BusLineBuilder(self, line)


class SeaSource(Source):
    def company(self, **kwargs: Unpack[SeaCompanyParams]) -> UUID:
        kwargs.setdefault("link", None)
        kwargs.setdefault("colour", None)

        self.gd.execute(
            "INSERT INTO SeaCompanySource (i, src, name, link, colour) VALUES ($i, $src, $name, $link, $colour)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def line(self, **kwargs: Unpack[SeaLineParams]) -> UUID:
        kwargs.setdefault("name", None)
        kwargs.setdefault("colour", None)
        kwargs.setdefault("tech_mode", None)
        kwargs.setdefault("local", None)

        self.gd.execute(
            "INSERT INTO SeaLineSource (i, src, company, code, name, colour, tech_mode, local) VALUES ($i, $src, $company, $code, $name, $colour, $tech_mode, $local)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def stop(self, **kwargs: Unpack[SeaStopParams]) -> UUID:
        kwargs["codes"] = list(set(kwargs.get("codes", [])))
        kwargs.setdefault("name", None)
        kwargs["tech_modes"] = list(set(kwargs.get("tech_modes", [])))

        self.gd.execute(
            "INSERT INTO SeaStopSource (i, src, company, codes, name, tech_modes) VALUES ($i, $src, $company, $codes, $name, $tech_modes)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def dock(self, **kwargs: Unpack[SeaDockParams]) -> UUID:
        kwargs.setdefault("code", None)
        kwargs.setdefault("tech_mode", None)

        self.gd.execute(
            "INSERT INTO SeaDockSource (i, src, stop, code, tech_mode) VALUES ($i, $src, $stop, $code, $tech_mode)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def connection(self, **kwargs: Unpack[SeaConnectionParams]) -> UUID:
        kwargs.setdefault("direction", None)
        kwargs.setdefault("duration", None)

        self.gd.execute(
            'INSERT INTO SeaConnectionSource (i, src, line, "from", "to", direction, duration) VALUES ($i, $src, $line, $from_, $to, $direction, $duration)',
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def builder(self, line: UUID) -> SeaLineBuilder:
        from gatelogue_ingest.sources.line_builder import SeaLineBuilder

        return SeaLineBuilder(self, line)


class RailSource(Source):
    def company(self, **kwargs: Unpack[RailCompanyParams]) -> UUID:
        kwargs.setdefault("link", None)
        kwargs.setdefault("colour", None)

        self.gd.execute(
            "INSERT INTO RailCompanySource (i, src, name, link, colour) VALUES ($i, $src, $name, $link, $colour)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def line(self, **kwargs: Unpack[RailLineParams]) -> UUID:
        kwargs.setdefault("name", None)
        kwargs.setdefault("colour", None)
        kwargs.setdefault("tech_mode", None)
        kwargs.setdefault("local", None)

        self.gd.execute(
            "INSERT INTO RailLineSource (i, src, company, code, name, colour, tech_mode, local) VALUES ($i, $src, $company, $code, $name, $colour, $tech_mode, $local)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def station(self, **kwargs: Unpack[RailStationParams]) -> UUID:
        kwargs["codes"] = list(set(kwargs.get("codes", [])))
        kwargs.setdefault("name", None)
        kwargs["tech_modes"] = list(set(kwargs.get("tech_modes", [])))

        self.gd.execute(
            "INSERT INTO RailStationSource (i, src, company, codes, name, tech_modes) VALUES ($i, $src, $company, $codes, $name, $tech_modes)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def platform(self, **kwargs: Unpack[RailPlatformParams]) -> UUID:
        kwargs.setdefault("code", None)
        kwargs.setdefault("tech_mode", None)

        self.gd.execute(
            "INSERT INTO RailPlatformSource (i, src, station, code, tech_mode) VALUES ($i, $src, $station, $code, $tech_mode)",
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def connection(self, **kwargs: Unpack[RailConnectionParams]) -> UUID:
        kwargs.setdefault("direction", None)
        kwargs.setdefault("duration", None)

        self.gd.execute(
            'INSERT INTO RailConnectionSource (i, src, line, "from", "to", direction, duration) VALUES ($i, $src, $line, $from_, $to, $direction, $duration)',
            dict(i=(i := self.node()), src=self.priority, **kwargs),
        )
        return i

    def builder(self, line: UUID) -> RailLineBuilder:
        from gatelogue_ingest.sources.line_builder import RailLineBuilder

        return RailLineBuilder(self, line)
