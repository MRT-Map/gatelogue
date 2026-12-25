BEGIN;

CREATE TABLE Metadata
(
    _id         ENUM ('1') NOT NULL PRIMARY KEY,
    version     UTINYINT   NOT NULL,
    timestamp   TEXT       NOT NULL,
    has_sources BOOLEAN,
);

CREATE TABLE Source
(
    priority UTINYINT PRIMARY KEY,
    name     TEXT
);

CREATE TYPE World AS ENUM ('New', 'Old', 'Space');
CREATE TYPE Technology AS ENUM ('Warp', 'Minecart', 'TrainCarts', 'Vehicles', 'TrainCarts-Warp');

CREATE TYPE NodeType AS ENUM (
    'AirAirline', 'AirAirport', 'AirGate', 'AirFlight',
    'BusCompany', 'BusLine', 'BusStop', 'BusBerth', 'BusConnection',
    'SeaCompany', 'SeaLine', 'SeaStop', 'SeaDock', 'SeaConnection',
    'RailCompany', 'RailLine', 'RailStation', 'RailPlatform', 'RailConnection',
    'SpawnWarp', 'Town'
    );

CREATE TABLE Node
(
    i UUID NOT NULL PRIMARY KEY
);
CREATE TABLE NodeSource
(
    i   UUID     NOT NULL DEFAULT uuidv7(),
    src UTINYINT NOT NULL REFERENCES Source (priority),
    PRIMARY KEY (i, src)
);
CREATE VIEW AllNodes AS
SELECT i, 'AirAirline'::NodeType AS Node
FROM AirAirline
UNION ALL
SELECT i, 'AirAirport'::NodeType
FROM AirAirport
UNION ALL
SELECT i, 'AirGate'::NodeType
FROM AirGate
UNION ALL
SELECT i, 'AirFlight'::NodeType
FROM AirFlight
UNION ALL
SELECT i, 'BusCompany'::NodeType
FROM BusCompany
UNION ALL
SELECT i, 'BusLine'::NodeType
FROM BusLine
UNION ALL
SELECT i, 'BusStop'::NodeType
FROM BusStop
UNION ALL
SELECT i, 'BusBerth'::NodeType
FROM BusBerth
UNION ALL
SELECT i, 'BusConnection'::NodeType
FROM BusConnection
UNION ALL
SELECT i, 'SeaCompany'::NodeType
FROM SeaCompany
UNION ALL
SELECT i, 'SeaLine'::NodeType
FROM SeaLine
UNION ALL
SELECT i, 'SeaStop'::NodeType
FROM SeaStop
UNION ALL
SELECT i, 'SeaDock'::NodeType
FROM SeaDock
UNION ALL
SELECT i, 'SeaConnection'::NodeType
FROM SeaConnection
UNION ALL
SELECT i, 'RailCompany'::NodeType
FROM RailCompany
UNION ALL
SELECT i, 'RailLine'::NodeType
FROM RailLine
UNION ALL
SELECT i, 'RailStation'::NodeType
FROM RailStation
UNION ALL
SELECT i, 'RailPlatform'::NodeType
FROM RailPlatform
UNION ALL
SELECT i, 'RailConnection'::NodeType
FROM RailConnection
UNION ALL
SELECT i, 'SpawnWarp'::NodeType
FROM SpawnWarp
UNION ALL
SELECT i, 'Town'::NodeType
FROM Town;
CREATE VIEW AllNodeSources AS
SELECT i, src, 'AirAirline'::NodeType AS type
FROM AirAirlineSource
UNION ALL
SELECT i, src, 'AirAirport'::NodeType
FROM AirAirportSource
UNION ALL
SELECT i, src, 'AirGate'::NodeType
FROM AirGateSource
UNION ALL
SELECT i, src, 'AirFlight'::NodeType
FROM AirFlightSource
UNION ALL
SELECT i, src, 'BusCompany'::NodeType
FROM BusCompanySource
UNION ALL
SELECT i, src, 'BusLine'::NodeType
FROM BusLineSource
UNION ALL
SELECT i, src, 'BusStop'::NodeType
FROM BusStopSource
UNION ALL
SELECT i, src, 'BusBerth'::NodeType
FROM BusBerthSource
UNION ALL
SELECT i, src, 'BusConnection'::NodeType
FROM BusConnectionSource
UNION ALL
SELECT i, src, 'SeaCompany'::NodeType
FROM SeaCompanySource
UNION ALL
SELECT i, src, 'SeaLine'::NodeType
FROM SeaLineSource
UNION ALL
SELECT i, src, 'SeaStop'::NodeType
FROM SeaStopSource
UNION ALL
SELECT i, src, 'SeaDock'::NodeType
FROM SeaDockSource
UNION ALL
SELECT i, src, 'SeaConnection'::NodeType
FROM SeaConnectionSource
UNION ALL
SELECT i, src, 'RailCompany'::NodeType
FROM RailCompanySource
UNION ALL
SELECT i, src, 'RailLine'::NodeType
FROM RailLineSource
UNION ALL
SELECT i, src, 'RailStation'::NodeType
FROM RailStationSource
UNION ALL
SELECT i, src, 'RailPlatform'::NodeType
FROM RailPlatformSource
UNION ALL
SELECT i, src, 'RailConnection'::NodeType
FROM RailConnectionSource
UNION ALL
SELECT i, src, 'SpawnWarp'::NodeType
FROM SpawnWarpSource
UNION ALL
SELECT i, src, 'Town'::NodeType
FROM TownSource;

