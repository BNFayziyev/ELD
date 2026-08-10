import asyncio
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

async def check_locations():
    api_key = os.getenv("MOTIVE_API_KEY")
    base_url = "https://api.keeptruckin.com/v1"
    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response2 = await client.get(f"{base_url}/vehicle_locations", headers=headers, params={"per_page": 5})
        print("vehicle_locations:", response2.text[:200])

        response3 = await client.get(f"{base_url}/locations", headers=headers, params={"per_page": 5})
        print("locations:", response3.text[:200])

if __name__ == "__main__":
    asyncio.run(check_locations())
