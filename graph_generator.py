import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timedelta
import pytz

def generate_daily_log_graph(driver_name: str, date_str: str, logs: list, output_filename="temp_log.png"):
    """
    Generate a driver's daily log graph based on HOS statuses.
    logs should be a list of dicts: {"start_time": "ISO_STRING", "current_duty_status": "status"}
    """
    # Mapping Motive statuses to Y-axis values
    # Off Duty = 4, Sleeper = 3, Driving = 2, On Duty = 1 (to match the visual of paper logs where Off duty is top)
    status_map = {
        "off_duty": 4,
        "sleeper": 3,
        "driving": 2,
        "on_duty": 1,
        "personal_conveyance": 4, # PC is usually off duty
        "yard_move": 1 # YM is usually on duty
    }
    # Timezone mapping for Motive
    tz_map = {
        "Eastern Time (US & Canada)": "America/New_York",
        "Central Time (US & Canada)": "America/Chicago",
        "Mountain Time (US & Canada)": "America/Denver",
        "Pacific Time (US & Canada)": "America/Los_Angeles",
        "Alaska": "America/Anchorage",
        "Hawaii": "Pacific/Honolulu",
        "Arizona": "America/Phoenix"
    }
    
    # Extract timezone from the first log if available
    driver_tz_str = "Central Time (US & Canada)"
    if logs:
        l = logs[0].get("log", logs[0])
        if l.get("time_zone"):
            driver_tz_str = l.get("time_zone")
            
    local_tz = pytz.timezone(tz_map.get(driver_tz_str, "America/Chicago"))

    # Parse date and set up the 24-hour timeline in local time
    try:
        base_date = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        base_date = datetime.now()
        
    start_of_day = base_date
    end_of_day = base_date + timedelta(days=1)
    
    times = []
    statuses = []
    
    def parse_time(iso_str):
        # Handle 'Z' at the end or proper timezone offset
        iso_str = iso_str.replace("Z", "+00:00")
        dt_utc = datetime.fromisoformat(iso_str)
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=pytz.UTC)
        # Convert to driver's local timezone
        dt_local = dt_utc.astimezone(local_tz)
        return dt_local.replace(tzinfo=None)

    # Filter and process valid logs
    parsed_logs = []
    for log in logs:
        l = log.get("log", log) 
        events = l.get("events", [])
        
        for evt_wrap in events:
            evt = evt_wrap.get("event", evt_wrap)
            st_str = evt.get("start_time")
            status_str = evt.get("type", "").lower()
            if st_str and status_str in status_map:
                dt = parse_time(st_str)
                parsed_logs.append((dt, status_map[status_str]))
                
        if not events:
            st_str = l.get("start_time")
            status_str = l.get("current_duty_status", "").lower()
            if st_str and status_str in status_map:
                dt = parse_time(st_str)
                parsed_logs.append((dt, status_map[status_str]))
            
    parsed_logs.sort(key=lambda x: x[0])
    
    if not parsed_logs:
        # If no logs, assume Off Duty for the whole day
        times = [start_of_day, end_of_day]
        statuses = [4, 4]
    else:
        # Start of day gets the status of the first known log or Off Duty if unknown
        times.append(start_of_day)
        statuses.append(parsed_logs[0][1])
        
        for dt, st in parsed_logs:
            # If the log happened before this day, we just update the initial status
            if dt <= start_of_day:
                statuses[0] = st
            elif dt < end_of_day:
                times.append(dt)
                statuses.append(st)
                
        # Cap at end of day
        times.append(end_of_day)
        statuses.append(statuses[-1])
        
    fig, ax = plt.subplots(figsize=(12, 4))
    
    # Use step plot where='post' so the line stays flat until the next change
    ax.step(times, statuses, where='post', color='blue', linewidth=2)
    
    # Formatting the Y-axis to look like the log book
    ax.set_yticks([1, 2, 3, 4])
    ax.set_yticklabels(["ON DUTY", "DRIVING", "SLEEPER", "OFF DUTY"])
    
    # Formatting X-axis (Midnight to Midnight, 24 hours)
    ax.set_xlim([start_of_day, end_of_day])
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
    
    # Add vertical grid lines for each hour
    ax.grid(True, which='major', axis='x', color='gray', linestyle='--', linewidth=0.5)
    ax.grid(True, which='major', axis='y', color='black', linestyle='-', linewidth=0.5)
    
    plt.title(f"Driver's Daily Log - {driver_name} ({date_str})")
    plt.xlabel("Time (Hours)")
    
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    plt.savefig(output_filename)
    plt.close()
    
    return output_filename