CREATE TABLE NodeLocation
(
    i     UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    world World,
    x     INTEGER,
    y     INTEGER,
    CHECK ( (x IS NULL AND y IS NULL) OR (x IS NOT NULL AND y IS NOT NULL) ),
);
CREATE TABLE NodeLocationSource
(
    i     UUID     NOT NULL,
    src   UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    world World,
    x     INTEGER,
    y     INTEGER,
    CHECK ( (x IS NULL AND y IS NULL) OR (x IS NOT NULL AND y IS NOT NULL) ),
);


CREATE TYPE AirMode AS ENUM ('Helicopter', 'Seaplane', 'Plane');
CREATE TYPE AirTechMode AS STRUCT (tech Technology, mode AirMode);

CREATE TABLE Aircraft
(
    name         TEXT PRIMARY KEY,
    manufacturer TEXT        NOT NULL,
    width        UTINYINT    NOT NULL,
    height       UTINYINT    NOT NULL,
    length       UTINYINT    NOT NULL,
    tech_mode    AirTechMode NOT NULL
);

CREATE TABLE AirAirline
(
    i    UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    name TEXT NOT NULL,
    link TEXT,
);
CREATE TABLE AirAirlineSource
(
    i    UUID     NOT NULL,
    src  UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    name TEXT     NOT NULL,
    link TEXT,
);
CREATE MACRO air_airline_display(ii UUID) AS TABLE
SELECT 'AirAirline ' || air_airline_display(ii);
CREATE MACRO air_airline_airports(ii UUID) AS TABLE
SELECT DISTINCT airport AS i
FROM AirGate
WHERE airline = ii
UNION
SELECT DISTINCT airport AS i
FROM AirFlight
         LEFT JOIN AirGate on AirGate.i = "from"
WHERE AirFlight.airline = ii
UNION
SELECT DISTINCT airport AS i
FROM AirFlight
         LEFT JOIN AirGate on AirGate.i = "to"
WHERE AirFlight.airline = ii;
CREATE MACRO air_airline_flights(ii UUID) AS TABLE
SELECT i
FROM AirFlight
WHERE airline = ii;
CREATE MACRO air_airline_gates(ii UUID) AS TABLE
SELECT i
FROM AirGate
WHERE airline = ii
UNION
SELECT "from" AS i
FROM AirFlight
WHERE airline = ii
UNION
SELECT "to" AS i
FROM AirFlight
WHERE airline = ii;

