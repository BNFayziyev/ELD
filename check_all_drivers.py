import asyncio
from dotenv import load_dotenv
load_dotenv()
from motive_client import MotiveClient

async def main():
    m = MotiveClient()
    drivers = await m.get_drivers()
    print(f"Total drivers fetched: {len(drivers)}")
    active_count = 0
    for d in drivers:
        user = d.get('user', {})
        status = user.get('status')
        if status == 'active': active_count += 1
        # Check specific names
        name = f"{user.get('first_name')} {user.get('last_name')}".upper()
        if "RORDEN" in name or "ALEC" in name or "TORRES" in name:
            print(f"ID: {user.get('id')}, Name: {name}, Status: {status}")
    print(f"Total active drivers: {active_count}")

asyncio.run(main())
