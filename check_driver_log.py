import asyncio
import os
import json
from motive_client import MotiveClient
from dotenv import load_dotenv

load_dotenv()

async def main():
    motive = MotiveClient()
    driver_id = 17834260
    date_str = "2026-08-02"
    logs = await motive.get_driver_daily_logs(driver_id, date_str)
    print(json.dumps(logs, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