CREATE TABLE AirAirport
(
    i          UUID          NOT NULL PRIMARY KEY REFERENCES NodeLocation (i),

    code       TEXT          NOT NULL,
    names      TEXT[]        NOT NULL,
    tech_modes AirTechMode[] NOT NULL,
    link       TEXT,
);
CREATE TABLE AirAirportSource
(
    i          UUID          NOT NULL,
    src        UTINYINT      NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    code       TEXT          NOT NULL,
    names      TEXT[]        NOT NULL,
    tech_modes AirTechMode[] NOT NULL,
    link       TEXT,
);
CREATE MACRO air_airport_gates(ii UUID) AS TABLE
SELECT i
FROM AirGate
WHERE airport = ii;

CREATE TABLE AirGate
(
    i         UUID NOT NULL PRIMARY KEY REFERENCES NodeLocation (i),

    airport   UUID NOT NULL,
    FOREIGN KEY (airport) REFERENCES AirAirport (i),
    airline   UUID,
    FOREIGN KEY (airline) REFERENCES AirAirline (i),

    code      TEXT,
    width     UTINYINT,
    tech_mode AirTechMode,
);
CREATE TABLE AirGateSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    airport   UUID     NOT NULL,
    FOREIGN KEY (airport, src) REFERENCES AirAirportSource (i, src),
    airline   UUID,
    FOREIGN KEY (airline, src) REFERENCES AirAirlineSource (i, src),

    code      TEXT,
    width     UTINYINT,
    tech_mode AirTechMode,
);
CREATE MACRO air_gate_flights_from_here(ii UUID) AS TABLE
SELECT i
FROM AirFlight
WHERE "from" = ii;
CREATE MACRO air_gate_flights_to_here(ii UUID) AS TABLE
SELECT i
FROM AirFlight
WHERE "to" = ii;

CREATE TABLE AirFlight
(
    i        UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    "from"   UUID NOT NULL,
    FOREIGN KEY ("from") REFERENCES AirGate (i),
    "to"     UUID NOT NULL,
    FOREIGN KEY ("to") REFERENCES AirGate (i),
    airline  UUID NOT NULL,
    FOREIGN KEY (airline) REFERENCES AirAirline (i),

    aircraft TEXT REFERENCES Aircraft (name),
    code     TEXT NOT NULL,
    duration USMALLINT,
);
CREATE TABLE AirFlightSource
(
    i        UUID     NOT NULL,
    src      UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    "from"   UUID     NOT NULL,
    FOREIGN KEY ("from", src) REFERENCES AirGateSource (i, src),
    "to"     UUID     NOT NULL,
    FOREIGN KEY ("to", src) REFERENCES AirGateSource (i, src),
    airline  UUID     NOT NULL,
    FOREIGN KEY (airline, src) REFERENCES AirAirlineSource (i, src),

    aircraft TEXT REFERENCES Aircraft (name),
    code     TEXT     NOT NULL,
    duration USMALLINT,
);


CREATE TYPE BusMode AS ENUM ('Bus');
CREATE TYPE BusTechMode AS STRUCT (tech Technology, mode BusMode);

CREATE TABLE BusCompany
(
    i      UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    name   TEXT NOT NULL,
    link   TEXT,
    colour TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
);
CREATE TABLE BusCompanySource
(
    i      UUID     NOT NULL,
    src    UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    name   TEXT     NOT NULL,
    link   TEXT,
    colour TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
);
CREATE MACRO bus_company_berths(ii UUID) AS TABLE
SELECT DISTINCT BusBerth.i
FROM (SELECT i FROM BusStop WHERE company = ii) A
         INNER JOIN BusBerth on A.i = BusBerth.stop;
CREATE MACRO bus_company_lines(ii UUID) AS TABLE
SELECT i
FROM BusLine
WHERE company = ii;
CREATE MACRO bus_company_stops(ii UUID) AS TABLE
SELECT i
FROM BusStop
WHERE company = ii;

