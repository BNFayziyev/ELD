import asyncio
import json
from dotenv import load_dotenv
load_dotenv()
from motive_client import MotiveClient
import httpx

async def main():
    m = MotiveClient()
    async with httpx.AsyncClient(timeout=60.0) as client:
        params = {
            "start_date": "2026-07-01",
            "end_date": "2026-08-04",
            "per_page": 100,
            "page_no": 1
        }
        response = await client.get(
            f"{m.base_url}/logs",
            headers=m.headers,
            params=params
        )
        data = response.json()
        logs = data.get("logs", [])
        
        drivers = set()
        vehicles = set()
        for log_item in logs:
            l = log_item.get("log", log_item)
            drivers.add(l.get("driver", {}).get("id"))
            if l.get("vehicles"):
                vehicles.add(l["vehicles"][0].get("vehicle", {}).get("number"))
        print("Drivers:", drivers)
        print("Vehicles:", vehicles)

asyncio.run(main())
