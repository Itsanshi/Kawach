"""
Correlation Service - Matches Zeek logs with blocked requests
Monitors both logs and creates enriched datasets for rule generation and model retraining
"""

import json
import time
import logging
from pathlib import Path
from datetime import datetime
from watchdog.observers.polling import PollingObserver
from watchdog.events import FileSystemEventHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

# Directories
ZEEK_LOGS_DIR = Path("/logs/zeek-logs")
BLOCKED_REQUESTS_DIR = Path("/logs/blocked-requests")
RULE_QUEUE_DIR = Path("/logs/rule-generation-queue")
CORRELATED_DIR = Path("/logs/correlated")
HTTP_LOG_FILE = ZEEK_LOGS_DIR / "http.log"

# Create correlated directory
CORRELATED_DIR.mkdir(parents=True, exist_ok=True)

class ZeekLogWatcher(FileSystemEventHandler):
    """Watches for new Zeek log entries and correlates with blocked requests"""
    
    def __init__(self):
        self.zeek_cache = {}  # Cache of request_id -> zeek features
        self.blocked_cache = {}  # Cache of request_id -> blocked request data
        self.http_cache = {}  # Cache of uid -> HTTP log entry
        self.pending_correlations = {}  # Cache of request_id -> retry count
        self.max_retries = 10  # Maximum retry attempts
        self.retry_delay = 0.5  # Delay between retries in seconds
        self.load_existing_logs()
    
    def load_existing_logs(self):
        """Load existing Zeek logs on startup"""
        logger.info("Loading existing Zeek logs...")
        
        # Load HTTP logs first
        if HTTP_LOG_FILE.exists():
            try:
                self.process_http_log(HTTP_LOG_FILE)
            except Exception as e:
                logger.error(f"Error loading HTTP log: {e}")
        
        # Load flow features
        for log_file in ZEEK_LOGS_DIR.glob("flow-features*.log"):
            try:
                self.process_zeek_log(log_file)
            except Exception as e:
                logger.error(f"Error loading {log_file}: {e}")
        
        # Load blocked requests
        for blocked_file in BLOCKED_REQUESTS_DIR.glob("**/*.json"):
            try:
                self.process_blocked_request(blocked_file)
            except Exception as e:
                logger.error(f"Error loading {blocked_file}: {e}")
        
        logger.info(f"Loaded {len(self.http_cache)} HTTP entries, "
                   f"{len(self.zeek_cache)} Zeek entries, "
                   f"{len(self.blocked_cache)} blocked requests")
    
    def on_created(self, event):
        """Handle new file creation"""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        
        # Process HTTP logs
        if file_path.name == "http.log" and file_path.parent == ZEEK_LOGS_DIR:
            logger.info(f"New HTTP log detected: {file_path.name}")
            time.sleep(0.5)  # Wait for file to be fully written
            self.process_http_log(file_path)
        
        # Process Zeek logs
        elif file_path.parent == ZEEK_LOGS_DIR and file_path.suffix == ".log":
            logger.info(f"New Zeek log detected: {file_path.name}")
            time.sleep(0.5)  # Wait for file to be fully written
            self.process_zeek_log(file_path)
        
        # Process blocked requests
        elif BLOCKED_REQUESTS_DIR in file_path.parents and file_path.suffix == ".json":
            logger.info(f"New blocked request detected: {file_path.name}")
            time.sleep(0.5)
            self.process_blocked_request(file_path)
    
    def on_modified(self, event):
        """Handle file modifications"""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        
        # Process updated HTTP logs
        if file_path.name == "http.log" and file_path.parent == ZEEK_LOGS_DIR:
            time.sleep(0.5)
            self.process_http_log(file_path)
        
        # Process updated Zeek logs
        elif file_path.parent == ZEEK_LOGS_DIR and file_path.suffix == ".log":
            time.sleep(0.5)
            self.process_zeek_log(file_path)
    
    def process_http_log(self, log_file: Path):
        """Process HTTP log file and cache entries by uid"""
        try:
            with open(log_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    try:
                        entry = json.loads(line)
                        uid = entry.get('uid')
                        
                        if uid:
                            # Store HTTP log entry by uid
                            self.http_cache[uid] = entry
                            logger.debug(f"Cached HTTP log for uid {uid}")
                            
                            # Check if any pending correlations are waiting for this uid
                            self.retry_pending_correlations(uid)
                    
                    except json.JSONDecodeError:
                        continue
        
        except Exception as e:
            logger.error(f"Error processing HTTP log {log_file}: {e}")
    
    def retry_pending_correlations(self, uid: str):
        """Retry pending correlations that might be waiting for this HTTP log"""
        for request_id in list(self.pending_correlations.keys()):
            if request_id in self.zeek_cache:
                zeek_uid = self.zeek_cache[request_id].get('uid')
                if zeek_uid == uid:
                    logger.debug(f"Retrying correlation for {request_id} after HTTP log arrived")
                    retry_count = self.pending_correlations.pop(request_id, 0)
                    self.try_correlate(request_id, retry_count)
    
    def process_zeek_log(self, log_file: Path):
        """Process Zeek log file and extract features by request_id"""
        try:
            is_flow_features = 'flow-features' in log_file.name
            
            with open(log_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    try:
                        entry = json.loads(line)
                        request_id = entry.get('request_id')
                        
                        if request_id:
                            # Prioritize flow-features.log (has all 79 features)
                            # Only overwrite if: 
                            # 1. No existing entry, OR
                            # 2. Current file is flow-features.log, OR  
                            # 3. Existing entry has fewer fields (less detailed)
                            should_update = (
                                request_id not in self.zeek_cache or
                                is_flow_features or
                                len(entry) > len(self.zeek_cache.get(request_id, {}))
                            )
                            
                            if should_update:
                                self.zeek_cache[request_id] = entry
                                logger.debug(f"Cached Zeek features for {request_id} from {log_file.name}")
                            
                            # Try to correlate immediately
                            self.try_correlate(request_id)
                    
                    except json.JSONDecodeError:
                        continue
        
        except Exception as e:
            logger.error(f"Error processing Zeek log {log_file}: {e}")
    
    def process_blocked_request(self, blocked_file: Path):
        """Process blocked request file"""
        try:
            with open(blocked_file, 'r') as f:
                blocked_data = json.load(f)
            
            request_id = blocked_data.get('request_id')
            if request_id:
                self.blocked_cache[request_id] = blocked_data
                logger.debug(f"Cached blocked request for {request_id}")
                
                # Try to correlate immediately
                self.try_correlate(request_id)
        
        except Exception as e:
            logger.error(f"Error processing blocked request {blocked_file}: {e}")
    
    def try_correlate(self, request_id: str, retry_count: int = 0):
        """Attempt to correlate Zeek logs with blocked request"""
        if request_id not in self.blocked_cache:
            return  # Not a blocked request, skip
        
        if request_id not in self.zeek_cache:
            logger.debug(f"Zeek logs not yet available for {request_id}")
            return
        
        # Both data sources available - check for HTTP log
        blocked_data = self.blocked_cache[request_id]
        zeek_data = self.zeek_cache[request_id]
        
        # Get HTTP log entry using uid from zeek_data
        http_log_entry = None
        uid = zeek_data.get('uid')
        
        if uid and uid in self.http_cache:
            http_log_entry = self.http_cache[uid]
            logger.debug(f"Found HTTP log for uid {uid}")
        elif retry_count < self.max_retries:
            # HTTP log not ready yet, schedule retry
            logger.debug(f"HTTP log not yet available for uid {uid}, retry {retry_count + 1}/{self.max_retries}")
            self.pending_correlations[request_id] = retry_count + 1
            
            # Schedule retry after delay
            import threading
            def retry_later():
                time.sleep(self.retry_delay)
                if request_id in self.pending_correlations:
                    self.try_correlate(request_id, self.pending_correlations[request_id])
            
            threading.Thread(target=retry_later, daemon=True).start()
            return
        else:
            logger.warning(f"No HTTP log found for uid {uid} after {self.max_retries} retries")
        
        # Remove from pending if it was there
        self.pending_correlations.pop(request_id, None)
        
        logger.info(f"Correlating data for blocked request: {request_id}")
        
        # Create enriched dataset
        correlated = {
            "request_id": request_id,
            "timestamp": blocked_data.get("timestamp"),
            "correlation_time": datetime.utcnow().isoformat(),
            
            # Inline ML pipeline data
            "inline_detection": {
                "anomaly_score": blocked_data.get("anomaly_score"),
                "reasons": blocked_data.get("reasons"),
                "features": blocked_data.get("features")
            },
            
            # Zeek network flow features (all 79 features)
            "zeek_features": zeek_data,
            
            # HTTP log entry (actual HTTP request details)
            "http_log": http_log_entry,
            
            # Rule generation metadata
            "rule_metadata": {
                "status": "pending_generation",
                "admin_approved": False,
                "rule_generated": False,
                "waf_type": None,
                "rule_content": None
            }
        }
        
        # Save correlated data
        date_str = datetime.fromisoformat(blocked_data["timestamp"]).strftime("%Y-%m-%d")
        correlated_dir = CORRELATED_DIR / date_str
        correlated_dir.mkdir(parents=True, exist_ok=True)
        
        correlated_file = correlated_dir / f"{request_id}_correlated.json"
        with open(correlated_file, 'w') as f:
            json.dump(correlated, f, indent=2)
        
        logger.info(f"✓ Correlated data saved: {correlated_file}")
        
        # Update rule generation queue
        self.update_rule_queue(request_id, correlated_file, blocked_data)
        
        # Clean up caches
        del self.blocked_cache[request_id]
        del self.zeek_cache[request_id]
        # Note: Keep http_cache as it may be reused
    
    def update_rule_queue(self, request_id: str, correlated_file: Path, blocked_data: dict):
        """Update rule generation queue with correlated data"""
        try:
            date_str = datetime.fromisoformat(blocked_data["timestamp"]).strftime("%Y-%m-%d")
            queue_file = RULE_QUEUE_DIR / f"pending-{date_str}.json"
            
            queue_entries = []
            if queue_file.exists():
                with open(queue_file, 'r') as f:
                    queue_entries = json.load(f)
            
            # Update entry with correlated file path
            for entry in queue_entries:
                if entry.get('request_id') == request_id:
                    entry['correlated_file'] = str(correlated_file)
                    entry['status'] = 'ready_for_rule_generation'
                    break
            
            with open(queue_file, 'w') as f:
                json.dump(queue_entries, f, indent=2)
            
            logger.info(f"Updated rule queue for {request_id}")
        
        except Exception as e:
            logger.error(f"Error updating rule queue: {e}")


def main():
    logger.info("=" * 60)
    logger.info("Starting Correlation Service")
    logger.info("=" * 60)
    logger.info(f"Monitoring Zeek logs: {ZEEK_LOGS_DIR}")
    logger.info(f"Monitoring blocked requests: {BLOCKED_REQUESTS_DIR}")
    logger.info(f"Writing correlated data to: {CORRELATED_DIR}")
    logger.info("=" * 60)
    
    # Create observer and event handler
    event_handler = ZeekLogWatcher()
    # PollingObserver works reliably across bind mounts and Windows Docker
    observer = PollingObserver()
    
    # Watch both directories
    observer.schedule(event_handler, str(ZEEK_LOGS_DIR), recursive=True)
    observer.schedule(event_handler, str(BLOCKED_REQUESTS_DIR), recursive=True)
    
    observer.start()
    logger.info("✓ Correlation service started successfully")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        logger.info("Shutting down correlation service...")
    
    observer.join()


if __name__ == "__main__":
    main()