CREATE TABLE BusLine
(
    i         UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    company   UUID NOT NULL,
    FOREIGN KEY (company) REFERENCES BusCompany (i),

    code      TEXT NOT NULL,
    name      TEXT,
    colour    TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    tech_mode BusTechMode,
    local     BOOLEAN,
);
CREATE TABLE BusLineSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    company   UUID     NOT NULL,
    FOREIGN KEY (company, src) REFERENCES BusCompanySource (i, src),

    code      TEXT     NOT NULL,
    name      TEXT,
    colour    TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    tech_mode BusTechMode,
    local     BOOLEAN,
);
CREATE MACRO bus_line_stops(ii UUID) AS TABLE
SELECT DISTINCT BusBerth.stop
FROM (SELECT "from", "to" FROM BusConnection WHERE line = ii) A
         LEFT JOIN BusBerth ON A."from" = BusBerth.i OR A."to" = BusBerth.i;
CREATE MACRO bus_line_berths(ii UUID) AS TABLE
SELECT DISTINCT BusBerth.i
FROM (SELECT "from", "to" FROM BusConnection WHERE line = ii) A
         LEFT JOIN BusBerth ON A."from" = BusBerth.i OR A."to" = BusBerth.i;

CREATE TABLE BusStop
(
    i          UUID          NOT NULL PRIMARY KEY REFERENCES NodeLocation (i),

    company    UUID          NOT NULL,
    FOREIGN KEY (company) REFERENCES BusCompany (i),

    codes      TEXT[]        NOT NULL,
    tech_modes BusTechMode[] NOT NULL,
    name       TEXT,
);
CREATE TABLE BusStopSource
(
    i          UUID          NOT NULL,
    src        UTINYINT      NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    company    UUID          NOT NULL,
    FOREIGN KEY (company, src) REFERENCES BusCompanySource (i, src),

    codes      TEXT[]        NOT NULL,
    tech_modes BusTechMode[] NOT NULL,
    name       TEXT,
);
CREATE MACRO bus_stop_lines(ii UUID) AS TABLE
SELECT DISTINCT BusConnection.line
FROM (SELECT i FROM BusBerth WHERE stop = ii) A
         LEFT JOIN BusConnection ON A.i = BusConnection."from" OR A.i = BusConnection."to";
CREATE MACRO bus_stop_berths(ii UUID) AS TABLE
SELECT i
FROM BusBerth
WHERE stop = ii;
CREATE MACRO bus_stop_connections_from_here(ii UUID) AS TABLE
SELECT DISTINCT BusConnection.i
FROM (SELECT i FROM BusBerth WHERE stop = ii) A
         INNER JOIN BusConnection ON A.i = BusConnection."from";
CREATE MACRO bus_stop_connections_to_here(ii UUID) AS TABLE
SELECT DISTINCT BusConnection.i
FROM (SELECT i FROM BusBerth WHERE stop = ii) A
         INNER JOIN BusConnection ON A.i = BusConnection."to";

CREATE TABLE BusBerth
(
    i         UUID NOT NULL PRIMARY KEY REFERENCES NodeLocation (i),

    stop      UUID NOT NULL,
    FOREIGN KEY (stop) REFERENCES BusStop (i),

    code      TEXT,
    tech_mode BusTechMode,
);
CREATE TABLE BusBerthSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    stop      UUID     NOT NULL,
    FOREIGN KEY (stop, src) REFERENCES BusStopSource (i, src),

    code      TEXT,
    tech_mode BusTechMode,
);
CREATE MACRO bus_berth_lines(ii UUID) AS TABLE
SELECT DISTINCT BusConnection.line
FROM BusConnection
WHERE BusConnection."from" = ii
   OR BusConnection."to" = ii;
CREATE MACRO bus_berth_connections_from_here(ii UUID) AS TABLE
SELECT BusConnection.i
FROM BusConnection
WHERE BusConnection."from" = ii;
CREATE MACRO bus_berth_connections_to_here(ii UUID) AS TABLE
SELECT BusConnection.i
FROM BusConnection
WHERE BusConnection."to" = ii;


