import sqlite3
import os

DB_PATH = 'bot_database.db'

def init_db():
    """Initialize the SQLite database and create the drivers table if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS driver_topics (
            motive_driver_id INTEGER PRIMARY KEY,
            driver_name TEXT,
            telegram_topic_id INTEGER
        )
    ''')
    
    # Table to keep track of the last processed log ID or timestamp
    # so we don't send duplicate logs.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sync_state (
            id INTEGER PRIMARY KEY DEFAULT 1,
            last_log_id TEXT
        )
    ''')
    
    # Tables for vehicle tracking
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vehicle_topics (
            vehicle_id INTEGER PRIMARY KEY,
            vehicle_name TEXT,
            telegram_topic_id INTEGER
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vehicle_state (
            vehicle_id INTEGER PRIMARY KEY,
            last_location_id TEXT,
            last_description TEXT,
            last_type TEXT,
            last_located_at TEXT
        )
    ''')
    
    # Table to store all driver log events for HOS calculations
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS driver_events (
            event_id TEXT PRIMARY KEY,
            driver_id TEXT,
            event_type TEXT,
            start_time TEXT,
            end_time TEXT,
            vehicle_id TEXT
        )
    ''')
    
    conn.commit()
    conn.close()

def get_topic_for_driver(driver_id: int) -> int:
    """Return the telegram topic ID for a given driver ID, or None if not found."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT telegram_topic_id FROM driver_topics WHERE motive_driver_id = ?', (driver_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def get_topic_info_for_driver(driver_id: int) -> dict:
    """Return a dict with telegram_topic_id and driver_name for a given driver ID, or None."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT telegram_topic_id, driver_name FROM driver_topics WHERE motive_driver_id = ?', (driver_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {"topic_id": row[0], "driver_name": row[1]}
    return None

def get_driver_by_topic(topic_id: int) -> dict:
    """Return a dict with motive_driver_id and driver_name for a given topic ID, or None."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT motive_driver_id, driver_name FROM driver_topics WHERE telegram_topic_id = ?', (topic_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {"driver_id": row[0], "driver_name": row[1]}
    return None

def save_topic_for_driver(driver_id: int, driver_name: str, topic_id: int, is_active: int = 1):
    """Save a new mapping of driver ID to telegram topic ID."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO driver_topics (motive_driver_id, driver_name, telegram_topic_id, is_active)
        VALUES (?, ?, ?, ?)
    ''', (driver_id, driver_name, topic_id, is_active))
    conn.commit()
    conn.close()

def get_topic_info_for_vehicle(vehicle_id: int) -> dict:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT telegram_topic_id, vehicle_name FROM vehicle_topics WHERE vehicle_id = ?', (vehicle_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {"topic_id": row[0], "vehicle_name": row[1]}
    return None

def save_topic_for_vehicle(vehicle_id: int, vehicle_name: str, topic_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO vehicle_topics (vehicle_id, vehicle_name, telegram_topic_id)
        VALUES (?, ?, ?)
    ''', (vehicle_id, vehicle_name, topic_id))
    conn.commit()
    conn.close()

def get_vehicle_state(vehicle_id: int) -> dict:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT last_location_id, last_description, last_type, last_located_at FROM vehicle_state WHERE vehicle_id = ?', (vehicle_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "last_location_id": row[0],
            "last_description": row[1],
            "last_type": row[2],
            "last_located_at": row[3]
        }
    return None

def save_vehicle_state(vehicle_id: int, location_id: str, description: str, loc_type: str, located_at: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO vehicle_state (vehicle_id, last_location_id, last_description, last_type, last_located_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (vehicle_id, location_id, description, loc_type, located_at))
    conn.commit()
    conn.close()

def get_last_log_id() -> str:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT last_log_id FROM sync_state WHERE id = 1')
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def set_last_log_id(log_id: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO sync_state (id, last_log_id)
        VALUES (1, ?)
    ''', (log_id,))
    conn.commit()
    conn.close()

def event_exists(event_id: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT 1 FROM driver_events WHERE event_id = ?', (event_id,))
    row = cursor.fetchone()
    conn.close()
    return row is not None

def save_driver_event(event_id: str, driver_id: int, event_type: str, start_time: str, end_time: str, vehicle_id: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO driver_events (event_id, driver_id, event_type, start_time, end_time, vehicle_id)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (event_id, driver_id, event_type, start_time, end_time, vehicle_id))
    conn.commit()
    conn.close()

def get_driver_events(driver_id: int) -> list:
    """Return all events for a driver, ordered by start_time ascending."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM driver_events 
        WHERE driver_id = ? 
        ORDER BY start_time ASC
    ''', (driver_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_vehicle_by_topic(topic_id: int) -> dict:
    """Return a dict with vehicle_id and vehicle_name for a given topic ID, or None."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT vehicle_id, vehicle_name FROM vehicle_topics WHERE telegram_topic_id = ?', (topic_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {"vehicle_id": row[0], "vehicle_name": row[1]}
    return None

def get_vehicle_events(vehicle_id: str) -> list:
    """Return all events for a vehicle, ordered by start_time ascending."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM driver_events 
        WHERE vehicle_id = ? 
        ORDER BY start_time ASC
    ''', (str(vehicle_id),))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

if __name__ == '__main__':
    init_db()
    print("Database initialized.")
