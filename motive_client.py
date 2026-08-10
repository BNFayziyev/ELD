import os
import httpx
from typing import List, Dict, Any

class MotiveClient:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("MOTIVE_API_KEY")
        self.base_url = "https://api.keeptruckin.com/v1"
        self.headers = {
            "x-api-key": self.api_key,
            "Content-Type": "application/json"
        }

    async def get_drivers(self) -> List[Dict[str, Any]]:
        """
        Fetch the list of drivers from Motive. Handles pagination.
        """
        all_drivers = []
        page_no = 1
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            while True:
                response = await client.get(
                    f"{self.base_url}/users",
                    headers=self.headers,
                    params={
                        "role": "driver",
                        "per_page": 100,
                        "page_no": page_no
                    }
                )
                response.raise_for_status()
                data = response.json()
                
                users = data.get("users", [])
                if not users:
                    break
                    
                for u in users:
                    user_data = u.get("user", {})
                    # Add all drivers as requested (including deactivated ones)
                    all_drivers.append(u)
                        
                # Check pagination metadata to see if there are more pages
                pagination = data.get("pagination") or {}
                total = pagination.get("total") or 0
                per_page_returned = pagination.get("per_page") or 100
                
                if page_no * per_page_returned < total:
                    page_no += 1
                else:
                    break
                    
            return all_drivers

    async def get_logs(self, start_time: str = None) -> List[Dict[str, Any]]:
        """
        Fetch recent logs. 
        start_time should be in ISO8601 format (e.g., 2023-10-01T00:00:00Z)
        """
        params = {"per_page": 100}
        if start_time:
            params["start_time"] = start_time
            
        all_logs = []
        page_no = 1
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            while True:
                params["page_no"] = page_no
                
                # Using the logs endpoint to get status changes
                response = await client.get(
                    f"{self.base_url}/logs",
                    headers=self.headers,
                    params=params
                )
                
                if response.status_code != 200:
                    print(f"Failed to fetch logs: {response.text}")
                    break
                    
                data = response.json()
                fetched_logs = data.get("logs", [])
                
                if not fetched_logs:
                    break
                    
                all_logs.extend(fetched_logs)
                
                pagination = data.get("pagination") or {}
                total = pagination.get("total") or 0
                per_page_returned = pagination.get("per_page") or 100
                
                if page_no * per_page_returned < total:
                    page_no += 1
                else:
                    break
                    
            return all_logs
            
    async def get_driver_daily_logs(self, driver_id: int, date_str: str) -> List[Dict[str, Any]]:
        """
        Fetch logs for a specific driver for a given day.
        date_str should be in 'YYYY-MM-DD' format.
        """
        driver_logs = []
        page_no = 1
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            while True:
                params = {
                    "start_date": date_str,
                    "end_date": date_str,
                    "per_page": 100,
                    "page_no": page_no
                }
                # Also pass user_ids[] just in case it works on some API versions
                params["user_ids[]"] = driver_id
                
                response = await client.get(
                    f"{self.base_url}/logs",
                    headers=self.headers,
                    params=params
                )
                if response.status_code != 200:
                    print(f"Failed to fetch daily logs for driver {driver_id}: {response.text}")
                    break
                    
                data = response.json()
                logs = data.get("logs", [])
                
                if not logs:
                    break
                    
                for log_item in logs:
                    l = log_item.get("log", log_item)
                    driver_data = l.get("driver", {})
                    log_driver_id = driver_data.get("id") or l.get("user_id")
                    
                    if str(log_driver_id) == str(driver_id):
                        driver_logs.append(log_item)
                        
                pagination = data.get("pagination") or {}
                total = pagination.get("total") or 0
                per_page = pagination.get("per_page") or 100
                
                if page_no * per_page < total:
                    page_no += 1
                else:
                    break
                    
            return driver_logs

    async def get_driver_locations(self) -> List[Dict[str, Any]]:
        """
        Fetch recent locations/vehicles for drivers (if needed).
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.get(
                f"{self.base_url}/vehicles",
                headers=self.headers
            )
            if response.status_code != 200:
                return []
            return response.json().get("vehicles", [])

    async def get_driver_recent_events(self, driver_id: int, count: int = 10) -> List[Dict[str, Any]]:
        """
        Fetch the most recent events for a driver (up to 'count').
        """
        from datetime import datetime, timedelta
        
        events = []
        # Check up to 3 days back to get enough events
        for i in range(3):
            date_str = (datetime.utcnow() - timedelta(days=i)).strftime("%Y-%m-%d")
            logs = await self.get_driver_daily_logs(driver_id, date_str)
            for log_item in logs:
                l = log_item.get("log", log_item)
                log_events = l.get("events", [])
                for ev_wrap in log_events:
                    ev = ev_wrap.get("event", ev_wrap)
                    events.append(ev)
            
            if len(events) >= count:
                break
                
        # Sort events by start_time descending
        events.sort(key=lambda x: x.get("start_time", ""), reverse=True)
        return events[:count]

    async def get_vehicle_locations(self) -> List[Dict[str, Any]]:
        """
        Fetch all vehicle locations with pagination.
        """
        all_vehicles = []
        page_no = 1
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            while True:
                response = await client.get(
                    f"{self.base_url}/vehicle_locations",
                    headers=self.headers,
                    params={
                        "per_page": 100,
                        "page_no": page_no
                    }
                )
                if response.status_code != 200:
                    print(f"Failed to fetch vehicle locations: {response.text}")
                    break
                    
                data = response.json()
                vehicles = data.get("vehicles", [])
                if not vehicles:
                    break
                    
                for v in vehicles:
                    all_vehicles.append(v)
                    
                pagination = data.get("pagination") or {}
                total = pagination.get("total") or 0
                per_page_returned = pagination.get("per_page") or 100
                
                if page_no * per_page_returned < total:
                    page_no += 1
                else:
                    break
                    
            return all_vehicles

    async def get_vehicle_by_number(self, truck_number: str) -> Dict[str, Any]:
        """
        Find a vehicle by its number (e.g. '0113') by scanning vehicle locations.
        """
        async with httpx.AsyncClient(timeout=60.0) as client:
            page_no = 1
            while True:
                response = await client.get(
                    f"{self.base_url}/vehicle_locations",
                    headers=self.headers,
                    params={
                        "per_page": 100,
                        "page_no": page_no
                    }
                )
                if response.status_code != 200:
                    break
                    
                data = response.json()
                vehicles = data.get("vehicles", [])
                if not vehicles:
                    break
                    
                for v_wrap in vehicles:
                    v = v_wrap.get("vehicle", {})
                    # Clean up spaces
                    if str(v.get("number", "")).strip() == truck_number.strip():
                        return v
                        
                pagination = data.get("pagination") or {}
                if page_no * (pagination.get("per_page") or 100) < (pagination.get("total") or 0):
                    page_no += 1
                else:
                    break
        return None

# Note: The Motive API endpoints and response structures might vary slightly 
# depending on the specific API version you have access to. 
# You may need to adjust the keys (like 'users', 'logs', 'user.id') accordingly.