CREATE TABLE BusConnection
(
    i         UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    line      UUID NOT NULL,
    FOREIGN KEY (line) REFERENCES BusLine (i),
    "from"    UUID NOT NULL,
    FOREIGN KEY ("from") REFERENCES BusBerth (i),
    "to"      UUID NOT NULL,
    FOREIGN KEY ("to") REFERENCES BusBerth (i),

    direction TEXT,
    duration  USMALLINT
);
CREATE TABLE BusConnectionSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    line      UUID     NOT NULL,
    FOREIGN KEY (line, src) REFERENCES BusLineSource (i, src),
    "from"    UUID     NOT NULL,
    FOREIGN KEY ("from", src) REFERENCES BusBerthSource (i, src),
    "to"      UUID     NOT NULL,
    FOREIGN KEY ("to", src) REFERENCES BusBerthSource (i, src),

    direction TEXT,
    duration  USMALLINT
);


CREATE TYPE SeaMode AS ENUM ('Cruise', 'Ferry', 'Hovercraft');
CREATE TYPE SeaTechMode AS STRUCT (tech Technology, mode SeaMode);

CREATE TABLE SeaCompany
(
    i      UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    name   TEXT NOT NULL,
    link   TEXT,
    colour TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
);
CREATE TABLE SeaCompanySource
(
    i      UUID     NOT NULL,
    src    UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    name   TEXT     NOT NULL,
    link   TEXT,
    colour TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
);
CREATE MACRO sea_company_docks(ii UUID) AS TABLE
SELECT DISTINCT SeaDock.i
FROM (SELECT i FROM SeaStop WHERE company = ii) A
         INNER JOIN SeaDock on A.i = SeaDock.stop;
CREATE MACRO sea_company_lines(ii UUID) AS TABLE
SELECT i
FROM SeaLine
WHERE company = ii;
CREATE MACRO sea_company_stops(ii UUID) AS TABLE
SELECT i
FROM SeaStop
WHERE company = ii;

CREATE TABLE SeaLine
(
    i         UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    company   UUID NOT NULL,
    FOREIGN KEY (company) REFERENCES SeaCompany (i),

    code      TEXT NOT NULL,
    name      TEXT,
    colour    TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    tech_mode SeaTechMode,
    local     BOOLEAN,
);
CREATE TABLE SeaLineSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    company   UUID     NOT NULL,
    FOREIGN KEY (company, src) REFERENCES SeaCompanySource (i, src),

    code      TEXT     NOT NULL,
    name      TEXT,
    colour    TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    tech_mode SeaTechMode,
    local     BOOLEAN,
);
CREATE MACRO sea_line_stops(ii UUID) AS TABLE
SELECT DISTINCT SeaDock.stop
FROM (SELECT "from", "to" FROM SeaConnection WHERE line = ii) A
         LEFT JOIN SeaDock ON A."from" = SeaDock.i OR A."to" = SeaDock.i;
CREATE MACRO sea_line_docks(ii UUID) AS TABLE
SELECT DISTINCT SeaDock.i
FROM (SELECT "from", "to" FROM SeaConnection WHERE line = ii) A
         LEFT JOIN SeaDock ON A."from" = SeaDock.i OR A."to" = SeaDock.i;

CREATE TABLE SeaStop
(
    i          UUID          NOT NULL PRIMARY KEY REFERENCES NodeLocation (i),

    company    UUID          NOT NULL,
    FOREIGN KEY (company) REFERENCES SeaCompany (i),

    codes      TEXT[]        NOT NULL,
    tech_modes SeaTechMode[] NOT NULL,
    name       TEXT,
);
CREATE TABLE SeaStopSource
(
    i          UUID          NOT NULL,
    src        UTINYINT      NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    company    UUID          NOT NULL,
    FOREIGN KEY (company, src) REFERENCES SeaCompanySource (i, src),

    codes      TEXT[]        NOT NULL,
    tech_modes SeaTechMode[] NOT NULL,
    name       TEXT,
);
CREATE MACRO sea_stop_lines(ii UUID) AS TABLE
SELECT DISTINCT SeaConnection.line
FROM (SELECT i FROM SeaDock WHERE stop = ii) A
         LEFT JOIN SeaConnection ON A.i = SeaConnection."from" OR A.i = SeaConnection."to";
