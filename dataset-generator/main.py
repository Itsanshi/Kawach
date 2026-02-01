"""
Dataset Generator Service - Creates ML training datasets from HTTP request logs in real-time
Generates Dataset 1 with HTTP header columns for CSIC-like dataset format
"""

import json
import csv
import time
import logging
from pathlib import Path
from datetime import datetime
from watchdog.observers.polling import PollingObserver
from watchdog.events import FileSystemEventHandler
from fastapi import FastAPI, Request, HTTPException
from threading import Thread
import uvicorn

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

# Directories
RAW_REQUESTS_DIR = Path("/logs/raw-requests")
ALLOWED_REQUESTS_DIR = Path("/logs/allowed-requests")
BLOCKED_REQUESTS_DIR = Path("/logs/blocked-requests")
DATASETS_DIR = Path("/logs/datasets")

# Create directories
RAW_REQUESTS_DIR.mkdir(parents=True, exist_ok=True)
DATASETS_DIR.mkdir(parents=True, exist_ok=True)

# Dataset columns matching CSIC format
DATASET_COLUMNS = [
    "Method",
    "User-Agent", 
    "Pragma",
    "Cache-Control",
    "Accept",
    "Accept-encoding",
    "Accept-charset",
    "language",
    "host",
    "cookie",
    "content-type",
    "connection",
    "length",
    "content",
    "classification",
    "URL"
]

app = FastAPI(title="Dataset Generator Service")


class DatasetWriter:
    """Thread-safe CSV dataset writer"""
    
    def __init__(self, dataset_path: Path):
        self.dataset_path = dataset_path
        self._ensure_header()
    
    def _ensure_header(self):
        """Ensure CSV has header row"""
        if not self.dataset_path.exists():
            with open(self.dataset_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=DATASET_COLUMNS)
                writer.writeheader()
            logger.info(f"Created dataset file with headers: {self.dataset_path}")
    
    def write_row(self, row_data: dict):
        """Append a row to the dataset"""
        with open(self.dataset_path, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=DATASET_COLUMNS)
            # Ensure all columns exist with empty string default
            row = {col: row_data.get(col, "") for col in DATASET_COLUMNS}
            writer.writerow(row)
        logger.debug(f"Wrote row to dataset: {row_data.get('URL', 'unknown')}")


class RequestLogWatcher(FileSystemEventHandler):
    """Watches for new raw request logs and generates dataset entries"""
    
    def __init__(self):
        self.datasets = {}  # date -> DatasetWriter
        self._init_today_dataset()
        self.processed_requests = set()
    
    def _init_today_dataset(self):
        """Initialize today's dataset"""
        today = datetime.utcnow().strftime("%Y-%m-%d")
        if today not in self.datasets:
            dataset_path = DATASETS_DIR / f"http_requests_{today}.csv"
            self.datasets[today] = DatasetWriter(dataset_path)
            logger.info(f"Initialized dataset for {today}")
    
    def _get_dataset_writer(self, date_str: str = None) -> DatasetWriter:
        """Get or create dataset writer for a date"""
        if date_str is None:
            date_str = datetime.utcnow().strftime("%Y-%m-%d")
        
        if date_str not in self.datasets:
            dataset_path = DATASETS_DIR / f"http_requests_{date_str}.csv"
            self.datasets[date_str] = DatasetWriter(dataset_path)
        
        return self.datasets[date_str]
    
    def on_created(self, event):
        """Handle new file creation"""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        
        # Process raw request logs
        if file_path.suffix == ".json" and "raw-requests" in str(file_path):
            logger.info(f"New raw request detected: {file_path.name}")
            time.sleep(0.3)  # Wait for file to be written
            self.process_raw_request(file_path)
    
    def process_raw_request(self, request_file: Path):
        """Process a raw request log file and add to dataset"""
        try:
            request_id = request_file.stem
            
            # Skip if already processed
            if request_id in self.processed_requests:
                return
            
            with open(request_file, 'r', encoding='utf-8') as f:
                raw_request = json.load(f)
            
            # Extract classification from corresponding allowed/blocked log
            classification = self._get_classification(request_id)
            
            # Map raw request to dataset columns
            headers = raw_request.get("headers", {})
            
            row_data = {
                "Method": raw_request.get("method", ""),
                "User-Agent": headers.get("user-agent", headers.get("User-Agent", "")),
                "Pragma": headers.get("pragma", headers.get("Pragma", "")),
                "Cache-Control": headers.get("cache-control", headers.get("Cache-Control", "")),
                "Accept": headers.get("accept", headers.get("Accept", "")),
                "Accept-encoding": headers.get("accept-encoding", headers.get("Accept-Encoding", "")),
                "Accept-charset": headers.get("accept-charset", headers.get("Accept-Charset", "")),
                "language": headers.get("accept-language", headers.get("Accept-Language", "")),
                "host": headers.get("host", headers.get("Host", "")),
                "cookie": headers.get("cookie", headers.get("Cookie", "")),
                "content-type": headers.get("content-type", headers.get("Content-Type", "")),
                "connection": headers.get("connection", headers.get("Connection", "")),
                "length": str(raw_request.get("body_length", headers.get("content-length", ""))),
                "content": raw_request.get("body", ""),
                "classification": classification,
                "URL": raw_request.get("uri", "")
            }
            
            # Get date for dataset
            timestamp = raw_request.get("timestamp", datetime.utcnow().isoformat())
            try:
                date_str = datetime.fromisoformat(timestamp.replace('Z', '+00:00')).strftime("%Y-%m-%d")
            except:
                date_str = datetime.utcnow().strftime("%Y-%m-%d")
            
            # Write to dataset
            writer = self._get_dataset_writer(date_str)
            writer.write_row(row_data)
            
            self.processed_requests.add(request_id)
            logger.info(f"✓ Added to dataset: {request_id} [{classification}]")
            
        except Exception as e:
            logger.error(f"Error processing raw request {request_file}: {e}")
    
    def _get_classification(self, request_id: str) -> str:
        """Determine classification (allowed/blocked) for a request"""
        # Check blocked requests
        for blocked_file in BLOCKED_REQUESTS_DIR.glob(f"**/{request_id}.json"):
            return "anomalous"
        
        # Check allowed requests
        for allowed_file in ALLOWED_REQUESTS_DIR.glob(f"**/{request_id}.json"):
            return "normal"
        
        # Default to normal if not found (will be updated when decision is made)
        return "pending"
    
    def load_existing_requests(self):
        """Load and process existing raw request logs on startup"""
        logger.info("Loading existing raw requests...")
        count = 0
        
        for request_file in sorted(RAW_REQUESTS_DIR.glob("**/*.json")):
            try:
                self.process_raw_request(request_file)
                count += 1
            except Exception as e:
                logger.error(f"Error loading {request_file}: {e}")
        
        logger.info(f"Processed {count} existing raw requests")


