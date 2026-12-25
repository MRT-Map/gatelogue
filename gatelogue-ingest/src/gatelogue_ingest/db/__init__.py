from enum import StrEnum
from pathlib import Path
from typing import Any, Literal, NotRequired, TypedDict, cast
from uuid import UUID

import duckdb
from duckdb import DuckDBPyConnection


class Metadata(TypedDict):
    _id: Literal["1"]
    version: int
    timestamp: str
    has_sources: NotRequired[bool | None]


class Params(TypedDict):
    priority: int
    name: NotRequired[str | None]


class World(StrEnum):
    NEW = "New"
    OLD = "Old"
    SPACE = "Space"


class Technology(StrEnum):
    WARP = "Warp"
    MINECART = "Minecart"
    TRAINCARTS = "TrainCarts"
    VEHICLES = "Vehicles"
    TRAINCARTS_WARP = "TrainCarts-Warp"


class NodeType(StrEnum):
    AIR_AIRLINE = "AirAirline"
    AIR_AIRPORT = "AirAirport"
    AIR_GATE = "AirGate"
    AIR_FLIGHT = "AirFlight"

    BUS_COMPANY = "BusCompany"
    BUS_LINE = "BusLine"
    BUS_STOP = "BusStop"
    BUS_BERTH = "BusBerth"
    BUS_CONNECTION = "BusConnection"

    SEA_COMPANY = "SeaCompany"
    SEA_LINE = "SeaLine"
    SEA_STOP = "SeaStop"
    SEA_DOCK = "SeaDock"
    SEA_CONNECTION = "SeaConnection"

    RAIL_COMPANY = "RailCompany"
    RAIL_LINE = "RailLine"
    RAIL_STATION = "RailStation"
    RAIL_PLATFORM = "RailPlatform"
    RAIL_CONNECTION = "RailConnection"

    SPAWN_WARP = "SpawnWarp"
    TOWN = "Town"


class Node(TypedDict):
    i: UUID


class NodeLocation(TypedDict):
    i: UUID
    world: NotRequired[World | None]
    x: NotRequired[int | None]
    y: NotRequired[int | None]


class NodeLocationParams(TypedDict):
    world: NotRequired[World | None]
    coordinates: NotRequired[tuple[int, int] | None]


class AirMode(StrEnum):
    HELICOPTER = "Helicopter"
    SEAPLANE = "Seaplane"
    PLANE = "Plane"


class AirTechMode(TypedDict):
    tech: Technology
    mode: AirMode


class Aircraft(TypedDict):
    name: str
    manufacturer: str
    width: int
    height: int
    length: int
    tech_mode: AirTechMode


class AirAirline(TypedDict):
    i: UUID
    name: str
    link: NotRequired[str | None]


class AirAirlineParams(TypedDict):
    name: str
    link: NotRequired[str | None]


class AirAirport(TypedDict):
    i: UUID
    code: str
    names: list[str]
    tech_modes: NotRequired[list[AirTechMode]]
    link: NotRequired[str | None]


class AirAirportParams(NodeLocationParams):
    code: str
    names: list[str]
    tech_modes: NotRequired[list[AirTechMode]]
    link: NotRequired[str | None]


class AirGate(TypedDict):
    i: UUID
    airport: UUID
    airline: NotRequired[UUID | None]
    code: NotRequired[str | None]
    width: NotRequired[int | None]
    tech_mode: NotRequired[AirTechMode | None]


class AirGateParams(NodeLocationParams):
    airport: UUID
    airline: NotRequired[UUID | None]
    code: NotRequired[str | None]
    width: NotRequired[int | None]
    tech_mode: NotRequired[AirTechMode | None]


class AirFlight(TypedDict):
    i: UUID
    from_: UUID
    to: UUID
    airline: UUID
    aircraft: NotRequired[str | None]
    code: str
    duration: NotRequired[int | None]


class AirFlightParams(TypedDict):
    from_: UUID
    to: UUID
    airline: UUID
    aircraft: NotRequired[str | None]
    code: str
    duration: NotRequired[int | None]


class BusMode(StrEnum):
    BUS = "Bus"


class BusTechMode(TypedDict):
    tech: Technology
    mode: BusMode