CREATE MACRO sea_stop_docks(ii UUID) AS TABLE
SELECT i
FROM SeaDock
WHERE stop = ii;
CREATE MACRO sea_stop_connections_from_here(ii UUID) AS TABLE
SELECT DISTINCT SeaConnection.i
FROM (SELECT i FROM SeaDock WHERE stop = ii) A
         INNER JOIN SeaConnection ON A.i = SeaConnection."from";
CREATE MACRO sea_stop_connections_to_here(ii UUID) AS TABLE
SELECT DISTINCT SeaConnection.i
FROM (SELECT i FROM SeaDock WHERE stop = ii) A
         INNER JOIN SeaConnection ON A.i = SeaConnection."to";

CREATE TABLE SeaDock
(
    i         UUID NOT NULL PRIMARY KEY REFERENCES NodeLocation (i),

    stop      UUID NOT NULL,
    FOREIGN KEY (stop) REFERENCES SeaStop (i),

    code      TEXT,
    tech_mode SeaTechMode,
);
CREATE TABLE SeaDockSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    stop      UUID     NOT NULL,
    FOREIGN KEY (stop, src) REFERENCES SeaStopSource (i, src),

    code      TEXT,
    tech_mode SeaTechMode,
);
CREATE MACRO sea_dock_lines(ii UUID) AS TABLE
SELECT DISTINCT SeaConnection.line
FROM SeaConnection
WHERE SeaConnection."from" = ii
   OR SeaConnection."to" = ii;
CREATE MACRO sea_dock_connections_from_here(ii UUID) AS TABLE
SELECT SeaConnection.i
FROM SeaConnection
WHERE SeaConnection."from" = ii;
CREATE MACRO sea_dock_connections_to_here(ii UUID) AS TABLE
SELECT SeaConnection.i
FROM SeaConnection
WHERE SeaConnection."to" = ii;

CREATE TABLE SeaConnection
(
    i         UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    line      UUID NOT NULL,
    FOREIGN KEY (line) REFERENCES SeaLine (i),
    "from"    UUID NOT NULL,
    FOREIGN KEY ("from") REFERENCES SeaDock (i),
    "to"      UUID NOT NULL,
    FOREIGN KEY ("to") REFERENCES SeaDock (i),

    direction TEXT,
    duration  USMALLINT
);
CREATE TABLE SeaConnectionSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    line      UUID     NOT NULL,
    FOREIGN KEY (line, src) REFERENCES SeaLineSource (i, src),
    "from"    UUID     NOT NULL,
    FOREIGN KEY ("from", src) REFERENCES SeaDockSource (i, src),
    "to"      UUID     NOT NULL,
    FOREIGN KEY ("to", src) REFERENCES SeaDockSource (i, src),

    direction TEXT,
    duration  USMALLINT
);



CREATE TYPE RailMode AS ENUM ('Gondola', 'Tram', 'Train');
CREATE TYPE RailTechMode AS STRUCT (tech Technology, mode RailMode);

CREATE TABLE RailCompany
(
    i      UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    name   TEXT NOT NULL,
    link   TEXT,
    colour TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
);
CREATE TABLE RailCompanySource
(
    i      UUID     NOT NULL,
    src    UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    name   TEXT     NOT NULL,
    link   TEXT,
    colour TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
);
CREATE MACRO rail_company_platforms(ii UUID) AS TABLE
SELECT DISTINCT RailPlatform.i
FROM (SELECT i FROM RailStation WHERE company = ii) A
         INNER JOIN RailPlatform on A.i = RailPlatform.station;
CREATE MACRO rail_company_lines(ii UUID) AS TABLE
SELECT i
FROM RailLine
WHERE company = ii;
CREATE MACRO rail_company_stations(ii UUID) AS TABLE
SELECT i
FROM RailStation
WHERE company = ii;

CREATE TABLE RailLine
(
    i         UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    company   UUID NOT NULL,
    FOREIGN KEY (company) REFERENCES RailCompany (i),

    code      TEXT NOT NULL,
    name      TEXT,
    colour    TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    tech_mode RailTechMode,
    local     BOOLEAN,
);
CREATE TABLE RailLineSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    company   UUID     NOT NULL,
    FOREIGN KEY (company, src) REFERENCES RailCompanySource (i, src),

    code      TEXT     NOT NULL,
    name      TEXT,
    colour    TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    tech_mode RailTechMode,
    local     BOOLEAN,
);
CREATE MACRO rail_line_stations(ii UUID) AS TABLE
SELECT DISTINCT RailPlatform.station
FROM (SELECT "from", "to" FROM RailConnection WHERE line = ii) A
         LEFT JOIN RailPlatform ON A."from" = RailPlatform.i OR A."to" = RailPlatform.i;
