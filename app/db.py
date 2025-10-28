import uuid
import json
import os

DB_FILE = "db.json"

def save_to_db(chapter_name, data):
    """Save JSON data locally (simple DB substitute)."""
    entry = {
        "id": str(uuid.uuid4()),
        "chapter_name": chapter_name,
        "data": data,
    }

    # Save locally in db.json
    if not os.path.exists(DB_FILE):
        with open(DB_FILE, "w") as f:
            json.dump([], f)

    with open(DB_FILE, "r+") as f:
        records = json.load(f)
        records.append(entry)
        f.seek(0)
        json.dump(records, f, indent=4)

    return entry["id"]
