from __future__ import annotations

import contextlib
import os
from collections.abc import Iterable, Sized

import rich
import rich.progress

PROGRESS: rich.progress.Progress = rich.progress.Progress()
if not os.getenv("NO_PROGRESS_BAR"):
    PROGRESS.start()

INFO1 = "[yellow]"
INFO2 = "[green]  "
INFO3 = "[dim green]    "
RESULT = "[cyan]  "
ERROR = "[bold red]!!! "


def track[T](
    it: Iterable[T], level: str, *, description: str, nonlinear: bool = False, total: int | None = None
) -> Iterable[T]:
    if os.getenv("NO_PROGRESS_BAR"):
        rich.print(level + description)
        yield from it
    else:
        total = total or (((len(it) ** 2) // 2 if nonlinear else len(it)) if isinstance(it, Sized) else None)
        t = PROGRESS.add_task(level + description, total=total)
        for i, o in enumerate(it):
            yield o
            PROGRESS.advance(t, i + 1 if nonlinear else 1)
        PROGRESS.remove_task(t)

    rich.print(level + description + " done")


@contextlib.contextmanager
def progress_bar(level: str, description: str):
    if os.getenv("NO_PROGRESS_BAR"):
        rich.print(level + description)
        yield
    else:
        t = PROGRESS.add_task(level + description, total=None)
        yield t
        PROGRESS.remove_task(t)
    rich.print(level + description + " done")


# noinspection SqlResolve
# def report(
#     gd: DB,
#     i: UUID,
#     ty: NodeType,
#     prefix: str | None = None,
#     ignore: Container[NodeType] | None = None,
#     out_fn: Callable[[str, str], object] | None = None,
# ):
#     out_fn = out_fn or (lambda c, text: rich.print(c + text))
#     ignore = ignore or ()
#     if prefix is not None:
#         prefix += ": "
#     else:
#         prefix = ""
#     string = f"{prefix}{ty}({i}) "
#     colour = RESULT
#     match ty:
#         case NodeType.AIR_AIRLINE:
#             name, = gd.execute_fetchone("SELECT name FROM AirAirlineSource WHERE i = ?1", (i,))
#             airports, gates, flights = gd.execute_fetchone("SELECT len(list(A.i)), len(list(B.i)), len(list(C.i)) FROM air_airline_airports(?1) A, air_airline_gates(?1) B, air_airline_flights(?1) C", (i,), _ty=tuple[int, int, int])
#             string += f"has {airports} airports, {gates} gates, {flights} flights"
#             if (
#                     (airports == 0 and NodeType.AIR_AIRPORT not in ignore)
#                     or (gates == 0 and NodeType.AIR_GATE not in ignore)
#                     or (flights == 0 and NodeType.AIR_FLIGHT not in ignore)
#             ):
#                 colour = ERROR
#         case NodeType.AIR_AIRPORT:
#             gates, = gd.execute_fetchone("SELECT len(list(i)) FROM air_airport_gates(?1)", (i,), _ty=tuple[int])
#             string += f"has {gates} gates"
#             if gates == 0 and NodeType.AIR_GATE not in ignore:
#                 colour = ERROR
#         case NodeType.AIR_FLIGHT:
#
#
#     elif isinstance(node, gt.AirFlight):
#         string += f"goes between {node.from_} and {node.to}"
#     elif isinstance(node, gt.BusCompany):
#         lines = len(list(node.lines))
#         stops = len(list(node.stops))
#         berths = len(list(node.berths))
#         string += f"has {lines} lines, {stops} stops, {berths} berths"
#         if (
#             (lines == 0 and gt.BusLine not in ignore)
#             or (stops == 0 and gt.BusStop not in ignore)
#             or (berths == 0 and gt.BusBerth not in ignore)
#         ):
#             colour = ERROR
#     elif isinstance(node, gt.BusLine):
#         stops = len(list(node.stops))
#         berths = len(list(node.berths))
#         string += f"has {stops} stops, {berths} berths"
#         if (stops == 0 and gt.BusStop not in ignore) or (berths == 0 and gt.BusBerth not in ignore):
#             colour = ERROR
#     elif isinstance(node, gt.SeaCompany):
#         lines = len(list(node.lines))
#         stops = len(list(node.stops))
#         docks = len(list(node.docks))
#         string += f"has {lines} lines, {stops} stops, {docks} docks"
#         if (
#             (lines == 0 and gt.SeaLine not in ignore)
#             or (stops == 0 and gt.SeaStop not in ignore)
#             or (docks == 0 and gt.SeaDock not in ignore)
#         ):
#             colour = ERROR
#     elif isinstance(node, gt.SeaLine):
#         stops = len(list(node.stops))
#         docks = len(list(node.docks))
#         string += f"has {stops} stops, {docks} docks"
#         if (stops == 0 and gt.SeaStop not in ignore) or (docks == 0 and gt.SeaDock not in ignore):
#             colour = ERROR
#     elif isinstance(node, gt.RailCompany):
#         lines = len(list(node.lines))
#         stations = len(list(node.stations))
#         platforms = len(list(node.platforms))
#         string += f"has {lines} lines, {stations} stations, {platforms} platforms"
#         if (
#             (lines == 0 and gt.RailLine not in ignore)
#             or (stations == 0 and gt.RailStation not in ignore)
#             or (platforms == 0 and gt.RailPlatform not in ignore)
#         ):
#             colour = ERROR
#     elif isinstance(node, gt.RailLine):
#         stations = len(list(node.stations))
#         platforms = len(list(node.platforms))
#         string += f"has {stations} stations, {platforms} platforms"
#         if (stations == 0 and gt.RailStation not in ignore) or (platforms == 0 and gt.RailPlatform not in ignore):
#             colour = ERROR
#     else:
#         return
#     out_fn(colour, string)
#
#
