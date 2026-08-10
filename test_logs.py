import asyncio
import motive_client
from dotenv import load_dotenv
load_dotenv()

async def main():
    motive = motive_client.MotiveClient()
    logs = await motive.get_logs()
    print(f'Got {len(logs)} logs')
    for l in logs[:5]:
        driver_id = l.get('log', {}).get('driver', {}).get('id')
        events = l.get('log', {}).get('events', [])
        print(f"Driver {driver_id} has {len(events)} events")
        for e in events:
            ev = e.get('event', {})
            print("  Event id:", ev.get('id'), "Start:", ev.get('start_time'), "Type:", ev.get('type'))

if __name__ == "__main__":
    asyncio.run(main())
