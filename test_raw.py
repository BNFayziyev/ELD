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
        print(f"Log for {l.get('start_time')}")
        for ev_wrap in l.get("events", []):
            ev = ev_wrap.get("event", ev_wrap)
            print(f"  Event: {ev.get('type')}, Start: {ev.get('start_time')}, End: {ev.get('end_time')}")

    print("\n--- Jul 31 ---")
    logs = await m.get_driver_daily_logs(17834260, "2026-07-31")
    for log_item in logs:
        l = log_item.get("log", log_item)
        print(f"Log for {l.get('start_time')}")
        for ev_wrap in l.get("events", []):
            ev = ev_wrap.get("event", ev_wrap)
            print(f"  Event: {ev.get('type')}, Start: {ev.get('start_time')}, End: {ev.get('end_time')}")

asyncio.run(main())
