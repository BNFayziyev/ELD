import asyncio
import os
from dotenv import load_dotenv
from motive_client import MotiveClient

load_dotenv()

async def main():
    motive = MotiveClient()
    v = await motive.get_vehicle_by_number("0113")
    if v:
        print("Found:", v.get("number"))
        print(v.get("current_location", {}).get("description"))
    else:
        print("Not found")

if __name__ == "__main__":
    asyncio.run(main())
