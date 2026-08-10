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
        # Try fetching vehicles again to see if they have location data directly
        response = await client.get(
            f"{base_url}/vehicles",
            headers=headers,
            params={"per_page": 5}
        )
        data = response.json()
        print("Vehicle keys:", list(data.get("vehicles", [{}])[0].get("vehicle", {}).keys()))
        
        # Try fetching a specific endpoint for locations if it exists
        response2 = await client.get(
            f"{base_url}/vehicle_locations",
            headers=headers,
            params={"per_page": 5}
        )
        if response2.status_code == 200:
            print("vehicle_locations found!")
            print(response2.json().get("vehicle_locations", [])[0])
        else:
            print("vehicle_locations failed:", response2.status_code)

        # Try locations
        response3 = await client.get(
            f"{base_url}/locations",
            headers=headers,
            params={"per_page": 5}
        )
        if response3.status_code == 200:
            print("locations found!")
            locs = response3.json().get("locations", [])
            if locs:
                print(locs[0])
        else:
            print("locations failed:", response3.status_code)

if __name__ == "__main__":
    asyncio.run(check_locations())
