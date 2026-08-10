import asyncio
import os
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv

import db
from motive_client import MotiveClient

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def sync_16_days_history():
    """
    Fetch the last 16 days of logs for active drivers and save events into the database.
    """
    motive = MotiveClient()
    
    # 1. Fetch all drivers to find the active ones
    logger.info("Fetching drivers list...")
    try:
        drivers = await motive.get_drivers()
    except Exception as e:
        logger.error(f"Failed to fetch drivers: {e}")
        return
        
    active_drivers = []
    for d in drivers:
        user = d.get("user", {})
        if user.get("status") == "active":
            active_drivers.append(user)
            
    if not active_drivers:
        # Fallback in case "status" is not the way to check active, 
        # or we just process everyone who has a topic in DB
        logger.warning("No strictly 'active' drivers found. Looking at driver_topics DB.")
        # Wait, earlier we found there are only 2 active drivers out of 272.
        # Let's just iterate over all drivers that have a topic in the DB.
        
    # To be safe, let's sync history for drivers that exist in `driver_topics`
    # because they have already been initialized and we care about them.
    # Actually, we can just process all active drivers in `drivers` list or 
    # checking the 'status' key in `user` object. If 'status' is 'active', process them.
    
    drivers_to_sync = active_drivers
    if not drivers_to_sync:
        # If API doesn't return 'status' clearly, let's fallback to those who have topics
        logger.info("Falling back to syncing drivers who have Telegram topics.")
        import sqlite3
        conn = sqlite3.connect(db.DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT motive_driver_id FROM driver_topics")
        topic_driver_ids = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        drivers_to_sync = [{"id": dr_id} for dr_id in topic_driver_ids]

    logger.info(f"Starting 16-day backfill for {len(drivers_to_sync)} drivers...")
    
    # Calculate dates: from 16 days ago up to today
    today = datetime.utcnow()
    dates_to_fetch = [(today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(16)]
    # Reverse so we fetch oldest first (chronological)
    dates_to_fetch.reverse()

    for d in drivers_to_sync:
        driver_id = d.get("id")
        if not driver_id:
            continue
            
        logger.info(f"Syncing history for Driver {driver_id}...")
        events_saved = 0
        
        for date_str in dates_to_fetch:
            try:
                logs = await motive.get_driver_daily_logs(driver_id, date_str)
                for log_item in logs:
                    l = log_item.get("log", log_item)
                    log_events = l.get("events", [])
                    for ev_wrap in log_events:
                        ev = ev_wrap.get("event", ev_wrap)
                        event_id = ev.get("id")
                        event_type = ev.get("type", "unknown")
                        start_time = ev.get("start_time", "")
                        end_time = ev.get("end_time", "")
                        
                        vehicle_info = ev.get("vehicle") or l.get("vehicle")
                        if not vehicle_info and l.get("vehicles"):
                            vehicle_info = l["vehicles"][0].get("vehicle", {})
                        if not vehicle_info:
                            vehicle_info = {}
                        vehicle_id = str(vehicle_info.get("id", ""))
                        
                        if event_id:
                            db.save_driver_event(
                                event_id=str(event_id),
                                driver_id=driver_id,
                                event_type=ev.get("type", "unknown"),
                                start_time=start_time,
                                end_time=end_time,
                                vehicle_id=vehicle_id
                            )
                            events_saved += 1
                            
                # Sleep briefly to avoid rate limiting
                await asyncio.sleep(0.5)
            except Exception as e:
                logger.error(f"Error fetching logs for driver {driver_id} on {date_str}: {e}")
                
        logger.info(f"Saved {events_saved} events for Driver {driver_id}.")
        await asyncio.sleep(2.0)

    logger.info("16-day historical backfill completed!")

if __name__ == "__main__":
    db.init_db()
    asyncio.run(sync_16_days_history())
