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

CREATE TABLE Node
(
    i   UUID     NOT NULL PRIMARY KEY
);
CREATE TABLE NodeSource
(
    i   UUID     NOT NULL,
    src UTINYINT NOT NULL REFERENCES Source (priority),
    PRIMARY KEY (i, src)
);

CREATE TABLE NodeLocation
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    world World,
    x     INTEGER,
    y     INTEGER,
    CHECK ( (x IS NULL AND y IS NULL) OR (x IS NOT NULL AND y IS NOT NULL) ),
);
CREATE TABLE NodeLocationSource
(
    i     UUID NOT NULL,
    src   UUID NOT NULL,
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
    techMode     AirTechMode NOT NULL
);

CREATE TABLE AirAirline (
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    name TEXT     NOT NULL,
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

CREATE TABLE AirAirport
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES NodeLocation(i),

    code      TEXT          NOT NULL,
    names     TEXT[]        NOT NULL,
    techModes AirTechMode[] NOT NULL,
    link      TEXT,
);
CREATE TABLE AirAirportSource
(
    i         UUID          NOT NULL,
    src       UTINYINT      NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    code      TEXT          NOT NULL,
    names     TEXT[]        NOT NULL,
    techModes AirTechMode[] NOT NULL,
    link      TEXT,
);

CREATE TABLE AirGate
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES NodeLocation(i),

    airport  UUID     NOT NULL,
    FOREIGN KEY (airport) REFERENCES AirAirport (i),
    airline  UUID,
    FOREIGN KEY (airline) REFERENCES AirAirline (i),

    code     TEXT,
    width    UTINYINT,
    techMode AirTechMode,
);
CREATE TABLE AirGateSource
(
    i        UUID     NOT NULL,
    src      UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    airport  UUID     NOT NULL,
    FOREIGN KEY (airport, src) REFERENCES AirAirportSource (i, src),
    airline  UUID,
    FOREIGN KEY (airline, src) REFERENCES AirAirlineSource (i, src),

    code     TEXT,
    width    UTINYINT,
    techMode AirTechMode,
);

CREATE TABLE AirFlight
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    "from"   UUID     NOT NULL,
    FOREIGN KEY ("from") REFERENCES AirGate (i),
    "to"     UUID     NOT NULL,
    FOREIGN KEY ("to") REFERENCES AirGate (i),
    airline  UUID     NOT NULL,
    FOREIGN KEY (airline) REFERENCES AirAirline (i),

    aircraft TEXT REFERENCES Aircraft (name),
    code     TEXT     NOT NULL,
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
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    name   TEXT     NOT NULL,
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

CREATE TABLE BusLine
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    company  UUID     NOT NULL,
    FOREIGN KEY (company) REFERENCES BusCompany (i),

    code     TEXT     NOT NULL,
    name     TEXT,
    colour   TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    techMode BusTechMode,
    local    BOOLEAN,
);
CREATE TABLE BusLineSource
(
    i        UUID     NOT NULL,
    src      UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    company  UUID     NOT NULL,
    FOREIGN KEY (company, src) REFERENCES BusCompanySource (i, src),

    code     TEXT     NOT NULL,
    name     TEXT,
    colour   TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    techMode BusTechMode,
    local    BOOLEAN,
);

CREATE TABLE BusStop
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES NodeLocation(i),

    company   UUID     NOT NULL,
    FOREIGN KEY (company) REFERENCES BusCompany (i),

    codes     TEXT[],
    name      TEXT,
    techModes BusTechMode[],
);
CREATE TABLE BusStopSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    company   UUID     NOT NULL,
    FOREIGN KEY (company, src) REFERENCES BusCompanySource (i, src),

    codes     TEXT[],
    name      TEXT,
    techModes BusTechMode[],
);

CREATE TABLE BusBerth
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES NodeLocation(i),

    stop     UUID     NOT NULL,
    FOREIGN KEY (stop) REFERENCES BusStop (i),

    code     TEXT,
    techMode BusTechMode,
);
CREATE TABLE BusBerthSource
(
    i        UUID     NOT NULL,
    src      UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    stop     UUID     NOT NULL,
    FOREIGN KEY (stop, src) REFERENCES BusStopSource (i, src),

    code     TEXT,
    techMode BusTechMode,
);

CREATE TABLE BusConnection
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    line      UUID     NOT NULL,
    FOREIGN KEY (line) REFERENCES BusLine (i),
    "from"    UUID     NOT NULL,
    FOREIGN KEY ("from") REFERENCES BusBerth (i),
    "to"      UUID     NOT NULL,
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
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    name   TEXT     NOT NULL,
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

CREATE TABLE SeaLine
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    company  UUID     NOT NULL,
    FOREIGN KEY (company) REFERENCES SeaCompany (i),

    code     TEXT     NOT NULL,
    name     TEXT,
    colour   TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    techMode SeaTechMode,
    local    BOOLEAN,
);
CREATE TABLE SeaLineSource
(
    i        UUID     NOT NULL,
    src      UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    company  UUID     NOT NULL,
    FOREIGN KEY (company, src) REFERENCES SeaCompanySource (i, src),

    code     TEXT     NOT NULL,
    name     TEXT,
    colour   TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    techMode SeaTechMode,
    local    BOOLEAN,
);

CREATE TABLE SeaStop
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES NodeLocation(i),

    company   UUID     NOT NULL,
    FOREIGN KEY (company) REFERENCES SeaCompany (i),

    codes     TEXT[],
    name      TEXT,
    techModes SeaTechMode[],
);
CREATE TABLE SeaStopSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    company   UUID     NOT NULL,
    FOREIGN KEY (company, src) REFERENCES SeaCompanySource (i, src),

    codes     TEXT[],
    name      TEXT,
    techModes SeaTechMode[],
);

