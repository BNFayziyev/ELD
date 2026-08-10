import asyncio
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

async def get_drivers():
    api_key = os.getenv("MOTIVE_API_KEY")
    base_url = "https://api.keeptruckin.com/v1"
    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }

    all_drivers = []
    page_no = 1
    
    async with httpx.AsyncClient() as client:
        while True:
            print(f"Fetching page {page_no}...")
            response = await client.get(
                f"{base_url}/users",
                headers=headers,
                params={
                    "role": "driver",
                    "per_page": 100,
                    "page_no": page_no
                }
            )
            response.raise_for_status()
            data = response.json()
            
            users = data.get("users", [])
            print(f"Got {len(users)} users on page {page_no}")
            if not users:
                break
                
            for u in users:
                user_data = u.get("user") or {}
                if user_data.get("status") != "deactivated":
                    all_drivers.append(u)
                    
            pagination = data.get("pagination") or {}
            total = pagination.get("total") or 0
            per_page_returned = pagination.get("per_page") or 100
            
            print(f"Total: {total}, Per Page: {per_page_returned}")
            
            if page_no * per_page_returned < total:
                page_no += 1
            else:
                break
                
        return all_drivers

if __name__ == "__main__":
    try:
        drivers = asyncio.run(get_drivers())
        print(f"Successfully fetched {len(drivers)} active drivers.")
    except Exception as e:
        import traceback
        traceback.print_exc()
