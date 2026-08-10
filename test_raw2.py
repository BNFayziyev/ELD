import asyncio
import json
from dotenv import load_dotenv
load_dotenv()
from motive_client import MotiveClient

async def main():
    m = MotiveClient()
    logs = await m.get_driver_daily_logs(17834260, "2026-07-30")
    for log_item in logs:
        l = log_item.get("log", log_item)
        print("Jul 30 last event:")
        ev = l.get("events", [])[-1].get("event", {})
        print(f"ID: {ev.get('id')}, Start: {ev.get('start_time')}, End: {ev.get('end_time')}")
        
    logs = await m.get_driver_daily_logs(17834260, "2026-07-31")
    for log_item in logs:
        l = log_item.get("log", log_item)
        print("Jul 31 last event:")
        ev = l.get("events", [])[-1].get("event", {})
        print(f"ID: {ev.get('id')}, Start: {ev.get('start_time')}, End: {ev.get('end_time')}")

asyncio.run(main())
