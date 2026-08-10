import asyncio
import sqlite3
from dotenv import load_dotenv
load_dotenv()
from motive_client import MotiveClient
import db

async def update_active_drivers():
    m = MotiveClient()
    drivers = await m.get_drivers()
    
    conn = sqlite3.connect(db.DB_PATH)
    cursor = conn.cursor()
    
    # First set all to 0
    cursor.execute("UPDATE driver_topics SET is_active = 0")
    
    active_count = 0
    for d in drivers:
        user = d.get('user', {})
        if user.get('status') == 'active':
            driver_id = user.get('id')
            name = f"{user.get('first_name')} {user.get('last_name')}"
            
            # Check if exists
            cursor.execute("SELECT motive_driver_id FROM driver_topics WHERE motive_driver_id=?", (driver_id,))
            if cursor.fetchone():
                cursor.execute("UPDATE driver_topics SET is_active = 1 WHERE motive_driver_id=?", (driver_id,))
            else:
                cursor.execute(
                    "INSERT INTO driver_topics (motive_driver_id, driver_name, telegram_topic_id, is_active) VALUES (?, ?, ?, 1)",
                    (driver_id, name, None)
                )
            active_count += 1
            
    conn.commit()
    conn.close()
    print(f"Updated {active_count} drivers to active.")

asyncio.run(update_active_drivers())
