import asyncio, json
from dotenv import load_dotenv
load_dotenv()
from motive_client import MotiveClient

async def main():
    m = MotiveClient()
    drivers = await m.get_drivers()
    found = []
    for d in drivers:
        user = d.get('user', {})
        fname = user.get('first_name', '').upper()
        lname = user.get('last_name', '').upper()
        if 'GEORGE' in fname or 'LECOLBY' in fname or 'NICHOLSON' in fname or 'ROBINSON' in fname:
            found.append({
                'id': user.get('id'),
                'name': fname + ' ' + lname,
                'status': user.get('status')
            })
    print(json.dumps(found, indent=2))

asyncio.run(main())
