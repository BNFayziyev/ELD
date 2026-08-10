import asyncio
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

async def check_logs():
    api_key = os.getenv("MOTIVE_API_KEY")
    base_url = "https://api.keeptruckin.com/v1"
    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            f"{base_url}/logs",
            headers=headers
        )
        data = response.json()
        logs = data.get("logs", [])
        print(f"Total logs returned: {len(logs)}")
        
        drivers_seen = set()
        for log_item in logs:
            l = log_item.get("log", log_item)
            driver = l.get("driver", {})
            driver_id = driver.get("id") or l.get("user_id")
            drivers_seen.add(driver_id)
            
        print(f"Total unique drivers in these logs: {len(drivers_seen)}")
        if drivers_seen:
            print(f"Driver IDs: {drivers_seen}")

if __name__ == "__main__":
    asyncio.run(check_logs())
