-- +goose Up
INSERT INTO devices (id, name) VALUES ('esp32-001', 'Laboratory vessel');
INSERT INTO thresholds (device_id, warning_cm, critical_cm) VALUES ('esp32-001', 15, 20);

-- +goose Down
DELETE FROM events WHERE device_id = 'esp32-001';
DELETE FROM measurements WHERE device_id = 'esp32-001';
DELETE FROM thresholds WHERE device_id = 'esp32-001';
DELETE FROM devices WHERE id = 'esp32-001';
