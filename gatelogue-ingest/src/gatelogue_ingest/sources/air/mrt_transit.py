from __future__ import annotations

import re
from typing import TYPE_CHECKING
from uuid import UUID

import pandas as pd

from gatelogue_ingest.db import AirMode, AirTechMode, Technology
from gatelogue_ingest.downloader import get_csv
from gatelogue_ingest.logging import INFO3, track
from gatelogue_ingest.source import AirSource

if TYPE_CHECKING:
    from gatelogue_ingest.config import Config


class MRTTransit(AirSource):
    name = "MRT Transit (Air)"
    df: pd.DataFrame

    def prepare(self, config: Config):
        df1 = get_csv(
            "https://docs.google.com/spreadsheets/d/1wzvmXHQZ7ee7roIvIrJhkP6oCegnB8-nefWpd8ckqps/export?format=csv&gid=379342597",
            "mrt-transit1",
            config,
            header=1,
        )
        df1.rename(
            columns={
                "Unnamed: 0": "Name",
                "Unnamed: 1": "Code",
                "Unnamed: 2": "World",
                "Unnamed: 3": "Operator",
            },
            inplace=True,
        )
        df1.drop(df1.tail(66).index, inplace=True)
        df1["Mode"] = AirMode.SEAPLANE

        df2 = get_csv(
            "https://docs.google.com/spreadsheets/d/1wzvmXHQZ7ee7roIvIrJhkP6oCegnB8-nefWpd8ckqps/export?format=csv&gid=1714326420",
            "mrt-transit2",
            config,
            header=0,
        )
        df2["Mode"] = AirMode.HELICOPTER
        df2.rename(columns={"Airport Name": "Name"}, inplace=True)
        df2.drop(df2.tail(4).index, inplace=True)

        df3 = get_csv(
            "https://docs.google.com/spreadsheets/d/1wzvmXHQZ7ee7roIvIrJhkP6oCegnB8-nefWpd8ckqps/export?format=csv&gid=248317803",
            "mrt-transit3",
            config,
            header=1,
        )
        df3["Mode"] = AirMode.PLANE
        df3.rename(
            columns={
                "Unnamed: 0": "Name",
                "Unnamed: 1": "Code",
                "Unnamed: 2": "World",
                "Unnamed: 3": "Operator",
            },
            inplace=True,
        )
        df3.drop(df3.tail(6).index, inplace=True)

        self.df = pd.concat((df1, df2, df3))

    def build(self, config: Config):
        for airline_name in track(self.df.columns, INFO3, description="Extracting data from CSV", nonlinear=True):
            if airline_name in ("Name", "Code", "World", "Operator", "Owner", "Mode"):
                continue
            airline = self.airline(name=airline_name)
            code2dest: dict[str, list[UUID]] = {}

            for airport_name, airport_code, airport_world, mode, flights in zip(
                self.df["Name"], self.df["Code"], self.df["World"], self.df["Mode"], self.df[airline_name], strict=False
            ):
                if airport_code == "" or pd.isna(flights):
                    continue

                if not pd.notna(airport_name):
                    names = set()
                elif (matches := re.search(r"(.*?) \((.*?)\)", str(airport_name))) is not None:
                    names = {matches.group(2) + " " + matches.group(1), airport_name}
                else:
                    names = {airport_name}
                if airport_code == "CWI":
                    names.update({"UCWT International Airport", "UCWTIA"})

                world = airport_world if pd.notna(airport_world) else None
                tech_mode = AirTechMode(tech=Technology.WARP, mode=mode)

                airport = self.airport(code=airport_code, tech_modes=[tech_mode], names=list(names), world=world)

                if mode == AirMode.HELICOPTER:
                    continue

                for flight_code in str(flights).split(", "):
                    gate = self.gate(
                        code=None,
                        airport=airport,
                        airline=airline,
                        tech_mode=tech_mode,
                    )
                    for other_airport in code2dest.setdefault(flight_code, []):
                        other_gate = self.gate(
                            code=None,
                            airport=other_airport,
                            airline=airline,
                            tech_mode=tech_mode,
                        )
                        self.flight(airline=airline, code=flight_code, from_=gate, to=other_gate)
                        self.flight(airline=airline, code=flight_code, from_=other_gate, to=gate)
                    code2dest[flight_code].append(airport)
