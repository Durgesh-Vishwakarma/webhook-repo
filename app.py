from datetime import datetime, timezone, timedelta
import os

from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template
from pymongo import MongoClient

load_dotenv()

app = Flask(__name__)

# Database configuration (loaded from .env)
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("MONGO_DB", "github")
COLLECTION_NAME = os.getenv("MONGO_COLLECTION", "events")

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
events = db[COLLECTION_NAME]


def parse_github_datetime(value):
    """Parse a GitHub ISO-8601 timestamp into a UTC-aware datetime."""
    if not value:
        return datetime.now(timezone.utc)
    try:
        normalized = value.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return datetime.now(timezone.utc)


def to_iso_utc(value):
    """Serialize a datetime as ISO-8601 UTC string."""
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

@app.route("/webhook", methods=["POST"])
def webhook():
    """Receive GitHub webhook events and store relevant details."""
    event = request.headers.get("X-GitHub-Event")
    data = request.json or {}

    if event == "push":
        # Push event schema mapping
        ref = data.get("ref", "")
        branch = ref.split("/")[-1] if ref else ""
        timestamp = parse_github_datetime(
            (data.get("head_commit") or {}).get("timestamp")
        )
        doc = {
            "request_id": data.get("after"),
            "author": (data.get("pusher") or {}).get("name")
            or (data.get("sender") or {}).get("login"),
            "action": "PUSH",
            "from_branch": branch,
            "to_branch": branch,
            "timestamp": timestamp,
        }
        if doc["request_id"]:
            existing = events.find_one(
                {"request_id": doc["request_id"], "action": "PUSH"}
            )
            if not existing:
                events.insert_one(doc)

    if event == "pull_request":
        # Pull request and merge events are sent under pull_request
        pull_request = data.get("pull_request") or {}
        action = data.get("action")
        is_merge = action == "closed" and pull_request.get("merged") is True
        action_name = "MERGE" if is_merge else "PULL_REQUEST"
        timestamp = parse_github_datetime(
            pull_request.get("merged_at")
            if is_merge
            else pull_request.get("created_at")
        )
        doc = {
            "request_id": str(pull_request.get("id"))
            if pull_request.get("id") is not None
            else None,
            "author": (pull_request.get("user") or {}).get("login"),
            "action": action_name,
            "from_branch": (pull_request.get("head") or {}).get("ref"),
            "to_branch": (pull_request.get("base") or {}).get("ref"),
            "timestamp": timestamp,
        }
        if doc["request_id"]:
            existing = events.find_one(
                {"request_id": doc["request_id"], "action": action_name}
            )
            if not existing:
                events.insert_one(doc)

    return "ok", 200

@app.route("/events")
def get_events():
    """Return stored events as JSON, filtered by refresh window when requested."""
    since = request.args.get("since")
    limit = int(request.args.get("limit", 50))
    window_seconds = int(request.args.get("window", 15))
    query = {}
    if since:
        since_dt = parse_github_datetime(since)
        window_start = datetime.now(timezone.utc) - timedelta(seconds=window_seconds)
        query["timestamp"] = {"$gt": max(since_dt, window_start)}

    cursor = events.find(query, {"_id": 0}).sort("timestamp", 1).limit(limit)
    data = []
    for item in cursor:
        timestamp = item.get("timestamp")
        if isinstance(timestamp, datetime):
            item["timestamp"] = to_iso_utc(timestamp)
        data.append(item)

    return jsonify(data)


@app.route("/")
def home():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(port=5000)
