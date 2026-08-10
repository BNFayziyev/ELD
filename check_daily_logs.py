import asyncio
import json
from dotenv import load_dotenv
import motive_client

load_dotenv()

async def main():
    m = motive_client.MotiveClient()
    logs = await m.get_driver_daily_logs(20501640, '2026-08-08')
    if logs:
        print(json.dumps(logs[0], indent=2))
    else:
        print("No logs")

if __name__ == "__main__":
    asyncio.run(main())
