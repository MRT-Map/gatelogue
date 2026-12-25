from typing import Unpack
from uuid import UUID

import pandas as pd

from gatelogue_ingest.config import Config
from gatelogue_ingest.db import TownParams, TownRank, World
from gatelogue_ingest.downloader import get_csv
from gatelogue_ingest.source import Source


class TownList(Source):
    name = "MRT Town List"
    df: pd.DataFrame

    def prepare(self, config: Config):
        df1 = get_csv(
            "https://docs.google.com/spreadsheets/d/1JSmJtYkYrEx6Am5drhSet17qwJzOKDI7tE7FxPx4YNI/export?format=csv&gid=0",
            "town-list1",
            config,
        )
        df1["World"] = World.NEW

        df2 = get_csv(
            "https://docs.google.com/spreadsheets/d/1JSmJtYkYrEx6Am5drhSet17qwJzOKDI7tE7FxPx4YNI/export?format=csv&gid=1533469138",
            "town-list2",
            config,
        )
        df2["World"] = World.OLD
        df2["Town Rank"] = TownRank.UNRANKED
        self.df = pd.concat((df1, df2))

    def build(self, config: Config):
        for _, row in self.df.iterrows():
            if pd.isna(row["Town Name"]):
                continue
            self._town(
                name=row["Town Name"],
                rank=row["Town Rank"]
                if row["Town Name"] != "Arisa"
                else TownRank.UNRANKED
                if pd.isna(row["Town Rank"])
                else TownRank.PREMIER,
                mayor=row["Mayor"] if pd.notna(row["Mayor"]) else "MRT Staff",
                deputy_mayor=None if not row["Deputy Mayor"] or pd.isna(row["Deputy Mayor"]) else row["Deputy Mayor"],
                world=row["World"],
                coordinates=None if pd.isna(row["X"]) else (row["X"], row["Z"]),
            )

        self._town(
            name="Central City",
            rank=TownRank.COMMUNITY,
            mayor="MRT Staff",
            deputy_mayor=None,
            world=World.NEW,
            coordinates=(0, 0),
        )

    def _town(self, **kwargs: Unpack[TownParams]) -> UUID:
        self.gd.execute(
            "INSERT INTO TownSource (i, src, name, rank, mayor, deputy_mayor) VALUES ($i, $src, $name, $rank, $mayor, $deputy_mayor)",
            dict(i=(i := self.located_node(**kwargs)), src=self.priority, **kwargs),
        )
        return i
