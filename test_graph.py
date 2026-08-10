import asyncio
from graph_generator import generate_daily_log_graph
from motive_client import MotiveClient
import os
from dotenv import load_dotenv

load_dotenv()

async def main():
    motive = MotiveClient()
    driver_id = 17834260
    date_str = "2026-08-02"
    
    logs = await motive.get_driver_daily_logs(driver_id, date_str)
    print("Logs retrieved.")
    
    out_file = generate_daily_log_graph("Test Driver", date_str, logs, "test_graph.png")
    print(f"Graph generated at {out_file}")

if __name__ == "__main__":
    asyncio.run(main())
