import asyncio
import os
import json
import httpx
from dotenv import load_dotenv

load_dotenv()

async def dump_user():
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
            params={"role": "driver", "per_page": 2}
        )
        data = response.json()
        users = data.get("users", [])
        if users:
            print(json.dumps(users[0], indent=2))

if __name__ == "__main__":
    asyncio.run(dump_user())
