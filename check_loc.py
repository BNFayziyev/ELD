import asyncio, json
from dotenv import load_dotenv
load_dotenv()
from motive_client import MotiveClient

async def main():
    m = MotiveClient()
    locs = await m.get_vehicle_locations()
    print(json.dumps(locs[0] if locs else {}, indent=2))

asyncio.run(main())
