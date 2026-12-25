from __future__ import annotations

import enum
from typing import ClassVar, Self
from uuid import UUID

from gatelogue_ingest.source import BusSource, RailSource, SeaSource


class OneWay(enum.StrEnum):
    FORWARDS = enum.auto()
    BACKWARDS = enum.auto()


class DirectionLabelSentinel(enum.StrEnum):
    TO_FIRST_STATION = "TO_FIRST_STATION"
    TO_LAST_STATION = "TO_LAST_STATION"
    TO_NEXT_STATION = "TO_NEXT_STATION"
    DEFAULT_DIRECTION = "DEFAULT_DIRECTION"


type DirectionLabel = str | DirectionLabelSentinel | None


class PlatformCodeSentinel(enum.StrEnum):
    DEFAULT_CODE = "DEFAULT_CODE"
    LINE_CODE = "LINE_CODE"


type PlatformCode = str | PlatformCodeSentinel | None


class LineBuilder[SRC: (BusSource, RailSource, SeaSource)]:
    default_forward_code: ClassVar[PlatformCode] = "forwards"
    default_backward_code: ClassVar[PlatformCode] = "backwards"

    def _station(self, **kwargs) -> UUID:
        raise NotImplementedError

    def _platform(self, **kwargs) -> UUID:
        raise NotImplementedError

    def _connection(self, **kwargs) -> UUID:
        raise NotImplementedError

    def _station_name_to_uuid(self, name: str) -> UUID:
        # SELECT i FROM Table WHERE i IN $stns AND name = $name
        raise NotImplementedError

    def _station_name(self, station: UUID) -> str:
        # SELECT name FROM Table WHERE i = ?1
        raise NotImplementedError

    def _line_code(self) -> str:
        # SELECT code FROM Table WHERE i = ?1
        raise NotImplementedError

    def _station_has_platform(self, station: UUID, platform: UUID) -> bool:
        # SELECT 1 FROM Table WHERE i = $platform AND station = $station -> rowcount == 1
        raise NotImplementedError

    def __init__(self, src: SRC, line: UUID):
        self.src = src
        self.line = line

        self.station_list: list[UUID] = []
        self.cursor = 0
        self.prev_platform_forwards: UUID | None = None
        self.prev_platform_backwards: UUID | None = None

    def add(self, *stations: UUID):
        self.station_list.extend(stations)

    def _resolve_direction(
        self, direction: DirectionLabel, default: DirectionLabel, next_station: UUID | None = None
    ) -> DirectionLabel:
        if direction == DirectionLabelSentinel.DEFAULT_DIRECTION:
            return self._resolve_direction(default, default, next_station)
        if direction == DirectionLabelSentinel.TO_FIRST_STATION:
            return f"towards {self._station_name(self.station_list[0])}"
        if direction == DirectionLabelSentinel.TO_LAST_STATION:
            return f"towards {self._station_name(self.station_list[-1])}"
        if direction == DirectionLabelSentinel.TO_NEXT_STATION:
            if next_station is None:
                msg = "No next station"
                raise ValueError(msg)
            return f"towards {self._station_name(next_station)}"
        return direction

    def _resolve_platform_code(self, code: PlatformCode, direction: OneWay) -> PlatformCode:
        if code == PlatformCodeSentinel.DEFAULT_CODE:
            return (
                # pyrefly: ignore [unsupported-operation]
                self._line_code()
                + "-"
                + (self.default_forward_code if direction == OneWay.FORWARDS else self.default_backward_code)
            )
        if code == PlatformCodeSentinel.LINE_CODE:
            return self._line_code()
        return code

    def connect_to(
        self,
        station: str | UUID,
        *,
        one_way: OneWay | None = None,
        forward_code: PlatformCode = PlatformCodeSentinel.DEFAULT_CODE,
        backward_code: PlatformCode = PlatformCodeSentinel.DEFAULT_CODE,
        forward_direction: DirectionLabel = DirectionLabelSentinel.DEFAULT_DIRECTION,
        backward_direction: DirectionLabel = DirectionLabelSentinel.DEFAULT_DIRECTION,
        **_,
    ):

        # pyrefly: ignore [redefinition]
        station: UUID = self._station_name_to_uuid(station) if isinstance(station, str) else station
        forward_direction = self._resolve_direction(
            forward_direction, DirectionLabelSentinel.TO_NEXT_STATION, next_station=station
        )  # pyrefly: ignore[bad-argument-type]
        backward_direction = self._resolve_direction(
            backward_direction, DirectionLabelSentinel.TO_FIRST_STATION, next_station=station
        )  # pyrefly: ignore[bad-argument-type]
        forward_code = self._resolve_platform_code(forward_code, OneWay.FORWARDS)
        backward_code = self._resolve_platform_code(backward_code, OneWay.BACKWARDS)

        if one_way != "backwards":
            platform_forwards = self._platform(
                code=forward_code,
                station=station,
            )
            if self.prev_platform_forwards is not None and self._station_has_platform(
                station, self.prev_platform_forwards
            ):
                self._connection(
                    line=self.line,
                    from_=self.prev_platform_forwards,
                    to=platform_forwards,
                    direction=forward_direction,
                )
            self.prev_platform_forwards = platform_forwards
        if one_way != "forwards":
            platform_backwards = self._platform(
                code=backward_code,
                station=station,
            )
            if self.prev_platform_backwards is not None and self._station_has_platform(
                station, self.prev_platform_backwards
            ):
                self._connection(
                    line=self.line,
                    from_=platform_backwards,
                    to=self.prev_platform_backwards,
                    direction=backward_direction,
                )
            self.prev_platform_backwards = platform_backwards

    def connect(
        self,
        *,
        until: str | None = None,
        until_before: str | None = None,
        one_way: dict[str, OneWay] | None = None,
        platform_codes: dict[str, tuple[PlatformCode, PlatformCode]] | None = None,
        forward_direction: DirectionLabel = DirectionLabelSentinel.DEFAULT_DIRECTION,
        backward_direction: DirectionLabel = DirectionLabelSentinel.DEFAULT_DIRECTION,
    ):
        if self.cursor == len(self.station_list):
            return
        forward_direction = self._resolve_direction(forward_direction, DirectionLabelSentinel.TO_LAST_STATION)
        backward_direction = self._resolve_direction(backward_direction, DirectionLabelSentinel.TO_FIRST_STATION)
        one_way = one_way or {}
        platform_codes = platform_codes or {}

        while True:
            station = self.station_list[self.cursor]
            station_name = self._station_name(station)
            line_code = self._line_code()

            forward_code, backward_code = platform_codes.get(  # pyrefly: ignore[no-matching-overload]
                station_name,
                (
                    line_code + "-" + self.default_forward_code,  # pyrefly: ignore[unsupported-operation]
                    line_code + "-" + self.default_backward_code,  # pyrefly: ignore[unsupported-operation]
                ),
            )
            self.connect_to(
                station,
                one_way=one_way.get(station_name, one_way.get("*", None)),  # pyrefly: ignore[no-matching-overload]
                forward_code=forward_code,
                backward_code=backward_code,
                forward_direction=forward_direction,
                backward_direction=backward_direction,
            )

            self.cursor += 1
            if (
                self.cursor >= len(self.station_list)
                or (until is not None and self._station_name(self.station_list[self.cursor - 1]) == until)
                or (until_before is not None and self._station_name(self.station_list[self.cursor]) == until_before)
            ):
                break

    def connect_circle(
        self,
        *,
        one_way: dict[str, OneWay] | None = None,
        platform_codes: dict[str, tuple[str | None, str | None]] | None = None,
        forward_direction: str | None = None,
        backward_direction: str | None = None,
    ):
        self.connect(
            one_way=one_way,
            platform_codes=platform_codes,
            forward_direction=forward_direction,
            backward_direction=backward_direction,
        )
        self.connect_to(
            self.station_list[0],
            # pyrefly: ignore [no-matching-overload]
            one_way=one_way.get(self._station_name(self.station_list[0]), one_way.get("*", None))
            if one_way is not None
            else None,
            forward_direction=forward_direction,
            backward_direction=backward_direction,
        )

    def skip(self, *, until: str, detached: bool = False):
        while self.cursor < len(self.station_list) and self._station_name(self.station_list[self.cursor]) != until:
            self.cursor += 1
        if detached:
            self.prev_platform_forwards = None
            self.prev_platform_backwards = None

    def branch_off(self, *, terminus: str | None = None) -> Self:
        branch = self.copy()

        if terminus is not None:
            self.skip(until=terminus)
            self.cursor += 1
            branch.station_list = self.station_list[: self.cursor]

        return branch

    def branch_detached(self, *, join_back_at: str | None = None) -> Self:
        branch = self.copy()
        branch.prev_platform_forwards = branch.prev_platform_backwards = None
        if join_back_at is not None:
            self.skip(until=join_back_at)
        return branch

    def copy(self) -> Self:
        branch = type(self)(self.src, self.line)
        branch.cursor = self.cursor
        branch.station_list = self.station_list
        branch.prev_platform_forwards = self.prev_platform_forwards
        branch.prev_platform_backwards = self.prev_platform_backwards
        return branch

    def u_turn(self) -> Self:
        self.station_list = list(reversed(self.station_list))
        self.cursor = len(self.station_list) - 1 - self.cursor
        self.prev_platform_backwards, self.prev_platform_forwards = (
            self.prev_platform_forwards,
            self.prev_platform_backwards,
        )
        return self


