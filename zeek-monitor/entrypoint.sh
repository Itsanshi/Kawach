#!/bin/bash

echo "Starting Zeek monitor in passive mode..."
echo "Monitoring interface: eth0"
echo "Logs will be written to: /logs/zeek-logs/"

# Set JSON output and log directory
export ZEEK_LOG_DIR=/logs/zeek-logs
export ZEEK_DEFAULT_LOG_FORMAT=json
mkdir -p "$ZEEK_LOG_DIR"

# Write logs directly into the mounted zeek-logs directory
cd "$ZEEK_LOG_DIR"

# Start Zeek in live capture mode with custom scripts
zeek -i eth0 \
    -C \
    -b \
    policy/tuning/json-logs \
    /opt/zeek/share/zeek/site/http-request-id-extractor.zeek \
    /opt/zeek/share/zeek/site/flow-features-logger.zeek \
    /opt/zeek/share/zeek/site/blocked-request-tagger.zeek

# Keep container running
tail -f /dev/null
