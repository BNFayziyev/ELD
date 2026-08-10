
import asyncio
import os
from dotenv import load_dotenv
import httpx

load_dotenv()

async def test_motive():
    api_key = os.getenv("MOTIVE_API_KEY")
    if not api_key:
        print("NO API KEY")
        return
        
    base_url = "https://api.keeptruckin.com/v1"
    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }
    
    print("Fetching users from Motive API...")
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{base_url}/users",
            headers=headers,
            params={
                "role": "driver",
                "per_page": 5, # Just get a few to see the structure
            }
        )
        print("Status:", response.status_code)
        if response.status_code == 200:
            data = response.json()
            users = data.get("users", [])
            print(f"Returned {len(users)} users in this page.")
            pagination = data.get("pagination", {})
            print("Pagination details:", pagination)
            for u in users:
                user_data = u.get("user", {})
                name = user_data.get("first_name", "") + " " + user_data.get("last_name", "")
                status = user_data.get("status", "NOT_FOUND")
                print(f"Driver: {name} | Status: {status}")
        else:
            print("Response text:", response.text)

if __name__ == "__main__":
    asyncio.run(test_motive())
