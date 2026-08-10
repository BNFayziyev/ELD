import asyncio
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

async def check_api():
    api_key = os.getenv("MOTIVE_API_KEY")
    base_url = "https://api.keeptruckin.com/v1"
    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }
    
    # We know driver 17834260 is active
    driver_id = 17834260
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        # Try a few guessed endpoints for HOS clocks
        endpoints = [
            f"{base_url}/users/{driver_id}/hos_clocks",
            f"{base_url}/users/{driver_id}/clocks",
            f"{base_url}/hos_clocks?user_ids[]={driver_id}",
            f"{base_url}/clocks?user_ids[]={driver_id}"
        ]
        
        for ep in endpoints:
            response = await client.get(ep, headers=headers)
            print(f"GET {ep} - Status: {response.status_code}")
            if response.status_code == 200:
                print("Data:", response.text[:500])

if __name__ == "__main__":
    asyncio.run(check_api())