CREATE TABLE SeaDock
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES NodeLocation(i),

    stop     UUID     NOT NULL,
    FOREIGN KEY (stop) REFERENCES SeaStop (i),

    code     TEXT,
    techMode SeaTechMode,
);
CREATE TABLE SeaDockSource
(
    i        UUID     NOT NULL,
    src      UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    stop     UUID     NOT NULL,
    FOREIGN KEY (stop, src) REFERENCES SeaStopSource (i, src),

    code     TEXT,
    techMode SeaTechMode,
);

CREATE TABLE SeaConnection
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    line      UUID     NOT NULL,
    FOREIGN KEY (line) REFERENCES SeaLine (i),
    "from"    UUID     NOT NULL,
    FOREIGN KEY ("from") REFERENCES SeaDock (i),
    "to"      UUID     NOT NULL,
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
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    name   TEXT     NOT NULL,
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

CREATE TABLE RailLine
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    company  UUID     NOT NULL,
    FOREIGN KEY (company) REFERENCES RailCompany (i),

    code     TEXT     NOT NULL,
    name     TEXT,
    colour   TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    techMode RailTechMode,
    local    BOOLEAN,
);
CREATE TABLE RailLineSource
(
    i        UUID     NOT NULL,
    src      UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeSource (i, src),

    company  UUID     NOT NULL,
    FOREIGN KEY (company, src) REFERENCES RailCompanySource (i, src),

    code     TEXT     NOT NULL,
    name     TEXT,
    colour   TEXT CHECK ( colour IS NULL OR colour SIMILAR TO '^\#[0-9a-f]{3,6}$' ),
    techMode RailTechMode,
    local    BOOLEAN,
);

CREATE TABLE RailStation
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES NodeLocation(i),

    company   UUID     NOT NULL,
    FOREIGN KEY (company) REFERENCES RailCompany (i),

    codes     TEXT[],
    name      TEXT,
    techModes RailTechMode[],
);
CREATE TABLE RailStationSource
(
    i         UUID     NOT NULL,
    src       UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    company   UUID     NOT NULL,
    FOREIGN KEY (company, src) REFERENCES RailCompanySource (i, src),

    codes     TEXT[],
    name      TEXT,
    techModes RailTechMode[],
);

CREATE TABLE RailPlatform
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES NodeLocation(i),

    stop     UUID     NOT NULL,
    FOREIGN KEY (stop) REFERENCES RailStation (i),

    code     TEXT,
    techMode RailTechMode,
);
CREATE TABLE RailPlatformSource
(
    i        UUID     NOT NULL,
    src      UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    stop     UUID     NOT NULL,
    FOREIGN KEY (stop, src) REFERENCES RailStationSource (i, src),

    code     TEXT,
    techMode RailTechMode,
);

CREATE TABLE RailConnection
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES Node(i),

    line      UUID     NOT NULL,
    FOREIGN KEY (line) REFERENCES RailLine (i),
    "from"    UUID     NOT NULL,
    FOREIGN KEY ("from") REFERENCES RailPlatform (i),
    "to"      UUID     NOT NULL,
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
    i   UUID     NOT NULL PRIMARY KEY REFERENCES NodeLocation(i),

    name     TEXT          NOT NULL,
    warpType SpawnWarpType NOT NULL
);
CREATE TABLE SpawnWarpSource
(
    i        UUID          NOT NULL,
    src      UTINYINT      NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    name     TEXT          NOT NULL,
    warpType SpawnWarpType NOT NULL
);

CREATE TYPE TownRank AS ENUM ('Unranked', 'Councillor', 'Mayor', 'Senator', 'Governor', 'Premier', 'Community');

CREATE TABLE Town
(
    i   UUID     NOT NULL PRIMARY KEY REFERENCES NodeLocation(i),

    name        TEXT     NOT NULL,
    rank        TownRank NOT NULL,
    mayor       TEXT     NOT NULL,
    deputyMayor TEXT
);
CREATE TABLE TownSource
(
    i           UUID     NOT NULL,
    src         UTINYINT NOT NULL,
    PRIMARY KEY (i, src),
    FOREIGN KEY (i, src) REFERENCES NodeLocationSource (i, src),

    name        TEXT     NOT NULL,
    rank        TownRank NOT NULL,
    mayor       TEXT     NOT NULL,
    deputyMayor TEXT
);


CREATE TABLE Proximity
(
    node1    UUID     NOT NULL REFERENCES NodeLocation (i),
    node2    UUID     NOT NULL REFERENCES NodeLocation (i),
    PRIMARY KEY (node1, node2),
    CHECK ( node1 < node2 ),

    distance REAL     NOT NULL,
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

CREATE TABLE SharedFacility
(
    node1 UUID     NOT NULL REFERENCES NodeLocation (i),
    node2 UUID     NOT NULL REFERENCES NodeLocation (i),
    PRIMARY KEY (node1, node2),
    CHECK ( node1 < node2 ),
);
CREATE TABLE SharedFacilitySource
(
    node1 UUID     NOT NULL REFERENCES NodeLocationSource (i),
    node2 UUID     NOT NULL REFERENCES NodeLocationSource (i),
    src   UTINYINT NOT NULL REFERENCES Source (priority),
    PRIMARY KEY (node1, node2, src),
    CHECK ( node1 < node2 ),
);

COMMIT;
