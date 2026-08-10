import os
import asyncio
import logging
import pytz
from dotenv import load_dotenv
from datetime import datetime
from aiogram.types import FSInputFile

# Load environment variables FIRST before importing local modules
load_dotenv()

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter

import db
from motive_client import MotiveClient
from scheduler import start_scheduler, sync_all_drivers_current_status
from graph_generator import generate_daily_log_graph, generate_multi_day_hos_graph
from csv_generator import generate_hos_csv
from hos_calculator import HOSCalculator, format_duration
from sync_history import sync_16_days_history

BOT_TOKEN = os.getenv("BOT_TOKEN")
GROUP_CHAT_ID = os.getenv("GROUP_CHAT_ID")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is missing from .env")

# Initialize bot and dispatcher
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer("Hello! I am the ELD Telegram Bot. I will automatically fetch driver logs and post them into specific topics in the group.")

async def safe_edit_text(msg: types.Message, text: str, **kwargs):
    try:
        await msg.edit_text(text, **kwargs)
    except TelegramRetryAfter as e:
        logger.warning(f"Flood limit hit editing message. Sleeping {e.retry_after}s.")
        await asyncio.sleep(e.retry_after + 1)
        try:
            await msg.edit_text(text, **kwargs)
        except Exception as e2:
            logger.error(f"Failed to edit message after sleep: {e2}")
    except Exception as e:
        logger.error(f"Failed to edit message: {e}")

@dp.message(Command("init_group"))
async def cmd_init_group(message: types.Message):
    chat_id = message.chat.id
    is_supergroup = message.chat.type == "supergroup"
    response = f"This Chat ID is: `{chat_id}`\nType: {message.chat.type}\n"
    if not is_supergroup:
        response += "\n⚠️ WARNING: This is not a supergroup! Please convert the group to a supergroup and enable 'Topics' for the bot to work."
    else:
        response += "\n✅ This is a supergroup. Make sure 'Topics' are enabled in the group settings."
    await message.answer(response, parse_mode="Markdown")

@dp.message(Command("log"))
async def cmd_log(message: types.Message):
    if str(message.chat.id) != GROUP_CHAT_ID:
        await message.answer("Please run this command in the configured group chat.")
        return
        
    topic_id = message.message_thread_id
    if not topic_id:
        await message.answer("This command can only be used inside a topic.")
        return
        
    driver_info = db.get_driver_by_topic(topic_id)
    if not driver_info:
        await message.answer("No driver found for this topic. /log is only supported for drivers.")
        return
        
    driver_id = driver_info["driver_id"]
    driver_name = driver_info["driver_name"]
    
    args = message.text.split()
    date_str = args[1] if len(args) > 1 else datetime.now().strftime("%Y-%m-%d")
        
    status_msg = await message.answer(f"⏳ Fetching logs for **{driver_name}** on {date_str}...", parse_mode="Markdown")
    
    motive = MotiveClient()
    logs = await motive.get_driver_daily_logs(driver_id, date_str)
    
    if not logs:
        await safe_edit_text(status_msg, f"❌ No logs found for **{driver_name}** on {date_str} (or they were Off Duty all day).", parse_mode="Markdown")
        return
        
    try:
        image_path = generate_daily_log_graph(driver_name, date_str, logs)
        photo = FSInputFile(image_path)
        await bot.send_photo(
            chat_id=GROUP_CHAT_ID,
            message_thread_id=topic_id,
            photo=photo,
            caption=f"📈 **Driver's Daily Log**\nDriver: {driver_name}\nDate: {date_str}",
            parse_mode="Markdown"
        )
        await status_msg.delete()
        if os.path.exists(image_path):
            os.remove(image_path)
    except Exception as e:
        logger.error(f"Error generating graph: {e}")
        await safe_edit_text(status_msg, "❌ Error generating the graph.")

@dp.message(Command("last_log"))
async def cmd_last_log(message: types.Message):
    if str(message.chat.id) != GROUP_CHAT_ID:
        await message.answer("Please run this command in the configured group chat.")
        return
        
    topic_id = message.message_thread_id
    if not topic_id:
        await message.answer("This command can only be used inside a topic.")
        return
        
    driver_info = db.get_driver_by_topic(topic_id)
    vehicle_info = None
    if not driver_info:
        vehicle_info = db.get_vehicle_by_topic(topic_id)
        if not vehicle_info:
            await message.answer("No driver or vehicle found for this topic.")
            return
            
    name = driver_info["driver_name"] if driver_info else vehicle_info["vehicle_name"]
    
    args = message.text.split()
    count = 10
    if len(args) > 1 and args[1].isdigit():
        count = int(args[1])
        
    status_msg = await message.answer(f"⏳ Fetching the last {count} logs for **{name}**...", parse_mode="Markdown")
    
    if driver_info:
        events = db.get_driver_events(driver_info["driver_id"])
    else:
        events = db.get_vehicle_events(vehicle_info["vehicle_id"])
        
    if not events:
        await safe_edit_text(status_msg, "❌ No logs found.")
        return
        
    recent_events = events[-count:]
    msg_text = f"📋 **Last {len(recent_events)} statuses for {name}:**\n\n"
    for i, ev in enumerate(recent_events, 1):
        status = ev.get("event_type", "Unknown").replace("_", " ").title()
        start_time = ev.get("start_time", "Unknown Time")
        msg_text += f"**{i}.** `{status}` - {start_time}\n"
        
    await safe_edit_text(status_msg, msg_text, parse_mode="Markdown")

