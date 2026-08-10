from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
import datetime
import hos_calculator

app = FastAPI(title="ELD API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # For development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = 'bot_database.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.get("/api/drivers")
def get_drivers():
    conn = get_db()
    cursor = conn.cursor()
    # Fetch active drivers
    cursor.execute("SELECT motive_driver_id, driver_name FROM driver_topics WHERE is_active=1")
    drivers = cursor.fetchall()
    
    result = []
    for d in drivers:
        driver_id = str(d['motive_driver_id'])
        
        cursor.execute(
            """
            SELECT event_type, start_time, end_time, vehicle_id 
            FROM driver_events 
            WHERE driver_id = ? 
            ORDER BY start_time ASC
            """,
            (driver_id,)
        )
        events = cursor.fetchall()
        logs_data = [{'event_type': e['event_type'], 'start_time': e['start_time'], 'end_time': e['end_time']} for e in events]
        
        status_summary = {}
        last_log = None
        location = "Unknown"
        
        if logs_data:
            calc = hos_calculator.HOSCalculator()
            status_summary = calc.calculate(logs_data)
            last_log = {'type': logs_data[-1]['event_type']}
            
            # Find the last vehicle_id to get location
            last_event = events[-1]
            last_vehicle_id = last_event['vehicle_id']
            if last_vehicle_id:
                cursor.execute("SELECT last_description FROM vehicle_state WHERE vehicle_id = ?", (last_vehicle_id,))
                veh = cursor.fetchone()
                if veh and veh['last_description']:
                    location = veh['last_description']
            
        result.append({
            "id": driver_id,
            "name": d['driver_name'],
            "status_summary": status_summary,
            "last_log": last_log,
            "location": location
        })
        
    conn.close()
    return result

@app.get("/api/vehicles")
def get_vehicles():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT v.vehicle_id, v.vehicle_name, s.last_location_id, s.last_description, s.last_type, s.last_located_at
        FROM vehicle_topics v
        LEFT JOIN vehicle_state s ON v.vehicle_id = s.vehicle_id
    """)
    vehicles = cursor.fetchall()
    
    result = []
    for v in vehicles:
        result.append(dict(v))
        
    conn.close()
    return result

@app.get("/api/logs/{driver_id}")
def get_driver_logs(driver_id: str):
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT DISTINCT event_type, start_time, end_time, vehicle_id FROM driver_events WHERE driver_id=? ORDER BY start_time ASC",
        (driver_id,)
    )
    events = cursor.fetchall()
    conn.close()
    
    return [dict(e) for e in events]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
