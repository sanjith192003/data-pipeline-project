from faker import Faker
from fastapi import FastAPI, Query
from datetime import datetime, timedelta
import random, uvicorn
from dotenv import load_dotenv
import os
load_dotenv()
fake = Faker()
app = FastAPI()

@app.get("/events")
def get_events(
    since: str = Query(default="2024-01-01T00:00:00"),
    limit: int = Query(default=1000)
):
    actions = ["page_view", "click", "add_to_cart", "purchase", "search"]
    events = []
    since_dt = datetime.fromisoformat(since)

    for _ in range(limit):
        events.append({
            "event_id":   fake.uuid4(),
            "user_id":    fake.uuid4(),
            "session_id": fake.uuid4(),
            "page":       fake.uri_path(),
            "action":     random.choice(actions),
            "device":     random.choice(["mobile", "desktop", "tablet"]),
            "timestamp":  (since_dt + timedelta(
                              seconds=random.randint(0, 3600)
                           )).isoformat()
        })

    return events

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
