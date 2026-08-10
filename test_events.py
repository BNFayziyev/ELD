import sqlite3
from datetime import datetime
import pytz

def print_events():
    conn = sqlite3.connect('bot_database.db')
    c = conn.cursor()
    c.execute("SELECT event_type, start_time, end_time FROM driver_events WHERE driver_id=? ORDER BY start_time ASC", ('17834260',))
    events = c.fetchall()
    
    print("Events around Jul 30 - Jul 31:")
    for ev in events:
        st = ev[1]
        if "2026-07-30" in st or "2026-07-31" in st or "2026-08-01" in st:
            print(f"Type: {ev[0]}, Start: {st}, End: {ev[2]}")

print_events()
