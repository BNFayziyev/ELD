from datetime import datetime, timedelta
import pytz

class HOSCalculator:
    def __init__(self):
        # Constants in seconds
        self.LIMIT_11H = 11 * 3600
        self.LIMIT_14H = 14 * 3600
        self.LIMIT_70H = 70 * 3600
        self.LIMIT_8H_BREAK = 8 * 3600
        
        self.RESET_10H = 10 * 3600
        self.RESTART_34H = 34 * 3600
        self.BREAK_30M = 30 * 60
        
        self.ROLLING_WINDOW_DAYS = 8

    def calculate(self, events: list, current_time: datetime = None) -> dict:
        """
        events: list of dicts with 'event_type', 'start_time', 'end_time'
        """
        if not current_time:
            current_time = datetime.now(pytz.UTC)
            
        # Parse and clean events
        parsed_events = []
        for ev in events:
            # Skip unknown types
            if ev['event_type'] not in ['driving', 'on_duty', 'off_duty', 'sleeper', 'personal_conveyance', 'yard_move']:
                continue
                
            try:
                st = datetime.strptime(ev['start_time'].replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
                # If end_time is missing, it goes up to current_time (it's the active event)
                if ev.get('end_time'):
                    et = datetime.strptime(ev['end_time'].replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
                else:
                    et = current_time
                
                # Cap the active event at current_time
                if et > current_time:
                    et = current_time
                    
                if et <= st:
                    continue
                    
                parsed_events.append({
                    'type': ev['event_type'],
                    'start': st,
                    'end': et,
                    'duration': (et - st).total_seconds()
                })
            except Exception:
                continue
                
        parsed_events.sort(key=lambda x: x['start'])
        
        # State variables
        shift_start = None
        driving_since_reset = 0
        driving_since_break = 0
        
        last_reset_end = None
        last_restart_end = None
        
        # We also need to calculate the rolling 8 days for the 70h cycle.
        # But a 34h restart resets this.
        # It's easier to compute the 70h cycle at the END by looking back from current_time.
        
        for ev in parsed_events:
            ev_type = ev['type']
            dur = ev['duration']
            
            is_off_duty = ev_type in ['off_duty', 'sleeper', 'personal_conveyance']
            is_driving = ev_type in ['driving', 'yard_move']
            is_on_duty = ev_type in ['on_duty'] or is_driving
            
            # Check for resets
            if is_off_duty:
                if dur >= self.RESTART_34H:
                    last_restart_end = ev['end']
                    last_reset_end = ev['end']
                    shift_start = None
                    driving_since_reset = 0
                    driving_since_break = 0
                elif dur >= self.RESET_10H:
                    last_reset_end = ev['end']
                    shift_start = None
                    driving_since_reset = 0
                    driving_since_break = 0
                elif dur >= self.BREAK_30M:
                    driving_since_break = 0
                    
            if is_on_duty:
                if shift_start is None:
                    shift_start = ev['start']
                    
            if is_driving:
                driving_since_reset += dur
                driving_since_break += dur
                
        # Now, calculate remaining times from current_time perspective
        
        # 11-Hour Drive Left
        drive_left = max(0, self.LIMIT_11H - driving_since_reset)
        
        # 14-Hour Shift Left
        if shift_start:
            shift_elapsed = (current_time - shift_start).total_seconds()
            shift_left = max(0, self.LIMIT_14H - shift_elapsed)
        else:
            shift_left = self.LIMIT_14H
            
        # Break Left (8 hours driving without 30m break)
        break_left = max(0, self.LIMIT_8H_BREAK - driving_since_break)
        
        # Cycle Left (70 hours in 8 rolling days OR since last 34h restart)
        # Determine the cutoff for the cycle calculation
        cycle_cutoff = current_time - timedelta(days=self.ROLLING_WINDOW_DAYS)
        if last_restart_end and last_restart_end > cycle_cutoff:
            cycle_cutoff = last_restart_end
            
        # Sum on-duty time since cycle_cutoff
        cycle_on_duty = 0
        for ev in parsed_events:
            if ev['type'] in ['driving', 'yard_move', 'on_duty']:
                # Calculate overlap with [cycle_cutoff, current_time]
                overlap_start = max(ev['start'], cycle_cutoff)
                overlap_end = min(ev['end'], current_time)
                if overlap_end > overlap_start:
                    cycle_on_duty += (overlap_end - overlap_start).total_seconds()
                    
        cycle_left = max(0, self.LIMIT_70H - cycle_on_duty)
        
        # The overall drive left is constrained by all other clocks
        actual_drive_left = min(drive_left, shift_left, cycle_left)
        
        return {
            "drive_left": actual_drive_left,
            "drive_clock": drive_left,
            "shift_left": shift_left,
            "cycle_left": cycle_left,
            "break_left": break_left,
            "cycle_used": cycle_on_duty,
            "parsed_events": parsed_events,
            "last_restart_end": last_restart_end
        }

def format_duration(seconds: float) -> str:
    """Format seconds into HH:MM string."""
    if seconds <= 0:
        return "00:00"
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    return f"{hours:02d}:{minutes:02d}"

if __name__ == "__main__":
    import db
    calc = HOSCalculator()
    events = db.get_driver_events(17834260)
    if events:
        res = calc.calculate(events)
        print("HOS Results:")
        for k, v in res.items():
            print(f"{k}: {format_duration(v)}")
    else:
        print("No events found in DB.")
