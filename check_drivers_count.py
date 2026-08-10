import asyncio
import os
from motive_client import MotiveClient
from dotenv import load_dotenv

load_dotenv()

async def main():
    motive = MotiveClient()
    drivers = await motive.get_drivers()
    print(f"Total active drivers returned by get_drivers(): {len(drivers)}")
    
    import httpx
    async with httpx.AsyncClient() as client:
        page_no = 1
        all_statuses = {}
        total_users = 0
        while True:
            response = await client.get(
                f"{motive.base_url}/users",
                headers=motive.headers,
                params={"role": "driver", "per_page": 100, "page_no": page_no}
            )
            data = response.json()
            users = data.get("users", [])
            total_users += len(users)
            
            for u in users:
                status = u.get("user", {}).get("status")
                all_statuses[status] = all_statuses.get(status, 0) + 1
                
            pagination = data.get("pagination") or {}
            if page_no * pagination.get("per_page", 100) < pagination.get("total", 0):
                page_no += 1
            else:
                break
                
        print(f"Total drivers fetched: {total_users}")
        print("Driver statuses summary:", all_statuses)

if __name__ == "__main__":
    asyncio.run(main())
