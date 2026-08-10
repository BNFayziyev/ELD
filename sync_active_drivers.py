import asyncio
import sqlite3
from dotenv import load_dotenv
import motive_client
import db

load_dotenv()

async def main():
    m = motive_client.MotiveClient()
    drivers = await m.get_drivers()
    print(f"Total drivers fetched: {len(drivers)}")
    
    conn = sqlite3.connect('bot_database.db')
    cursor = conn.cursor()
    
    # First set all to 0
    cursor.execute("UPDATE driver_topics SET is_active = 0")
    
    active_count = 0
    for d in drivers:
        user = d.get('user', {})
        driver_id = user.get('id')
        if user.get('status') == 'active':
            active_count += 1
            # We don't want to create new topics here, just update the existing rows
            cursor.execute("UPDATE driver_topics SET is_active = 1 WHERE motive_driver_id = ?", (driver_id,))
            
    conn.commit()
    conn.close()
    
    print(f"Updated {active_count} active drivers in the database.")

if __name__ == "__main__":
    asyncio.run(main())