@dp.message(Command("track"))
async def cmd_track(message: types.Message):
    if str(message.chat.id) != GROUP_CHAT_ID:
        await message.answer("Please run this command in the configured group chat.")
        return
        
    args = message.text.split()
    if len(args) < 2:
        await message.answer("Please provide a truck number. Example: `/track 0113`", parse_mode="Markdown")
        return
        
    truck_number = args[1]
    status_msg = await message.answer(f"⏳ Locating **Truck {truck_number}**...", parse_mode="Markdown")
    
    motive = MotiveClient()
    vehicle = await motive.get_vehicle_by_number(truck_number)
    
    if not vehicle:
        await safe_edit_text(status_msg, f"❌ **Truck {truck_number}** not found or has no location.", parse_mode="Markdown")
        return
        
    loc = vehicle.get("current_location") or {}
    if not loc:
        await safe_edit_text(status_msg, f"❌ **Truck {truck_number}** found, but location is currently unavailable.", parse_mode="Markdown")
        return
        
    desc = loc.get("description", "Unknown Location")
    lat = loc.get("lat")
    lon = loc.get("lon")
    loc_type = loc.get("type", "unknown").replace("_", " ").title()
    speed = loc.get("speed")
    speed_str = f"{speed} mph" if speed is not None else "N/A"
    fuel = loc.get("fuel_primary_remaining_percentage")
    fuel_str = f"{fuel}%" if fuel is not None else "N/A"
    located_at = loc.get("located_at", "Unknown")
    
    maps_url = f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"
    
    msg_text = (
        f"🚛 **Truck {truck_number} Current Status**\n\n"
        f"📍 **Location:** `{desc}`\n"
        f"🚦 **Status:** `{loc_type}`\n"
        f"⏱ **Speed:** {speed_str}\n"
        f"⛽ **Fuel:** {fuel_str}\n"
        f"🕒 **Time (UTC):** {located_at}\n\n"
        f"🗺 [View on Google Maps]({maps_url})"
    )
    
    await safe_edit_text(status_msg, msg_text, parse_mode="Markdown", disable_web_page_preview=False)

@dp.message(Command("hos"))
async def cmd_hos(message: types.Message):
    if str(message.chat.id) != GROUP_CHAT_ID:
        await message.answer("Please run this command in the configured group chat.")
        return
        
    topic_id = message.message_thread_id
    if not topic_id:
        await message.answer("This command can only be used inside a topic.")
        return
        
    driver_info = db.get_driver_by_topic(topic_id)
    vehicle_info = None
    if not driver_info:
        vehicle_info = db.get_vehicle_by_topic(topic_id)
        if not vehicle_info:
            await message.answer("No driver or vehicle found for this topic.")
            return
            
    name = driver_info["driver_name"] if driver_info else vehicle_info["vehicle_name"]
    
    status_msg = await message.answer(f"⏳ Calculating HOS and generating graph for **{name}**...", parse_mode="Markdown")
    
    if driver_info:
        events = db.get_driver_events(driver_info["driver_id"])
    else:
        events = db.get_vehicle_events(vehicle_info["vehicle_id"])
        
    if not events:
        await safe_edit_text(status_msg, f"❌ No HOS logs found for **{name}** in the database.", parse_mode="Markdown")
        return
        
    calc = HOSCalculator()
    res = calc.calculate(events)
    
    # Generate CSV
    csv_file = generate_hos_csv(name, events, filename=f"logs_{name.replace(' ', '_')}.csv")
    
    # Generate Graph
    current_time = datetime.now(pytz.UTC)
    graph_file = generate_multi_day_hos_graph(
        name, res['parsed_events'], res['last_restart_end'], current_time, res, output_filename=f"graph_{name.replace(' ', '_')}.png"
    )
    
    msg_text = (
        f"⏱ **HOS Status for {name}**\n\n"
        f"🟢 **11-Hour Drive:** `{format_duration(res['drive_left'])}`\n"
        f"🟡 **14-Hour Shift:** `{format_duration(res['shift_left'])}`\n"
        f"🔴 **70-Hour Cycle:** `{format_duration(res['cycle_left'])}`\n"
        f"☕ **30-Min Break:** `{format_duration(res['break_left'])}`\n\n"
        f"*(Cycle time used: {format_duration(res['cycle_used'])})*"
    )
    
    try:
        photo = FSInputFile(graph_file)
        doc = FSInputFile(csv_file)
        
        await bot.send_photo(
            chat_id=GROUP_CHAT_ID,
            message_thread_id=topic_id,
            photo=photo,
            caption=msg_text,
            parse_mode="Markdown"
        )
        
        await bot.send_document(
            chat_id=GROUP_CHAT_ID,
            message_thread_id=topic_id,
            document=doc
        )
        
        await status_msg.delete()
    except Exception as e:
        logger.error(f"Error sending files: {e}")
        await safe_edit_text(status_msg, "❌ Error generating files. The bot might be rate limited.")
    finally:
        if os.path.exists(csv_file): os.remove(csv_file)
        if os.path.exists(graph_file): os.remove(graph_file)

async def main():
    db.init_db()
    if GROUP_CHAT_ID:
        retry_msg = True
        while retry_msg:
            try:
                await bot.send_message(
                    chat_id=GROUP_CHAT_ID,
                    text="🤖 **Bot started and initializing data...**",
                    parse_mode="Markdown"
                )
                retry_msg = False
            except TelegramRetryAfter as e:
                logger.warning(f"Flood limit hit on startup message. Sleeping {e.retry_after}s.")
                await asyncio.sleep(e.retry_after + 1)
            except Exception as e:
                logger.error(f"Failed to send startup message: {e}")
                retry_msg = False

    logger.info("Running initial sync for all drivers...")
    await sync_all_drivers_current_status(bot)
    logger.info("Initial sync completed.")
    
    logger.info("Syncing 16 days history on startup...")
    await sync_16_days_history()
    logger.info("16 days history sync completed.")
    
    scheduler = await start_scheduler(bot)
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
