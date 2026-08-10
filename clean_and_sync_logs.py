import asyncio
import sqlite3
from datetime import datetime, timedelta
from dotenv import load_dotenv
import motive_client
import db

load_dotenv()

async def main():
    conn = sqlite3.connect('bot_database.db')
    cursor = conn.cursor()
    
    # 1. Delete all buggy composite events
    cursor.execute("DELETE FROM driver_events WHERE event_id LIKE '%\_%' ESCAPE '\\'")
    # Let's just delete everything to be perfectly clean and ensure no overlaps!
    # Wait, if we delete everything, what about logs older than 14 days?
    # It's better to delete everything for the drivers we care about or just delete the composite ones.
    cursor.execute("DELETE FROM driver_events WHERE event_id LIKE '%_%'")
    deleted_count = cursor.rowcount
    conn.commit()
    print(f"Deleted {deleted_count} buggy composite events.")
    
    # Also delete the duplicated non-composite ones just in case
    # Actually just deleting all events for the last 14 days is safer
    fourteen_days_ago = (datetime.utcnow() - timedelta(days=14)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cursor.execute("DELETE FROM driver_events WHERE start_time >= ?", (fourteen_days_ago,))
    deleted_recent = cursor.rowcount
    conn.commit()
    print(f"Deleted {deleted_recent} recent events to resync cleanly.")
    
    # 2. Fetch logs for the last 14 days
    m = motive_client.MotiveClient()
    print("Fetching logs for the last 14 days...")
    logs = await m.get_logs(start_time=fourteen_days_ago)
    print(f"Fetched {len(logs)} logs.")
    
    for log_entry in reversed(logs):
        log = log_entry.get("log", {})
        
        driver_info = log.get("driver", {})
        driver_id = driver_info.get("id") or log.get("user_id")
        if not driver_id:
            continue

        events = log.get("events", [])
        if not events:
            continue

        for ev_wrap in events:
            ev = ev_wrap.get("event", ev_wrap)
            e_id = ev.get("id")
            if e_id:
                v_info = ev.get("vehicle") or log.get("vehicle")
                if not v_info and log.get("vehicles"):
                    v_info = log["vehicles"][0].get("vehicle", {})
                if not v_info:
                    v_info = {}
                db.save_driver_event(
                    event_id=str(e_id),
                    driver_id=driver_id,
                    event_type=ev.get("type", "unknown"),
                    start_time=ev.get("start_time", ""),
                    end_time=ev.get("end_time", ""),
                    vehicle_id=str(v_info.get("id", ""))
                )
                
    print("Resync completed.")

if __name__ == "__main__":
    asyncio.run(main())