def generate_multi_day_hos_graph(driver_name: str, parsed_events: list, restart_time: datetime, current_time: datetime, hos_results: dict, output_filename="hos_multi_day.png"):
    """
    Generates a vertically stacked graph of daily logs since the last restart,
    with HOS dial clocks at the bottom.
    """
    if not restart_time:
        restart_time = current_time - timedelta(days=8)
        
    local_tz = pytz.timezone("US/Central")
    
    # Convert boundary times to local timezone
    start_local = restart_time.astimezone(local_tz)
    end_local = current_time.astimezone(local_tz)
    
    # Generate list of days
    # Start from the start of the day of restart_time
    day_starts = []
    curr_day = start_local.replace(hour=0, minute=0, second=0, microsecond=0).replace(tzinfo=None)
    end_local_naive = end_local.replace(tzinfo=None)
    while curr_day <= end_local_naive:
        day_starts.append(curr_day)
        curr_day += timedelta(days=1)
        
    num_days = len(day_starts)
    
    # Create subplots: num_days rows for grids + 1 row for the clocks
    fig = plt.figure(figsize=(12, 2 * num_days + 3))
    
    status_map = {
        "off_duty": 4,
        "sleeper": 3,
        "driving": 2,
        "on_duty": 1,
        "personal_conveyance": 4,
        "yard_move": 1
    }
    
    # Prepare all events in local time
    local_events = []
    for ev in parsed_events:
        st = ev['start'].astimezone(local_tz).replace(tzinfo=None)
        et = ev['end'].astimezone(local_tz).replace(tzinfo=None)
        local_events.append({
            'start': st,
            'end': et,
            'status': status_map.get(ev['type'], 4)
        })
        
    # Plot each day
    for i, d_start in enumerate(day_starts):
        d_end = d_start + timedelta(days=1)
        ax = plt.subplot(num_days + 1, 1, i + 1)
        
        times = [d_start]
        # Find initial status for this day
        initial_status = 4
        for ev in local_events:
            if ev['start'] <= d_start < ev['end']:
                initial_status = ev['status']
                break
            elif ev['start'] < d_start and ev['end'] <= d_start:
                initial_status = ev['status'] # taking the last known before d_start
                
        statuses = [initial_status]
        
        for ev in local_events:
            # Overlap with current day
            overlap_start = max(ev['start'], d_start)
            overlap_end = min(ev['end'], d_end)
            if overlap_start < overlap_end:
                if overlap_start > times[-1]:
                    # Gap, assume previous status continues
                    times.append(overlap_start)
                    statuses.append(statuses[-1])
                times.append(overlap_start)
                statuses.append(ev['status'])
                
                times.append(overlap_end)
                statuses.append(ev['status'])
                
        # Fill to end of day
        if times[-1] < min(d_end, end_local_naive):
            times.append(min(d_end, end_local_naive))
            statuses.append(statuses[-1])
            
        if times[-1] < d_end:
            times.append(d_end)
            statuses.append(4) # Assuming off duty for future
            
        ax.step(times, statuses, where='post', color='orange', linewidth=2)
        
        ax.set_yticks([1, 2, 3, 4])
        ax.set_yticklabels(["ON", "DR", "SB", "OFF"])
        
        ax.set_xlim([d_start, d_end])
        ax.xaxis.set_major_locator(mdates.HourLocator(interval=2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%H'))
        
        ax.grid(True, which='major', axis='x', color='gray', linestyle='--', linewidth=0.5)
        ax.grid(True, which='major', axis='y', color='black', linestyle='-', linewidth=0.5)
        
        ax.set_title(d_start.strftime("%b %d, %Y"))
        
    # Plot the 4 circular clocks in the last row
    # We create 4 subplots in the last row
    from hos_calculator import format_duration
    
    clocks = [
        ("BREAK", hos_results['break_left'], 8 * 3600, 'gray'),
        ("DRIVE", hos_results['drive_left'], 11 * 3600, 'green'),
        ("SHIFT", hos_results['shift_left'], 14 * 3600, 'blue'),
        ("CYCLE", hos_results['cycle_left'], 70 * 3600, 'red')
    ]
    
    for i, (label, time_left, max_time, color) in enumerate(clocks):
        ax_pie = plt.subplot(num_days + 1, 4, (num_days) * 4 + i + 1)
        time_used = max_time - time_left
        
        # Donut chart
        wedges, _ = ax_pie.pie([time_left, max(0, time_used)], colors=[color, '#333333'], startangle=90, counterclock=False)
        for w in wedges:
            w.set_linewidth(0)
            
        # Draw white circle in the middle
        centre_circle = plt.Circle((0,0), 0.70, fc='white')
        ax_pie.add_artist(centre_circle)
        
        # Text in the middle
        ax_pie.text(0, 0.1, format_duration(time_left), ha='center', va='center', fontsize=14, fontweight='bold')
        ax_pie.text(0, -0.3, label, ha='center', va='center', fontsize=10, color='gray', fontweight='bold')
        
        ax_pie.axis('equal')
        
    plt.tight_layout()
    plt.savefig(output_filename)
    plt.close()
    
    return output_filename
