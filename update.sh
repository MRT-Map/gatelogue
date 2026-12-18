#!/usr/bin/env bash
set -euxo pipefail

uv tool install -U git+https://github.com/mrt-map/gatelogue#subdirectory=gatelogue-aggregator
rm ./data.db ./data-ns.db
gatelogue-aggregator run "$@" | tee log.log
gatelogue-aggregator drop-sources
sqlite3 data.db .dump > data.sql
sqlite3 data-ns.db .dump > data-ns.sql