class BusLineBuilder(LineBuilder[BusSource]):
    def __init__(self, src, line):
        super().__init__(src, line)

    def _station(self, **kwargs) -> UUID:
        return self.src.stop(**kwargs)

    def _platform(self, **kwargs) -> UUID:
        if "station" in kwargs:
            kwargs["stop"] = kwargs["station"]
            del kwargs["station"]
        return self.src.berth(**kwargs)

    def _connection(self, **kwargs) -> UUID:
        return self.src.connection(**kwargs)

    def _station_name_to_uuid(self, name: str) -> UUID:
        return self.src.gd.execute_fetchone(
            "SELECT i FROM BusStopSource WHERE i IN $stns AND name = $name", dict(stns=self.station_list, name=name)
        )[0]

    def _station_name(self, station: UUID) -> str:
        return self.src.gd.execute_fetchone("SELECT name FROM BusStopSource WHERE i = ?1", (station,))[0]

    def _line_code(self) -> str:
        return self.src.gd.execute_fetchone("SELECT code FROM BusLineSource WHERE i = ?1", (self.line,))[0]

    def _station_has_platform(self, station: UUID, platform: UUID) -> bool:
        # SELECT 1 FROM Table WHERE i = $platform AND station = $station -> rowcount == 1
        return (
            self.src.gd.execute(
                "SELECT 1 FROM BusBerthSource WHERE i = $platform AND stop = $station",
                dict(platform=platform, station=station),
            ).rowcount
            == 1
        )


