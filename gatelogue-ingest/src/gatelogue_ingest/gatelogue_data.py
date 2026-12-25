from __future__ import annotations

from uuid import UUID
import difflib
import re
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import TYPE_CHECKING, Literal, cast

import msgspec
import rich

from gatelogue_ingest.db import DB, AirTechMode, Technology, AirMode
from gatelogue_ingest.logging import ERROR, INFO1, INFO2, RESULT, track
from gatelogue_ingest.sources.dynmap_markers import DynmapMarkers
from gatelogue_ingest.sources.warp_api import WarpAPI

if TYPE_CHECKING:
    from collections.abc import Callable, Container, Iterable

    from gatelogue_ingest.config import Config
    from gatelogue_ingest.source import Source


class GatelogueData:
    def __init__(self, config: Config, sources: Iterable[type[Source]], database=":memory:"):
        self.config = config

        for i, source in enumerate(sources):
            source.priority = i
        self.gd = DB(database)

        self._prepare_aircraft()
        self._build_sources(sources)

        self._prepare_merging_table()
        self._merge_airports_with_unknown_code()

        prev_no_groups, = self.gd.execute_fetchone('SELECT count(distinct "to") FROM Merging', _ty=tuple[int])
        for pass_ in range(1, 10):
            self._merge_equivalent_nodes(pass_)
            self._merge_gates_without_code()

            no_groups, = self.gd.execute_fetchone('SELECT count(distinct "to") FROM Merging', _ty=tuple[int])
            if no_groups == prev_no_groups:
                break
            prev_no_groups = no_groups

        self._dedup_airport_names()
        self._update_gate_mode()
        self._delete_empty_gates()
        self._proximity()
        self._shared_facility()

    def _prepare_aircraft(self):
        class Yaml(msgspec.Struct):
            name: str
            manu: str
            w: int
            h: int
            l: int  # noqa: E741
            tech_mode: AirTechMode = AirTechMode(tech=Technology.WARP, mode=AirMode.PLANE)

        with (Path(__file__).parent / "sources" / "air" / "aircraft.yaml").open() as f:
            file = msgspec.yaml.decode(f.read(), type=list[Yaml])

        self.gd.executemany("INSERT INTO Aircraft (name, manufacturer, width, height, length, tech_mode) VALUES ($name, $manufacturer, $width, $height, $length, $tech_mode)", file)

    def _build_sources(self, sources: Iterable[type[Source]]):
        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            warp_api_thread: Future = executor.submit(WarpAPI.prepare, self.config)
            dynmap_markers_thread: Future = executor.submit(DynmapMarkers.prepare, self.config)
            source_instances: list[Source] = list(executor.map(lambda s: s(self.config, self.gd), sources))
            warp_api_thread.result()
            dynmap_markers_thread.result()

        for source in track(source_instances, INFO1, description="Building sources"):
            rich.print(INFO1 + f"Building for {source.name}")
            source.build(self.config)
            source.report()

    def _prepare_merging_table(self):
        self.gd.execute('INSERT INTO Merging (i, "to") SELECT i, i FROM NodeSource')

    def _update_group(self, i: UUID, to: UUID):
        self.gd.execute('UPDATE Merging SET "to" = ?1 WHERE i = ?2 OR "to" = ?2', (to, i))

    def _merge_airports_with_unknown_code(self):
        name2i = dict(
            self.gd.execute_fetchall(
                "SELECT unnest(names), AirAirport.i FROM AirAirport INNER JOIN Merging on AirAirport.i = Merging.\"to\" WHERE code != ''", _ty=tuple[str, UUID]
            )
        )

        for i, names in track(
                self.gd.execute_fetchall("SELECT i, names FROM AirAirport INNER JOIN Merging on AirAirport.i = Merging.\"to\" WHERE code == ''", _ty=tuple[UUID, list[str]]),
                INFO2,
                description=f"Merging airports",
        ):
            best_name = next(
                iter(difflib.get_close_matches(next(iter(names)), name2i.keys(), 1, 0.0)),
                None,
            )
            if best_name is None:
                rich.print(ERROR + f"AirAirport of name(s) {names} cannot find code")
                continue
            equiv = name2i[best_name]
            equiv_code, equiv_names = self.gd.execute_fetchone("SELECT code, names FROM AirAirportSource WHERE i = ?1", (equiv,), _ty=tuple[str, list[str]])
            rich.print(
                RESULT + f"AirAirport of name(s) {names} found code `{equiv_code}` with similar name(s) {equiv_names}"
            )
            self._update_group(i, equiv)


    def _merge_equivalent_nodes(self, pass_: int):
        merged: set[int] = set()
        for n in track(
            self.gd.execute_fetchall("SELECT i FROM NodeSource", _ty=tuple[]), INFO2, description=f"Merging equivalent nodes (pass {pass_})",
        ):
            if n.i in merged:
                continue
            for equiv in n.equivalent_nodes():
                if n.i == equiv.i:
                    continue
                merged.add(equiv.i)
                if (also_merged := n.merge(equiv, warn_fn=lambda msg: rich.print(ERROR + msg))) is not None:
                    merged |= also_merged

    def _dedup_airport_names(self):
        for n in track(self.gd.nodes(gt.AirAirport), INFO2, description="Deduplicating AirAirport `name` field"):
            names: set[str] = n.names
            ok_names = set()
            for name in sorted(names, key=len, reverse=True):
                if any(
                    (
                        name in existing
                        or sorted(re.sub(r"[^\w\s]", "", name).split())
                        == sorted(re.sub(r"[^\w\s]", "", existing).split())
                    )
                    for existing in ok_names
                ):
                    cur = self.gd.conn.cursor()
                    cur.execute(
                        "DELETE FROM AirAirportNamesSource WHERE i = :i AND name = :name", dict(i=n.i, name=name)
                    )
                    cur.execute("DELETE FROM AirAirportNames WHERE i = :i AND name = :name", dict(i=n.i, name=name))
                else:
                    ok_names.add(name)

    def _merge_gates_without_code(self):
        for airport in track(self.gd.nodes(gt.AirAirport), INFO2, description="Merging AirGates without code"):
            airline2gate = {
                airline: gt.AirGate(self.gd.conn, gate)
                for airline, gate in self.gd.conn.execute(
                    "SELECT airline, max(i) FROM AirGate "
                    "WHERE airport = :i AND code IS NOT NULL GROUP BY airline HAVING count(i) = 1",
                    dict(i=airport.i),
                ).fetchall()
            }
            for n in (
                gt.AirGate(self.gd.conn, i)
                for (i,) in self.gd.conn.execute(
                    "SELECT i FROM AirGate WHERE airport = :i AND code IS NULL", dict(i=airport.i)
                ).fetchall()
            ):
                if (airline := n.airline) is not None and airline.i in airline2gate:
                    airline2gate[airline.i].merge(n, warn_fn=lambda msg: rich.print(ERROR + msg))

    def _update_gate_mode(self):
        for n in track(self.gd.nodes(gt.AirAirport), INFO2, description="Updating AirGate `mode` field"):
            if (modes := n.modes) is None or len(modes) != 1:
                continue
            sources = lambda: {  # noqa: E731
                s
                for (s,) in self.gd.conn.execute(
                    "SELECT DISTINCT source FROM AirAirportModesSource WHERE i = :i",
                    dict(i=n.i),  # noqa: B023
                ).fetchall()
            }
            for gate in n.gates:
                gate.mode = sources(), next(iter(modes))

    def _delete_empty_gates(self):
        empty_gates = (
            gt.AirGate(self.gd.conn, a)
            for (a,) in self.gd.conn.execute(
                "SELECT AirGate.i FROM AirGate "
                'LEFT JOIN AirFlight on AirGate.i = AirFlight."to" OR AirGate.i = AirFlight."from" '
                "WHERE AirFlight.i IS NULL AND AirGate.code IS NULL"
            )
        )
        for gate in track(empty_gates, INFO2, description="Removing empty gates"):
            gate.delete()

    def _isolated_nodes(self, nodes: set[int]) -> list[set[int]]:
        components: list[set] = []
        queue = set()
        while len(nodes) != 0:
            if len(queue) == 0:
                components.append(set())
                ni = next(iter(nodes))
            else:
                ni = next(iter(queue))
                queue.remove(ni)
            components[-1].add(ni)
            nodes.remove(ni)

            n = gt.LocatedNode.auto_type(self.gd.conn, ni)
            queue |= set(n._nodes_in_proximity) & nodes
            if isinstance(n, gt.AirAirport):
                gates = list(n.gates)
                queue |= {f.to.airport.i for g in gates for f in g.flights_from_here} & nodes
                queue |= {f.from_.airport.i for g in gates for f in g.flights_to_here} & nodes
            elif isinstance(n, (gt.BusStop, gt.SeaStop)):
                queue |= {c.to.stop.i for c in n.connections_from_here} & nodes
                queue |= {c.from_.stop.i for c in n.connections_to_here} & nodes
            elif isinstance(n, gt.RailStation):
                queue |= {c.to.station.i for c in n.connections_from_here} & nodes
                queue |= {c.from_.station.i for c in n.connections_to_here} & nodes
        if len(components) > 0:
            components.remove(max(components, key=len))
        return components

    def _proximity(self):
        nodes = {
            gt.LocatedNode(self.gd.conn, i)
            for (i,) in self.gd.conn.execute(
                "SELECT i FROM NodeLocation WHERE world IS NOT NULL AND world != 'Space' AND x IS NOT NULL and y IS NOT NULL"
            )
        }
        processed = []
        for n in track(nodes, INFO2, description="Linking close nodes", nonlinear=True):
            for existing in processed:
                if existing.world != n.world:
                    continue
                x1, y1 = existing.coordinates
                x2, y2 = cast("tuple[int, int]", n.coordinates)
                dist_sq = (x1 - x2) ** 2 + (y1 - y2) ** 2
                threshold = 500**2 if isinstance(existing, gt.AirAirport) or isinstance(n, gt.AirAirport) else 250**2
                if dist_sq < threshold:
                    srcs = {
                        s
                        for (s,) in self.gd.conn.execute(
                            "SELECT DISTINCT source FROM NodeLocationSource "
                            "WHERE (i = :i1 OR i = :i2) AND (world IS true OR coordinates IS TRUE)",
                            dict(i1=n.i, i2=existing.i),
                        )
                    }
                    gt.Proximity.create(self.gd.conn, srcs, node1=n, node2=existing, distance=dist_sq**0.5)
            processed.append(n)

        def dist_sq_fn(n_: gt.LocatedNode, this_: gt.LocatedNode, others: Container[int]):
            if n_.world != this_.world or n_.i in others:
                return float("inf")
            nx, ny = cast("tuple[int, int]", n_.coordinates)
            tx, ty = cast("tuple[int, int]", this_.coordinates)
            return (nx - tx) ** 2 + (ny - ty) ** 2

        prev_length: int | None = None
        for pass_ in range(1, 10):
            isolated = self._isolated_nodes({n.i for n in nodes})
            if len(isolated) == 0:
                break

            for component in track(
                isolated,
                INFO2,
                description=f"Ensuring all located nodes are connected (pass {pass_})",
            ):
                for this_i in component:
                    this = gt.LocatedNode(self.gd.conn, this_i)
                    nearest = min(nodes, key=lambda nr: dist_sq_fn(nr, this, component))
                    if nearest.i in this._nodes_in_proximity:
                        continue
                    distance = dist_sq_fn(nearest, this, component) ** 0.5
                    if distance == float("inf"):
                        continue
                    srcs = {
                        s
                        for (s,) in self.gd.conn.execute(
                            "SELECT DISTINCT source FROM NodeLocationSource "
                            "WHERE (i = :i1 OR i = :i2) AND (world IS true OR coordinates IS TRUE)",
                            dict(i1=this.i, i2=nearest.i),
                        )
                    }
                    gt.Proximity.create(
                        self.gd.conn,
                        srcs,
                        node1=this,
                        node2=nearest,
                        distance=distance,
                    )

            length = sum(len(a) for a in isolated)
            if length == prev_length:
                break
            prev_length = length

    def _shared_facility(self):
        class Yaml(msgspec.Struct):
            c1: str
            c2: str
            s1: str = ""
            s2: str = ""
            code1: str | None = None
            code2: str | None = None
            m1: Literal["Bus", "Rail", "Sea"] = "Rail"
            m2: Literal["Bus", "Rail", "Sea"] = "Rail"

        nonexistent_companies = set()

        def get_company(mode: str, name: str) -> gt.BusCompany | gt.RailCompany | gt.SeaCompany | None:
            if name in nonexistent_companies:
                return None
            company = None
            match mode:
                case "Bus":
                    if (
                        result := self.gd.conn.execute(
                            "SELECT i FROM BusCompany WHERE name = :name", dict(name=name)
                        ).fetchone()
                    ) is not None:
                        company = gt.BusCompany(self.gd.conn, result[0])
                case "Rail":
                    if (
                        result := self.gd.conn.execute(
                            "SELECT i FROM RailCompany WHERE name = :name", dict(name=name)
                        ).fetchone()
                    ) is not None:
                        company = gt.RailCompany(self.gd.conn, result[0])
                case "Sea":
                    if (
                        result := self.gd.conn.execute(
                            "SELECT i FROM SeaCompany WHERE name = :name", dict(name=name)
                        ).fetchone()
                    ) is not None:
                        company = gt.SeaCompany(self.gd.conn, result[0])
                case _:
                    raise ValueError(mode)
            if company is None:
                rich.print(ERROR + f"Company {name} does not exist")
                nonexistent_companies.add(name)
            return company

        def get_stop(
            mode: str, company: gt.BusCompany | gt.RailCompany | gt.SeaCompany, name: str, code: str | None = None
        ) -> gt.BusStop | gt.RailStation | gt.SeaStop | None:
            stop = None
            match mode:
                case "Bus":
                    if code is None:
                        result = self.gd.conn.execute(
                            "SELECT i FROM BusStop WHERE name = :name AND company = :ci", dict(name=name, ci=company.i)
                        ).fetchone()
                    else:
                        result = self.gd.conn.execute(
                            "SELECT BusStop.i from BusStop "
                            "LEFT JOIN BusStopCodes on BusStop.i = BusStopCodes.i "
                            "WHERE code = :code AND company = :ci",
                            dict(code=code, ci=company.i),
                        ).fetchone()
                    if result is not None:
                        stop = gt.BusStop(self.gd.conn, result[0])
                case "Rail":
                    if code is None:
                        result = self.gd.conn.execute(
                            "SELECT i FROM RailStation WHERE name = :name AND company = :ci",
                            dict(name=name, ci=company.i),
                        ).fetchone()
                    else:
                        result = self.gd.conn.execute(
                            "SELECT RailStation.i from RailStation "
                            "LEFT JOIN RailStationCodes on RailStation.i = RailStationCodes.i "
                            "WHERE code = :code AND company = :ci",
                            dict(code=code, ci=company.i),
                        ).fetchone()
                    if result is not None:
                        stop = gt.RailStation(self.gd.conn, result[0])
                case "Sea":
                    if code is None:
                        result = self.gd.conn.execute(
                            "SELECT i FROM SeaStop WHERE name = :name AND company = :ci", dict(name=name, ci=company.i)
                        ).fetchone()
                    else:
                        result = self.gd.conn.execute(
                            "SELECT SeaStop.i from SeaStop "
                            "LEFT JOIN SeaStopCodes on SeaStop.i = SeaStopCodes.i "
                            "WHERE code = :code AND company = :ci",
                            dict(code=code, ci=company.i),
                        ).fetchone()
                    if result is not None:
                        stop = gt.SeaStop(self.gd.conn, result[0])
                case _:
                    raise ValueError(mode)
            if stop is None:
                rich.print(ERROR + f"{company.name} {name} does not exist")
            return stop

        with (Path(__file__).parent / "sources" / "shared_facilities.yaml").open() as f:
            file = msgspec.yaml.decode(f.read(), type=list[Yaml])

        for entry in file:
            if (company1 := get_company(entry.m1, entry.c1)) is None:
                continue
            if (company2 := get_company(entry.m2, entry.c2)) is None:
                continue
            if (stop1 := get_stop(entry.m1, company1, entry.s1, entry.code1)) is None:
                continue
            if (stop2 := get_stop(entry.m2, company2, entry.s2, entry.code2)) is None:
                continue

            gt.SharedFacility.create(self.gd.conn, node1=stop1, node2=stop2)

    def report(self, out_fn: Callable[[str, str], object] | None = None):
        rich.print(INFO1 + "Below is a final report of all nodes collected")
        for node in self.gd.nodes():
            report(node, out_fn=out_fn)
        rich.print(INFO1 + "End of report")