CREATE MACRO rail_line_platforms(ii UUID) AS TABLE
SELECT DISTINCT RailPlatform.i
FROM (SELECT "from", "to" FROM RailConnection WHERE line = ii) A
         LEFT JOIN RailPlatform ON A."from" = RailPlatform.i OR A."to" = RailPlatform.i;

CREATE TABLE RailStation
(
    i          UUID           NOT NULL PRIMARY KEY REFERENCES NodeLocation (i),

    company    UUID           NOT NULL,
    FOREIGN KEY (company) REFERENCES RailCompany (i),

    codes      TEXT[]         NOT NULL,
    tech_modes RailTechMode[] NOT NULL,
    name       TEXT,
);
CREATE TABLE RailStationSource
(
    i          UUID           NOT NULL,
    src        UTINYINT       NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    company    UUID           NOT NULL,
    FOREIGN KEY (company, src) REFERENCES RailCompanySource (i, src),

    codes      TEXT[]         NOT NULL,
    tech_modes RailTechMode[] NOT NULL,
    name       TEXT,
);
CREATE MACRO rail_station_lines(ii UUID) AS TABLE
SELECT DISTINCT RailConnection.line
FROM (SELECT i FROM RailPlatform WHERE station = ii) A
         LEFT JOIN RailConnection ON A.i = RailConnection."from" OR A.i = RailConnection."to";
CREATE MACRO rail_station_docks(ii UUID) AS TABLE
SELECT i
FROM RailPlatform
WHERE station = ii;
CREATE MACRO rail_station_connections_from_here(ii UUID) AS TABLE
SELECT DISTINCT RailConnection.i
FROM (SELECT i FROM RailPlatform WHERE station = ii) A
         INNER JOIN RailConnection ON A.i = RailConnection."from";
CREATE MACRO rail_station_connections_to_here(ii UUID) AS TABLE
SELECT DISTINCT RailConnection.i
FROM (SELECT i FROM RailPlatform WHERE station = ii) A
         INNER JOIN RailConnection ON A.i = RailConnection."to";

CREATE TABLE RailPlatform
(
    i         UUID NOT NULL PRIMARY KEY REFERENCES NodeLocation (i),

    station   UUID NOT NULL,
    FOREIGN KEY (station) REFERENCES RailStation (i),

    code      TEXT,
    tech_mode RailTechMode,
);
CREATE TABLE RailPlatformSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    station   UUID     NOT NULL,
    FOREIGN KEY (station, src) REFERENCES RailStationSource (i, src),

    code      TEXT,
    tech_mode RailTechMode,
);
CREATE MACRO rail_platform_lines(ii UUID) AS TABLE
SELECT DISTINCT RailConnection.line
FROM RailConnection
WHERE RailConnection."from" = ii
   OR RailConnection."to" = ii;
CREATE MACRO rail_platform_connections_from_here(ii UUID) AS TABLE
SELECT RailConnection.i
FROM RailConnection
WHERE RailConnection."from" = ii;
CREATE MACRO rail_platform_connections_to_here(ii UUID) AS TABLE
SELECT RailConnection.i
FROM RailConnection
WHERE RailConnection."to" = ii;

