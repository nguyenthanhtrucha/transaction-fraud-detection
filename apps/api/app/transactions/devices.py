"""Device registry fed by ingestion: devices are identified by the source SDK fingerprint.

A device row is shared by every customer who uses it; `customer_devices` keeps
when each customer first/last used it (new-device and shared-device signals).
"""
from sqlalchemy import text


def register_device_use(db, *, fingerprint: str, device_type: str, os_name: str | None,
                        customer_id, seen_at) -> object:
    device_id = db.scalar(text("""
        INSERT INTO devices (device_fingerprint, device_type, os_name, first_seen_at, last_seen_at)
        VALUES (:fingerprint, :device_type, :os_name, :seen_at, :seen_at)
        ON CONFLICT (device_fingerprint) DO UPDATE SET
            first_seen_at = LEAST(devices.first_seen_at, EXCLUDED.first_seen_at),
            last_seen_at = GREATEST(devices.last_seen_at, EXCLUDED.last_seen_at),
            os_name = COALESCE(EXCLUDED.os_name, devices.os_name)
        RETURNING device_id"""),
        {'fingerprint': fingerprint, 'device_type': device_type, 'os_name': os_name, 'seen_at': seen_at})
    db.execute(text("""
        INSERT INTO customer_devices (customer_id, device_id, first_seen_at, last_seen_at)
        VALUES (:customer_id, :device_id, :seen_at, :seen_at)
        ON CONFLICT (customer_id, device_id) DO UPDATE SET
            first_seen_at = LEAST(customer_devices.first_seen_at, EXCLUDED.first_seen_at),
            last_seen_at = GREATEST(customer_devices.last_seen_at, EXCLUDED.last_seen_at)"""),
        {'customer_id': customer_id, 'device_id': device_id, 'seen_at': seen_at})
    return device_id
