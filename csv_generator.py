import csv
import os
from datetime import datetime
import pytz

def generate_hos_csv(driver_name: str, events: list, filename="hos_logs.csv") -> str:
    """
    Generates a CSV file containing the log events.
    """
    # Filter and sort events (just in case)
    valid_events = []
    for ev in events:
        if ev.get('event_type') not in ['driving', 'on_duty', 'off_duty', 'sleeper', 'personal_conveyance', 'yard_move']:
            continue
        valid_events.append(ev)
        
    # Assuming start_time is UTC, we can convert it to Central Time for easier reading, or keep it UTC.
    ct_tz = pytz.timezone("US/Central")
    
    with open(filename, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Name", "Status", "Start Time (UTC)", "End Time (UTC)", "Start Time (CT)", "Duration (mins)", "Vehicle ID"])
        
        for ev in valid_events:
            status = ev.get('event_type', '').replace('_', ' ').title()
            start_utc = ev.get('start_time', '')
            end_utc = ev.get('end_time', '')
            
            try:
                dt_st = datetime.strptime(start_utc.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
                st_ct = dt_st.astimezone(ct_tz).strftime("%Y-%m-%d %H:%M:%S")
                
                if end_utc:
                    dt_en = datetime.strptime(end_utc.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
                else:
                    dt_en = datetime.now(pytz.UTC)
                
                dur_mins = round((dt_en - dt_st).total_seconds() / 60, 1)
            except Exception:
                st_ct = "Unknown"
                dur_mins = 0
                
            writer.writerow([
                driver_name,
                status,
                start_utc,
                end_utc,
                st_ct,
                dur_mins,
                ev.get('vehicle_id', '')
            ])
            
    return filename
