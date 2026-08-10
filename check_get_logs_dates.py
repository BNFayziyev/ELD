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
            headers=headers,
            params={
                "start_date": "2026-08-01",
                "end_date": "2026-08-03",
                "per_page": 100
            }
        )
        data = response.json()
        print(f"Pagination data (Aug 1-3): {data.get('pagination')}")

if __name__ == "__main__":
    asyncio.run(check_logs())