class SeaLineBuilder(LineBuilder[SeaSource]):
    default_forward_code = PlatformCodeSentinel.LINE_CODE
    default_backward_code = PlatformCodeSentinel.LINE_CODE

    def __init__(self, src, line):
        super().__init__(src, line)

    def _station(self, **kwargs) -> UUID:
        return self.src.stop(**kwargs)

    def _platform(self, **kwargs) -> UUID:
        if "station" in kwargs:
            kwargs["stop"] = kwargs["station"]
            del kwargs["station"]
        return self.src.dock(**kwargs)

    def _connection(self, **kwargs) -> UUID:
        return self.src.connection(**kwargs)

    def _station_name_to_uuid(self, name: str) -> UUID:
        return self.src.gd.execute_fetchone(
            "SELECT i FROM SeaStopSource WHERE i IN $stns AND name = $name", dict(stns=self.station_list, name=name)
        )[0]

    def _station_name(self, station: UUID) -> str:
        return self.src.gd.execute_fetchone("SELECT name FROM SeaStopSource WHERE i = ?1", (station,))[0]

    def _line_code(self) -> str:
        return self.src.gd.execute_fetchone("SELECT code FROM SeaLineSource WHERE i = ?1", (self.line,))[0]

    def _station_has_platform(self, station: UUID, platform: UUID) -> bool:
        # SELECT 1 FROM Table WHERE i = $platform AND station = $station -> rowcount == 1
        return (
            self.src.gd.execute(
                "SELECT 1 FROM SeaDockSource WHERE i = $platform AND stop = $station",
                dict(platform=platform, station=station),
            ).rowcount
            == 1
        )


class RailLineBuilder(LineBuilder[RailSource]):
    def __init__(self, src, line):
        super().__init__(src, line)

    def _station(self, **kwargs) -> UUID:
        return self.src.station(**kwargs)

    def _platform(self, **kwargs) -> UUID:
        return self.src.platform(**kwargs)

    def _connection(self, **kwargs) -> UUID:
        return self.src.connection(**kwargs)

    def _station_name_to_uuid(self, name: str) -> UUID:
        return self.src.gd.execute_fetchone(
            "SELECT i FROM RailStationSource WHERE i IN $stns AND name = $name", dict(stns=self.station_list, name=name)
        )[0]

    def _station_name(self, station: UUID) -> str:
        return self.src.gd.execute_fetchone("SELECT name FROM RailStationSource WHERE i = ?1", (station,))[0]

    def _line_code(self) -> str:
        return self.src.gd.execute_fetchone("SELECT code FROM RailLineSource WHERE i = ?1", (self.line,))[0]

    def _station_has_platform(self, station: UUID, platform: UUID) -> bool:
        # SELECT 1 FROM Table WHERE i = $platform AND station = $station -> rowcount == 1
        return (
            self.src.gd.execute(
                "SELECT 1 FROM RailPlatformSource WHERE i = $platform AND station = $station",
                dict(platform=platform, station=station),
            ).rowcount
            == 1
        )
