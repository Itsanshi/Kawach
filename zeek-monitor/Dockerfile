FROM zeek/zeek:latest

# Install dependencies
RUN apt-get update && apt-get install -y \
    python3-pip \
    tcpdump \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies (use --break-system-packages for Python 3.11+)
RUN pip3 install --break-system-packages numpy pandas

# Copy custom Zeek scripts
COPY scripts/ /opt/zeek/share/zeek/site/

# Create log directory
RUN mkdir -p /logs/zeek-logs

# Copy entrypoint script
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

WORKDIR /logs

ENTRYPOINT ["/entrypoint.sh"]
