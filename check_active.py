import asyncio
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

async def check_users():
    api_key = os.getenv("MOTIVE_API_KEY")
    base_url = "https://api.keeptruckin.com/v1"
    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }
    
    active_count = 0
    deactivated_count = 0
    page_no = 1
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        while True:
            response = await client.get(
                f"{base_url}/users",
                headers=headers,
                params={
                    "role": "driver",
                    "per_page": 100,
                    "page_no": page_no
                }
            )
            data = response.json()
            users = data.get("users", [])
            if not users:
                break
                
            for u in users:
                status = u.get("user", {}).get("status")
                if status == "active":
                    active_count += 1
                else:
                    deactivated_count += 1
                    
            pagination = data.get("pagination", {})
            if page_no * 100 < pagination.get("total", 0):
                page_no += 1
            else:
                break
                
    print(f"Active drivers: {active_count}")
    print(f"Deactivated drivers: {deactivated_count}")

if __name__ == "__main__":
    asyncio.run(check_users())
