import time, subprocess, sys

python = sys.executable

print("All sources running...")
print("Ctrl+C to stop\n")

cycle = 0

while True:
    cycle += 1
    print(f"\n--- Cycle {cycle} at {__import__('datetime').datetime.now()} ---")

    # DB sources every cycle (every 10 mins)
    subprocess.run([python, r"C:\pipeline_project\source_db1.py"])
    subprocess.run([python, r"C:\pipeline_project\source_db2.py"])

    # CSV and API every 6th cycle (every 60 mins)
    if cycle % 6 == 0:
        subprocess.run([python, r"C:\pipeline_project\source_csv.py"])

    print("Sleeping 10 minutes...")
    time.sleep(600)
