import json 
import os 
from datetime import UTC, date, datetime
from pathlib import Path 
from extract.config import BRONZE_DIR

def bronze_path(day: date, root: Path = BRONZE_DIR) -> Path:
    return root / f"dt={day.isoformat()}" / "earthquakes.json"

def land(day: date, params: dict, response: dict, root=BRONZE_DIR):
    path = bronze_path(day, root)
    path.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "_data_date": day.isoformat(),
        "_ingested_at": datetime.now(UTC).isoformat(),
        "_request_params": params,
        "_event_count": len(response.get("features", [])),
        "response": response,
    }

    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(record))
    os.replace(tmp, path)
    return path