class BusCompany(TypedDict):
    i: UUID
    name: str
    link: NotRequired[str | None]
    colour: NotRequired[str | None]


class BusCompanyParams(TypedDict):
    name: str
    link: NotRequired[str | None]
    colour: NotRequired[str | None]


class BusLine(TypedDict):
    i: UUID
    company: UUID
    code: str
    name: NotRequired[str | None]
    colour: NotRequired[str | None]
    tech_mode: NotRequired[BusTechMode | None]
    local: NotRequired[bool | None]


class BusLineParams(TypedDict):
    company: UUID
    code: str
    name: NotRequired[str | None]
    colour: NotRequired[str | None]
    tech_mode: NotRequired[BusTechMode | None]
    local: NotRequired[bool | None]


class BusStop(TypedDict):
    i: UUID
    company: UUID
    codes: NotRequired[list[str]]
    name: NotRequired[str | None]
    tech_modes: NotRequired[list[BusTechMode]]


class BusStopParams(NodeLocationParams):
    company: UUID
    codes: NotRequired[list[str]]
    name: NotRequired[str | None]
    tech_modes: NotRequired[list[BusTechMode]]


class BusBerth(TypedDict):
    i: UUID
    stop: UUID
    code: NotRequired[str | None]
    tech_mode: NotRequired[BusTechMode | None]


class BusBerthParams(NodeLocationParams):
    stop: UUID
    code: NotRequired[str | None]
    tech_mode: NotRequired[BusTechMode | None]


class BusConnection(TypedDict):
    i: UUID
    line: UUID
    from_: UUID
    to: UUID
    direction: NotRequired[str | None]
    duration: NotRequired[int | None]


class BusConnectionParams(TypedDict):
    line: UUID
    from_: UUID
    to: UUID
    direction: NotRequired[str | None]
    duration: NotRequired[int | None]


class SeaMode(StrEnum):
    CRUISE = "Cruise"
    FERRY = "Ferry"
    HOVERCRAFT = "Hovercraft"


class SeaTechMode(TypedDict):
    tech: Technology
    mode: SeaMode


class SeaCompany(TypedDict):
    i: UUID
    name: str
    link: NotRequired[str | None]
    colour: NotRequired[str | None]


class SeaCompanyParams(TypedDict):
    name: str
    link: NotRequired[str | None]
    colour: NotRequired[str | None]


class SeaLine(TypedDict):
    i: UUID
    company: UUID
    code: str
    name: NotRequired[str | None]
    colour: NotRequired[str | None]
    tech_mode: NotRequired[SeaTechMode | None]
    local: NotRequired[bool | None]


class SeaLineParams(TypedDict):
    company: UUID
    code: str
    name: NotRequired[str | None]
    colour: NotRequired[str | None]
    tech_mode: NotRequired[SeaTechMode | None]
    local: NotRequired[bool | None]


class SeaStop(TypedDict):
    i: UUID
    company: UUID
    codes: NotRequired[list[str]]
    name: NotRequired[str | None]
    tech_modes: NotRequired[list[SeaTechMode]]


class SeaStopParams(NodeLocationParams):
    company: UUID
    codes: NotRequired[list[str]]
    name: NotRequired[str | None]
    tech_modes: NotRequired[list[SeaTechMode]]


class SeaDock(TypedDict):
    i: UUID
    stop: UUID
    code: NotRequired[str | None]
    tech_mode: NotRequired[SeaTechMode | None]


class SeaDockParams(NodeLocationParams):
    stop: UUID
    code: NotRequired[str | None]
    tech_mode: NotRequired[SeaTechMode | None]


class SeaConnection(TypedDict):
    i: UUID
    line: UUID
    from_: UUID
    to: UUID
    direction: NotRequired[str | None]
    duration: NotRequired[int | None]


class SeaConnectionParams(TypedDict):
    line: UUID
    from_: UUID
    to: UUID
    direction: NotRequired[str | None]
    duration: NotRequired[int | None]


class RailMode(StrEnum):
    GONDOLA = "Gondola"
    TRAM = "Tram"
    TRAIN = "Train"


class RailTechMode(TypedDict):
    tech: Technology
    mode: RailMode


class RailCompany(TypedDict):
    i: UUID
    name: str
    link: NotRequired[str | None]
    colour: NotRequired[str | None]


