-- +goose Up

-- Current state of a device is kept in its row. The row is also the lock that
-- serialises concurrent packets of the same device.
CREATE TABLE devices (
    id                  TEXT PRIMARY KEY CHECK (id ~ '^[A-Za-z0-9_-]{1,64}$'),
    name                TEXT NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    online              BOOLEAN NOT NULL DEFAULT FALSE,
    last_seen_at        TIMESTAMPTZ,
    last_recorded_at    TIMESTAMPTZ,
    latest_sensor_ok    BOOLEAN NOT NULL DEFAULT FALSE,
    last_valid_at       TIMESTAMPTZ,
    last_valid_level_cm DOUBLE PRECISION,
    last_known_state    TEXT CHECK (last_known_state IN ('NORMAL', 'WARNING', 'CRITICAL')),
    pump_on             BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE thresholds (
    device_id   TEXT PRIMARY KEY REFERENCES devices (id),
    warning_cm  DOUBLE PRECISION NOT NULL,
    critical_cm DOUBLE PRECISION NOT NULL,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT thresholds_order CHECK (critical_cm > warning_cm AND warning_cm > 0)
);

-- recorded_at = min(measured_at, received_at): the only time used for ordering.
CREATE TABLE measurements (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    device_id    TEXT NOT NULL REFERENCES devices (id),
    session_id   TEXT NOT NULL,
    seq          BIGINT NOT NULL CHECK (seq >= 0),
    level_cm     DOUBLE PRECISION,
    raw_level_cm DOUBLE PRECISION,
    valid        BOOLEAN NOT NULL,
    measured_at  TIMESTAMPTZ NOT NULL,
    received_at  TIMESTAMPTZ NOT NULL,
    recorded_at  TIMESTAMPTZ NOT NULL,
    CONSTRAINT measurements_packet_unique UNIQUE (device_id, session_id, seq),
    CONSTRAINT measurements_valid_has_level CHECK (NOT valid OR level_cm IS NOT NULL)
);

CREATE INDEX measurements_device_recorded_idx ON measurements (device_id, recorded_at DESC);

CREATE TABLE events (
    id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    device_id      TEXT NOT NULL REFERENCES devices (id),
    type           TEXT NOT NULL CHECK (type IN ('STATE_NORMAL', 'STATE_WARNING', 'STATE_CRITICAL', 'ONLINE', 'OFFLINE')),
    from_state     TEXT,
    to_state       TEXT,
    level_cm       DOUBLE PRECISION,
    measurement_id BIGINT REFERENCES measurements (id),
    occurred_at    TIMESTAMPTZ NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX events_device_occurred_idx ON events (device_id, occurred_at DESC, id DESC);

-- +goose Down
DROP TABLE events;
DROP TABLE measurements;
DROP TABLE thresholds;
DROP TABLE devices;
