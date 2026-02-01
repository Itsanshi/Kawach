FROM openresty/openresty:1.25.3.1-0-alpine

# Ensure lua directory exists (mounted at runtime)
RUN mkdir -p /etc/nginx/lua

# Pre-create logs directories for data capture
RUN mkdir -p /logs/raw-requests /logs/datasets /logs/zeek-logs

# Use project nginx config
COPY nginx.conf /usr/local/openresty/nginx/conf/nginx.conf