# Global watcher instance
watcher = RequestLogWatcher()


@app.on_event("startup")
async def startup_event():
    """Start the file watcher on app startup"""
    # Load existing requests
    watcher.load_existing_requests()
    
    # Start file watcher in background thread
    observer = PollingObserver()
    observer.schedule(watcher, str(RAW_REQUESTS_DIR), recursive=True)
    observer.start()
    
    logger.info("Dataset generator started - watching for new requests")


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "dataset-generator",
        "datasets_count": len(watcher.datasets),
        "processed_requests": len(watcher.processed_requests)
    }


@app.post("/log-request")
async def log_raw_request(request: Request):
    """
    Endpoint to receive raw HTTP request data for dataset generation.
    Called by the Lua adapter to log full request details.
    """
    try:
        data = await request.json()
        request_id = data.get("request_id")
        
        if not request_id:
            raise HTTPException(status_code=400, detail="request_id required")
        
        # Get timestamp and create date directory
        timestamp = data.get("timestamp", datetime.utcnow().isoformat())
        try:
            date_str = datetime.fromisoformat(timestamp.replace('Z', '+00:00')).strftime("%Y-%m-%d")
        except:
            date_str = datetime.utcnow().strftime("%Y-%m-%d")
        
        date_dir = RAW_REQUESTS_DIR / date_str
        date_dir.mkdir(parents=True, exist_ok=True)
        
        # Save raw request
        request_file = date_dir / f"{request_id}.json"
        with open(request_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        
        logger.info(f"Logged raw request: {request_id}")
        
        return {"status": "logged", "request_id": request_id}
    
    except Exception as e:
        logger.error(f"Error logging request: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/update-classification")
async def update_classification(request: Request):
    """
    Update classification for a request after decision is made.
    Called by the decision-api when a final decision is made.
    """
    try:
        data = await request.json()
        request_id = data.get("request_id")
        classification = data.get("classification")  # "normal" or "anomalous"
        
        if not request_id or not classification:
            raise HTTPException(status_code=400, detail="request_id and classification required")
        
        # Find and update the raw request file
        for raw_file in RAW_REQUESTS_DIR.glob(f"**/{request_id}.json"):
            with open(raw_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            data["classification"] = classification
            
            with open(raw_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Updated classification for {request_id}: {classification}")
            return {"status": "updated", "request_id": request_id}
        
        raise HTTPException(status_code=404, detail="Request not found")
    
    except Exception as e:
        logger.error(f"Error updating classification: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/datasets")
async def list_datasets():
    """List available datasets"""
    datasets = []
    for csv_file in DATASETS_DIR.glob("*.csv"):
        try:
            with open(csv_file, 'r', encoding='utf-8') as f:
                row_count = sum(1 for _ in f) - 1  # Subtract header
            datasets.append({
                "name": csv_file.name,
                "date": csv_file.stem.replace("http_requests_", ""),
                "rows": max(0, row_count),
                "path": str(csv_file)
            })
        except:
            continue
    
    return {"datasets": sorted(datasets, key=lambda x: x["date"], reverse=True)}


@app.get("/datasets/{date}")
async def get_dataset(date: str, limit: int = 100, offset: int = 0):
    """Get dataset entries for a specific date"""
    dataset_path = DATASETS_DIR / f"http_requests_{date}.csv"
    
    if not dataset_path.exists():
        raise HTTPException(status_code=404, detail=f"Dataset for {date} not found")
    
    rows = []
    with open(dataset_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if i < offset:
                continue
            if len(rows) >= limit:
                break
            rows.append(row)
    
    return {
        "date": date,
        "offset": offset,
        "limit": limit,
        "count": len(rows),
        "data": rows
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=9007)
