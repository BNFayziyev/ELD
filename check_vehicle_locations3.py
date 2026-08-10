import asyncio
import os
import httpx
from dotenv import load_dotenv
import json

load_dotenv()

async def check_locations():
    api_key = os.getenv("MOTIVE_API_KEY")
    base_url = "https://api.keeptruckin.com/v1"
    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        page_no = 1
        found = 0
        while True:
            response2 = await client.get(f"{base_url}/vehicle_locations", headers=headers, params={"per_page": 100, "page_no": page_no})
            data = response2.json()
            vehicles = data.get("vehicles", [])
            if not vehicles:
                break
                
            for v_wrapper in vehicles:
                v = v_wrapper.get("vehicle", {})
                if v.get("current_location") is not None:
                    print(json.dumps(v, indent=2))
                    found += 1
                    if found >= 2:
                        return
                        
            pagination = data.get("pagination", {})
            if page_no * 100 < pagination.get("total", 0):
                page_no += 1
            else:
                break

if __name__ == "__main__":
    asyncio.run(check_locations())