CREATE TABLE RailConnection
(
    i         UUID NOT NULL PRIMARY KEY REFERENCES Node (i),

    line      UUID NOT NULL,
    FOREIGN KEY (line) REFERENCES RailLine (i),
    "from"    UUID NOT NULL,
    FOREIGN KEY ("from") REFERENCES RailPlatform (i),
    "to"      UUID NOT NULL,
    FOREIGN KEY ("to") REFERENCES RailPlatform (i),

    direction TEXT,
    duration  USMALLINT
);
CREATE TABLE RailConnectionSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    line      UUID     NOT NULL,
    FOREIGN KEY (line, src) REFERENCES RailLineSource (i, src),
    "from"    UUID     NOT NULL,
    FOREIGN KEY ("from", src) REFERENCES RailPlatformSource (i, src),
    "to"      UUID     NOT NULL,
    FOREIGN KEY ("to", src) REFERENCES RailPlatformSource (i, src),

    direction TEXT,
    duration  USMALLINT
);


CREATE TYPE SpawnWarpType AS ENUM ('Premier', 'Terminus', 'TrainCarts', 'Portal', 'Misc');

CREATE TABLE SpawnWarp
(
    i         UUID          NOT NULL PRIMARY KEY REFERENCES NodeLocation (i),

    name      TEXT          NOT NULL,
    warp_type SpawnWarpType NOT NULL
);
CREATE TABLE SpawnWarpSource
(
    i         UUID          NOT NULL,
    src       UTINYINT      NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    name      TEXT          NOT NULL,
    warp_type SpawnWarpType NOT NULL
);

CREATE TYPE TownRank AS ENUM ('Unranked', 'Councillor', 'Mayor', 'Senator', 'Governor', 'Premier', 'Community');

CREATE TABLE Town
(
    i            UUID     NOT NULL PRIMARY KEY REFERENCES NodeLocation (i),

    name         TEXT     NOT NULL,
    rank         TownRank NOT NULL,
    mayor        TEXT     NOT NULL,
    deputy_mayor TEXT
);
CREATE TABLE TownSource
(
    i            UUID     NOT NULL,
    src          UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    name         TEXT     NOT NULL,
    rank         TownRank NOT NULL,
    mayor        TEXT     NOT NULL,
    deputy_mayor TEXT
);


CREATE TABLE Proximity
(
    node1    UUID NOT NULL REFERENCES NodeLocation (i),
    node2    UUID NOT NULL REFERENCES NodeLocation (i),
    PRIMARY KEY (node1, node2),
    CHECK ( node1 < node2 ),

    distance REAL NOT NULL,
    explicit BOOLEAN,
);
CREATE TABLE ProximitySource
(
    node1    UUID     NOT NULL REFERENCES NodeLocationSource (i),
    node2    UUID     NOT NULL REFERENCES NodeLocationSource (i),
    src      UTINYINT NOT NULL REFERENCES Source (priority),
    PRIMARY KEY (node1, node2, src),
    CHECK ( node1 < node2 ),

    distance REAL     NOT NULL,
    explicit BOOLEAN,
);
CREATE MACRO nodes_in_proximity(ii UUID) AS TABLE
SELECT node1 AS i
FROM Proximity
WHERE node2 = ii
UNION
SELECT node2 AS i
FROM Proximity
WHERE node1 = ii;

CREATE TABLE SharedFacility
(
    node1         UUID NOT NULL REFERENCES NodeLocation (i),
    node2         UUID NOT NULL REFERENCES NodeLocation (i),
    PRIMARY KEY (node1, node2),
    CHECK ( node1 < node2 ),

    transfer_time USMALLINT
);
CREATE TABLE SharedFacilitySource
(
    node1         UUID     NOT NULL REFERENCES NodeLocationSource (i),
    node2         UUID     NOT NULL REFERENCES NodeLocationSource (i),
    src           UTINYINT NOT NULL REFERENCES Source (priority),
    PRIMARY KEY (node1, node2, src),
    CHECK ( node1 < node2 ),

    transfer_time USMALLINT
);
CREATE MACRO shared_facilities(ii UUID) AS TABLE
SELECT node1 AS i
FROM SharedFacility
WHERE node2 = ii
UNION
SELECT node2 AS i
FROM SharedFacility
WHERE node1 = ii;

CREATE TEMP TABLE Merging
(
    i    UUID NOT NULL PRIMARY KEY REFERENCES NodeSource (i),
    "to" UUID NOT NULL REFERENCES NodeSource (i)
);
CREATE INDEX Merging_to_idx ON Merging ("to");

COMMIT;
