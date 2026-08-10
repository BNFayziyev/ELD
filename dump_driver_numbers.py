import asyncio
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

async def dump_numbers():
    api_key = os.getenv("MOTIVE_API_KEY")
    base_url = "https://api.keeptruckin.com/v1"
    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{base_url}/users",
            headers=headers,
            params={"role": "driver", "per_page": 100}
        )
        users = response.json().get("users", [])
        
        has_company_id = 0
        for u in users:
            ud = u.get("user", {})
            company_id = ud.get("driver_company_id")
            if company_id:
                has_company_id += 1
                print(f"Driver: {ud.get('first_name')} {ud.get('last_name')}, driver_company_id: {company_id}")
        
        print(f"Found {has_company_id} users with driver_company_id out of {len(users)} in page 1.")

if __name__ == "__main__":
    asyncio.run(dump_numbers())
