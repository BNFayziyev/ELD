import os
import json
import asyncio
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter

import db
from motive_client import MotiveClient
import pytz
from datetime import datetime, timedelta

def convert_utc_to_ct(utc_str):
    if not utc_str:
        return "Unknown"
    try:
        # e.g. "2026-08-03T19:52:08Z"
        dt = datetime.strptime(utc_str.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
        ct_tz = pytz.timezone("US/Central")
        return dt.astimezone(ct_tz).strftime("%Y-%m-%d %I:%M %p (CT)")
    except Exception:
        return utc_str

logger = logging.getLogger(__name__)

GROUP_CHAT_ID = os.getenv("GROUP_CHAT_ID")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL_SECONDS", "10"))

async def fetch_and_post_logs(bot: Bot):
    """
    Task that runs periodically to fetch logs from Motive and post them to Telegram topics.
    """
    if not GROUP_CHAT_ID:
        logger.warning("GROUP_CHAT_ID is not configured properly in .env. Skipping sync.")
        return

    motive = MotiveClient()
    
    # 1. We no longer fetch all drivers here. It's too slow and prone to timeouts.
    # We will extract the driver's name directly from the log data or the database.

    # 2. Fetch recent logs from the last 3 days
    start_time_str = (datetime.utcnow() - timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        logs = await motive.get_logs(start_time=start_time_str)
    except Exception as e:
        logger.error(f"Failed to fetch logs: {e}")
        return

    # Process oldest logs first
    for log_entry in reversed(logs):
        log = log_entry.get("log", {})
        
        driver_info = log.get("driver", {})
        driver_id = driver_info.get("id") or log.get("user_id")
        if not driver_id:
            continue

        events = log.get("events", [])
        if not events:
            continue
            
        latest_event = events[-1].get("event", events[-1])
        latest_event_id = str(latest_event.get("id"))
        
        # Check if we already saw this exact latest event
        is_new_event = not db.event_exists(latest_event_id)

        # Save all events to DB to maintain continuous history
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
        
        # Simple deduplication based on latest event ID
        if not is_new_event:
            continue # Already processed this log's latest state
            
        topic_info = db.get_topic_info_for_driver(driver_id)
        
        # Determine driver name from log payload
        first_name = driver_info.get("first_name", "")
        last_name = driver_info.get("last_name", "")
        company_id = driver_info.get("driver_company_id")
        driver_num = company_id if company_id else str(driver_id)
        
        if first_name or last_name:
            driver_name = f"{driver_num} - {first_name} {last_name}".strip()
        elif topic_info:
            driver_name = topic_info["driver_name"]
        else:
            driver_name = f"Driver {driver_id}"
        
        if not topic_info:
            retry_topic = True
            while retry_topic:
                try:
                    topic = await bot.create_forum_topic(chat_id=GROUP_CHAT_ID, name=driver_name)
                    topic_id = topic.message_thread_id
                    db.save_topic_for_driver(driver_id, driver_name, topic_id)
                    logger.info(f"Created new topic for {driver_name}: {topic_id}")
                    retry_topic = False
                    await asyncio.sleep(3)
                except TelegramRetryAfter as e:
                    logger.warning(f"Flood limit hit (create topic). Sleeping {e.retry_after}s.")
                    await asyncio.sleep(e.retry_after + 1)
                except TelegramBadRequest as e:
                    logger.error(f"Could not create topic for {driver_name}: {e}")
                    retry_topic = False
            
            if not topic_id:
                continue
        else:
            topic_id = topic_info["topic_id"]
            old_name = topic_info["driver_name"]
            # Rename if necessary
            if old_name != driver_name:
                retry_edit = True
                while retry_edit:
                    try:
                        await bot.edit_forum_topic(chat_id=GROUP_CHAT_ID, message_thread_id=topic_id, name=driver_name)
                        db.save_topic_for_driver(driver_id, driver_name, topic_id)
                        logger.info(f"Renamed topic for driver {driver_id} from '{old_name}' to '{driver_name}'")
                        retry_edit = False
                        await asyncio.sleep(1) # Small delay to avoid flooding
                    except TelegramRetryAfter as e:
                        logger.warning(f"Flood limit hit (rename). Sleeping {e.retry_after}s.")
                        await asyncio.sleep(e.retry_after + 1)
                    except TelegramBadRequest as e:
                        logger.error(f"Could not rename topic for {driver_name}: {e}")
                        retry_edit = False

        # Format the message
        raw_status = latest_event.get("type", "unknown")
        status_translations = {
            "driving": "🟢 Driving",
            "on_duty": "🟡 On Duty",
            "off_duty": "⚪ Off Duty",
            "sleeper": "🛌 Sleeper",
            "personal_conveyance": "🔵 Personal Conveyance",
            "yard_move": "🟣 Yard Move"
        }
        status_text = status_translations.get(raw_status, raw_status.replace("_", " ").title())
        
        start_time = latest_event.get("start_time", "Unknown Time")
        time_str = convert_utc_to_ct(start_time)
        
        vehicle_info = log.get("vehicle")
        if not vehicle_info and log.get("vehicles"):
            vehicle_info = log["vehicles"][0].get("vehicle", {})
        if not vehicle_info:
            vehicle_info = {}
        vehicle_id = vehicle_info.get("number") or vehicle_info.get("id", "Unknown")
        
        message_text = (
            f"👤 **{driver_name} Status Changed**\n\n"
            f"🚦 **Status:** `{status_text}`\n"
            f"🚛 **Truck:** `{vehicle_id}`\n"
            f"🕒 **Time:** {time_str}"
        )

        retry_msg = True
        while retry_msg:
            try:
                await bot.send_message(
                    chat_id=GROUP_CHAT_ID,
                    message_thread_id=topic_id,
                    text=message_text,
                    parse_mode="Markdown"
                )
                retry_msg = False
                await asyncio.sleep(1)
            except TelegramRetryAfter as e:
                logger.warning(f"Flood limit hit (send message). Sleeping {e.retry_after}s.")
                await asyncio.sleep(e.retry_after + 1)
            except Exception as e:
                logger.error(f"Failed to send message to topic {topic_id} for driver {driver_name}: {e}")
                retry_msg = False

async def fetch_and_post_vehicles(bot: Bot):
    """
    Task that runs periodically to fetch vehicle locations from Motive and post updates to Telegram topics.
    """
    if not GROUP_CHAT_ID:
        return
        
    motive = MotiveClient()
    try:
        vehicles = await motive.get_vehicle_locations()
    except Exception as e:
        logger.error(f"Failed to fetch vehicles: {e}")
        return
        
    for v_wrap in vehicles:
        v = v_wrap.get("vehicle", {})
        vehicle_id = v.get("id")
        vehicle_number = str(v.get("number", "")).strip() or str(vehicle_id)
        make = v.get("make", "")
        model = v.get("model", "")
        
        current_loc = v.get("current_location")
        if not current_loc:
            continue
            
        loc_id = str(current_loc.get("id", ""))
        desc = current_loc.get("description", "Unknown Location")
        loc_type = current_loc.get("type", "unknown")
        located_at = current_loc.get("located_at", "")
        
        # Check against DB state
        state = db.get_vehicle_state(vehicle_id)
        
        should_post = False
        if not state:
            should_post = True
        else:
            # Post if description (city) changed, or type (moving/stopped) changed
            if state["last_description"] != desc or state["last_type"] != loc_type:
                should_post = True
                
        if not should_post:
            continue
            
        vehicle_name = f"Trak {vehicle_number} - {make} {model}".strip()
        topic_info = db.get_topic_info_for_vehicle(vehicle_id)
        topic_id = None
        
        if not topic_info:
            retry_topic = True
            while retry_topic:
                try:
                    topic = await bot.create_forum_topic(chat_id=GROUP_CHAT_ID, name=vehicle_name)
                    topic_id = topic.message_thread_id
                    db.save_topic_for_vehicle(vehicle_id, vehicle_name, topic_id)
                    logger.info(f"Created new topic for {vehicle_name}: {topic_id}")
                    retry_topic = False
                    await asyncio.sleep(3)
                except TelegramRetryAfter as e:
                    logger.warning(f"Flood limit hit (create vehicle topic). Sleeping {e.retry_after}s.")
                    await asyncio.sleep(e.retry_after + 1)
                except TelegramBadRequest as e:
                    logger.error(f"Could not create topic for {vehicle_name}: {e}")
                    retry_topic = False
                    
            if not topic_id:
                continue
        else:
            topic_id = topic_info["topic_id"]
            
        speed = current_loc.get("speed")
        speed_str = f"{speed} mph" if speed is not None else "N/A"
        
        raw_loc_type = loc_type.lower()
        if raw_loc_type == "breadcrumb":
            loc_type_str = "Moving"
        elif raw_loc_type == "gps_stopped":
            loc_type_str = "Stopped"
        else:
            loc_type_str = loc_type.replace('_', ' ').title()
            
        time_str = convert_utc_to_ct(located_at)
        maps_url = ""
        if current_loc.get("lat") and current_loc.get("lon"):
            maps_url = f"\n🗺 [View on Google Maps](https://www.google.com/maps/search/?api=1&query={current_loc.get('lat')},{current_loc.get('lon')})"
        
        message_text = (
            f"🚛 **{vehicle_name} Status Changed**\n\n"
            f"📍 **Location:** `{desc}`\n"
            f"🚦 **Status:** `{loc_type_str}`\n"
            f"⏱ **Speed:** {speed_str}\n"
            f"🕒 **Time:** {time_str}{maps_url}"
        )
        
        retry_msg = True
        while retry_msg:
            try:
                await bot.send_message(
                    chat_id=GROUP_CHAT_ID,
                    message_thread_id=topic_id,
                    text=message_text,
                    parse_mode="Markdown"
                )
                db.save_vehicle_state(vehicle_id, loc_id, desc, loc_type, located_at)
                retry_msg = False
                await asyncio.sleep(1)
            except TelegramRetryAfter as e:
                logger.warning(f"Flood limit hit (send vehicle msg). Sleeping {e.retry_after}s.")
                await asyncio.sleep(e.retry_after + 1)
            except Exception as e:
                logger.error(f"Failed to send msg to topic {topic_id} for {vehicle_name}: {e}")
                retry_msg = False

async def sync_all_drivers_current_status(bot: Bot):
    """
    Runs once on startup to fetch all drivers, create their topics if missing,
    and post their current status.
    """
    if not GROUP_CHAT_ID:
        logger.warning("GROUP_CHAT_ID is not configured. Skipping initial sync.")
        return

    motive = MotiveClient()
    
    try:
        drivers = await motive.get_drivers()
        logger.info(f"Fetched {len(drivers)} drivers for initial sync.")
    except Exception as e:
        logger.error(f"Failed to fetch drivers for initial sync: {e}", exc_info=True)
        return

    for user_data in drivers:
        user = user_data.get("user", {})
        driver_id = user.get("id")
        if not driver_id:
            continue
            
        first_name = user.get("first_name", "")
        last_name = user.get("last_name", "")
        company_id = user.get("driver_company_id")
        driver_num = company_id if company_id else str(driver_id)
        driver_name = f"{driver_num} - {first_name} {last_name}".strip() or f"Driver {driver_id}"
        
        # Check topic
        topic_info = db.get_topic_info_for_driver(driver_id)
        topic_id = None
        is_active = 1 if user.get("status") == "active" else 0

        if not topic_info or not topic_info.get("topic_id"):
            if not is_active:
                continue
                
            retry_topic = True
            while retry_topic:
                try:
                    topic = await bot.create_forum_topic(chat_id=GROUP_CHAT_ID, name=driver_name)
                    topic_id = topic.message_thread_id
                    db.save_topic_for_driver(driver_id, driver_name, topic_id, is_active)
                    logger.info(f"Created initial topic for {driver_name}: {topic_id}")
                    retry_topic = False
                    await asyncio.sleep(3) # Give Telegram a breather after topic creation
                except TelegramRetryAfter as e:
                    logger.warning(f"Flood limit hit (topic). Sleeping {e.retry_after}s.")
                    await asyncio.sleep(e.retry_after + 1)
                except TelegramBadRequest as e:
                    logger.error(f"Could not create topic for {driver_name}: {e}")
                    retry_topic = False
            
            if not topic_id:
                continue
        else:
            topic_id = topic_info["topic_id"]
            old_name = topic_info["driver_name"]
            
            # Update active status in db
            db.save_topic_for_driver(driver_id, driver_name, topic_id, is_active)
            
            # Rename if necessary during sync
            if old_name != driver_name and topic_id:
                retry_edit = True
                while retry_edit:
                    try:
                        await bot.edit_forum_topic(chat_id=GROUP_CHAT_ID, message_thread_id=topic_id, name=driver_name)
                        db.save_topic_for_driver(driver_id, driver_name, topic_id)
                        logger.info(f"Renamed topic for driver {driver_id} during sync to '{driver_name}'")
                        retry_edit = False
                        await asyncio.sleep(1) # Small delay to avoid flooding
                    except TelegramRetryAfter as e:
                        logger.warning(f"Flood limit hit (rename sync). Sleeping {e.retry_after}s.")
                        await asyncio.sleep(e.retry_after + 1)
                    except TelegramBadRequest as e:
                        logger.error(f"Could not rename topic for {driver_name} during sync: {e}")
                        retry_edit = False

async def start_scheduler(bot: Bot) -> AsyncIOScheduler:
    """
    Start the apscheduler.
    """
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        fetch_and_post_logs, 
        'interval', 
        seconds=POLL_INTERVAL, 
        args=[bot],
        id="sync_motive_logs"
    )
    scheduler.add_job(
        fetch_and_post_vehicles, 
        'interval', 
        seconds=POLL_INTERVAL, 
        args=[bot],
        id="sync_motive_vehicles"
    )
    scheduler.start()
    logger.info(f"Scheduler started. Polling every {POLL_INTERVAL} seconds.")
    return scheduler