class RailCompanyParams(TypedDict):
    name: str
    link: NotRequired[str | None]
    colour: NotRequired[str | None]


class RailLine(TypedDict):
    i: UUID
    company: UUID
    code: str
    name: NotRequired[str | None]
    colour: NotRequired[str | None]
    tech_mode: NotRequired[RailTechMode | None]
    local: NotRequired[bool | None]


class RailLineParams(TypedDict):
    company: UUID
    code: str
    name: NotRequired[str | None]
    colour: NotRequired[str | None]
    tech_mode: NotRequired[RailTechMode | None]
    local: NotRequired[bool | None]


class RailStation(TypedDict):
    i: UUID
    company: UUID
    codes: NotRequired[list[str]]
    name: NotRequired[str | None]
    tech_modes: NotRequired[list[RailTechMode]]


class RailStationParams(NodeLocationParams):
    company: UUID
    codes: NotRequired[list[str]]
    name: NotRequired[str | None]
    tech_modes: NotRequired[list[RailTechMode]]


class RailPlatform(TypedDict):
    i: UUID
    station: UUID
    code: NotRequired[str | None]
    tech_mode: NotRequired[RailTechMode | None]


class RailPlatformParams(NodeLocationParams):
    station: UUID
    code: NotRequired[str | None]
    tech_mode: NotRequired[RailTechMode | None]


class RailConnection(TypedDict):
    i: UUID
    line: UUID
    from_: UUID
    to: UUID
    direction: NotRequired[str | None]
    duration: NotRequired[int | None]


class RailConnectionParams(TypedDict):
    line: UUID
    from_: UUID
    to: UUID
    direction: NotRequired[str | None]
    duration: NotRequired[int | None]


class SpawnWarpType(StrEnum):
    PREMIER = "Premier"
    TERMINUS = "Terminus"
    TRAINCARTS = "TrainCarts"
    PORTAL = "Portal"
    MISC = "Misc"


class SpawnWarp(TypedDict):
    i: UUID
    name: str
    warp_type: SpawnWarpType


class SpawnWarpParams(NodeLocationParams):
    name: str
    warp_type: SpawnWarpType


class TownRank(StrEnum):
    UNRANKED = "Unranked"
    COUNCILLOR = "Councillor"
    MAYOR = "Mayor"
    SENATOR = "Senator"
    GOVERNOR = "Governor"
    PREMIER = "Premier"
    COMMUNITY = "Community"


class Town(TypedDict):
    i: UUID
    name: str
    rank: TownRank
    mayor: str
    deputy_mayor: str | None


class TownParams(NodeLocationParams):
    name: str
    rank: TownRank
    mayor: str
    deputy_mayor: NotRequired[str | None]


class Proximity(TypedDict):
    node1: UUID
    node2: UUID
    distance: float
    explicit: NotRequired[bool | None]


class ProximityParams(TypedDict):
    node1: UUID
    node2: UUID
    src: int
    distance: float
    explicit: NotRequired[bool | None]


class SharedFacility(TypedDict):
    node1: UUID
    node2: UUID
    transfer_time: int


class SharedFacilityParams(TypedDict):
    node1: UUID
    node2: UUID
    src: int
    transfer_time: int


class DB:
    def __init__(self, database: Path | str = ":memory:"):
        self.con = duckdb.connect(database)
        self.con.execute((Path(__file__).parent / "create.sql").read_text())

    def execute(self, query: duckdb.Statement | str, parameters: object = None) -> DuckDBPyConnection:
        return self.con.execute(query, parameters)

    def executemany(self, query: duckdb.Statement | str, parameters: object = None) -> DuckDBPyConnection:
        return self.con.executemany(query, parameters)

    def execute_fetchone[T: tuple](
        self, query: duckdb.Statement | str, parameters: object = None, _ty: type[T] = tuple[Any, ...]
    ) -> T:
        if (result := self.execute(query, parameters).fetchone()) is None:
            raise RuntimeError(f"No results for {query}")
        return cast("T", result)

    def execute_fetchall[T: tuple](
        self, query: duckdb.Statement | str, parameters: object = None, _ty: type[T] = tuple[Any, ...]
    ) -> list[T]:
        return cast("list[T]", self.execute(query, parameters).fetchall())
