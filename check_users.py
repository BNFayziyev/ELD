import asyncio
import os
import httpx
import json
from dotenv import load_dotenv

load_dotenv()

async def check_users():
    api_key = os.getenv("MOTIVE_API_KEY")
    base_url = "https://api.keeptruckin.com/v1"
    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{base_url}/users",
            headers=headers,
            params={
                "role": "driver",
                "per_page": 5,
                "page_no": 1
            }
        )
        data = response.json()
        users = data.get("users", [])
        
        for u in users:
            print(json.dumps(u, indent=2))
            
if __name__ == "__main__":
    asyncio.run(check_users())
