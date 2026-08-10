import asyncio
import sqlite3
from dotenv import load_dotenv
load_dotenv()
from motive_client import MotiveClient
import db

async def populate_all_drivers():
    m = MotiveClient()
    drivers = await m.get_drivers()
    
    conn = sqlite3.connect(db.DB_PATH)
    cursor = conn.cursor()
    
    count = 0
    for d in drivers:
        user = d.get('user', {})
        if user.get('status') == 'active':
            driver_id = user.get('id')
            name = f"{user.get('first_name')} {user.get('last_name')}"
            
            # Insert into driver_topics with NULL telegram_topic_id if not exists
            cursor.execute("SELECT motive_driver_id FROM driver_topics WHERE motive_driver_id=?", (driver_id,))
            if not cursor.fetchone():
                cursor.execute(
                    "INSERT INTO driver_topics (motive_driver_id, driver_name, telegram_topic_id) VALUES (?, ?, ?)",
                    (driver_id, name, None)
                )
                count += 1
                
    conn.commit()
    conn.close()
    print(f"Added {count} new active drivers to database.")

asyncio.run(populate_all_drivers())
