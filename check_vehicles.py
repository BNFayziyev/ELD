import asyncio
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

async def check_vehicles():
    api_key = os.getenv("MOTIVE_API_KEY")
    base_url = "https://api.keeptruckin.com/v1"
    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{base_url}/vehicles",
            headers=headers,
            params={
                "per_page": 5,
                "page_no": 1
            }
        )
        data = response.json()
        print(f"Total vehicles: {data.get('pagination', {}).get('total')}")
        vehicles = data.get("vehicles", [])
        if vehicles:
            print("First vehicle sample:")
            import json
            print(json.dumps(vehicles[0], indent=2))

if __name__ == "__main__":
    asyncio.run(check_vehicles())
