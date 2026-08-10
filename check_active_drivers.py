import asyncio
from dotenv import load_dotenv
import motive_client

load_dotenv()

async def main():
    m = motive_client.MotiveClient()
    drivers = await m.get_drivers()
    print(f"Total drivers fetched: {len(drivers)}")
    
    active_drivers = []
    for d in drivers:
        user = d.get('user', {})
        if user.get('status') == 'active':
            active_drivers.append(f"{user.get('first_name')} {user.get('last_name')}")
            
    print(f"Active drivers ({len(active_drivers)}):")
    for name in active_drivers:
        print(name)

if __name__ == "__main__":
    asyncio.run(main())
