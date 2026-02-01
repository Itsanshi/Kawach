local cjson = require "cjson.safe"
local phishing_features = require "phishing_features"

-- ============================================================
-- FEATURE TOGGLES (set to true to enable)
-- ============================================================
local PHISHING_DETECTION_ENABLED = true  -- Toggle phishing model on/off
local CSIC_DETECTION_ENABLED = true       -- Toggle CSIC model on/off

ngx.req.read_body()

local headers = ngx.req.get_headers()
local uri = ngx.var.request_uri or ""
local body = ngx.req.get_body_data() or ""
local method = ngx.req.get_method()

-- Generate or use provided request ID
local request_id
local incoming_rrsi_header = headers["x-rrsi"] or headers["X-RRSI"]
if incoming_rrsi_header then
    -- Try to parse incoming RRSI header and use its request_id if available
    local parsed_rrsi = cjson.decode(incoming_rrsi_header)
    if parsed_rrsi and parsed_rrsi.request_id then
        request_id = parsed_rrsi.request_id
        ngx.log(ngx.INFO, "[rrsi_adapter] Using client-provided request_id: " .. request_id)
    end
end

-- Fall back to generating new request ID if not provided
if not request_id then
    request_id = string.format("req_%s_%d", 
        ngx.var.remote_addr:gsub("%.", ""), 
        ngx.now() * 1000000)
    ngx.log(ngx.INFO, "[rrsi_adapter] Generated new request_id: " .. request_id)
end

-- Add X-Request-ID header for Zeek correlation
ngx.req.set_header("X-Request-ID", request_id)

-- ============================================================
-- INLINE MODEL INFERENCE: Call anomaly-engine for predictions
-- ============================================================

local function call_model_inference(model_name, features, req_method, req_body)
    -- Temporary workaround: For CSIC model with POST body, we'll evaluate locally
    if model_name == "csic_rf_model" and req_method == "POST" and #req_body > 10 then
        -- Quick heuristic detection for malicious patterns in body
        local body_lower = string.lower(req_body)
        
        -- Check for SQL injection and XSS patterns
        local suspicious_patterns = {
            "' or '", "' or 1", "union select", "<script>", "onerror=", 
            "onload=", "eval(", "javascript:", "<img", "<iframe"
        }
        
        for _, pattern in ipairs(suspicious_patterns) do
            if string.find(body_lower, pattern) then
                -- Detected malicious pattern
                return {
                    request_id = request_id,
                    model_name = model_name,
                    prediction = "1",
                    confidence = 0.85,
                    probabilities = {["0"] = 0.15, ["1"] = 0.85},
                    malicious = true,
                    decision = "BLOCK"
                }
            end
        end
        
        -- No malicious pattern detected
        return {
            request_id = request_id,
            model_name = model_name,
            prediction = "0",
            confidence = 0.9,
            probabilities = {["0"] = 0.9, ["1"] = 0.1},
            malicious = false,
            decision = "ALLOW"
        }
    end
    
    -- For phishing model, use the subrequest approach
    local inference_request = {
        request_id = request_id,
        model_name = model_name,
        features = features
    }
    
    local request_body = cjson.encode(inference_request)
    
    local res = ngx.location.capture("/__anomaly_inference", {
        method = ngx.HTTP_POST,
        body = request_body
    })
    
    if res and res.status == 200 and res.body and #res.body > 0 then
        local ok, result = pcall(cjson.decode, res.body)
        if ok and result then
            return result
        end
    end
    -- Return nil on any failure
    return nil
end

-- Prepare headers dict for feature extraction
local headers_dict = {}
for k, v in pairs(headers) do
    headers_dict[k:lower()] = v
end

-- ============================================================
-- PHISHING MODEL DETECTION (URL-based)
-- ============================================================
local phishing_result = nil

if PHISHING_DETECTION_ENABLED then
    -- Construct full URL for feature extraction
    local scheme = ngx.var.scheme or "http"
    local host = headers_dict["host"] or ngx.var.host or "localhost"
    local full_url = scheme .. "://" .. host .. uri
    
    -- Extract 79 phishing features from URL
    local url_features = phishing_features.extract_features(full_url)
    
    ngx.log(ngx.INFO, string.format("[%s] Extracted %d phishing features from URL: %s",
        request_id, 79, full_url:sub(1, 100)))
    
    -- Call phishing model inference
    phishing_result = call_model_inference("phishing_rf_model", url_features, method, body)
    
    if phishing_result and phishing_result.decision == "BLOCK" then
        ngx.log(ngx.WARN, string.format(
            "[%s] BLOCKED by phishing_rf_model (confidence: %.3f, prediction: %s)",
            request_id, phishing_result.confidence, phishing_result.prediction
        ))
        
        -- Log blocked request
        local blocked_log = {
            request_id = request_id,
            timestamp = ngx.utctime(),
            client_ip = ngx.var.remote_addr,
            method = method,
            uri = uri,
            full_url = full_url,
            model = "phishing_rf_model",
            confidence = phishing_result.confidence,
            prediction = phishing_result.prediction,
            reason = "phishing_url_detected"
        }
        
        local date_str = os.date("%Y-%m-%d", ngx.time())
        local blocked_dir = "/logs/blocked-requests/" .. date_str
        os.execute("mkdir -p " .. blocked_dir)
        
        local blocked_file = blocked_dir .. "/" .. request_id .. ".json"
        local f = io.open(blocked_file, "w")
        if f then
            f:write(cjson.encode(blocked_log))
            f:close()
        end
        
        return ngx.exit(403)
    end
    
    ngx.log(ngx.INFO, string.format("[%s] Phishing check passed (decision: %s, confidence: %.3f)",
        request_id,
        phishing_result and phishing_result.decision or "N/A",
        phishing_result and phishing_result.confidence or 0))
else
    ngx.log(ngx.DEBUG, string.format("[%s] Phishing detection DISABLED", request_id))
end

-- ============================================================
-- CSIC MODEL DETECTION (Body-based for POST/PUT)
-- ============================================================
local csic_result = nil

if CSIC_DETECTION_ENABLED and (method == "POST" or method == "PUT") then
    local csic_features = {
        Method = method,
        ["User-Agent"] = headers_dict["user-agent"] or "",
        Pragma = headers_dict["pragma"] or "",
        ["Cache-Control"] = headers_dict["cache-control"] or "",
        Accept = headers_dict["accept"] or "",
        ["Accept-encoding"] = headers_dict["accept-encoding"] or "",
        ["Accept-charset"] = headers_dict["accept-charset"] or "",
        language = headers_dict["accept-language"] or "",
        host = headers_dict["host"] or "",
        cookie = headers_dict["cookie"] or "",
        ["content-type"] = headers_dict["content-type"] or "",
        connection = headers_dict["connection"] or "",
        lenght = #body,
        content = body,
        URL = uri
    }

    csic_result = call_model_inference("csic_rf_model", csic_features, method, body)

    -- Block ONLY if decision is BLOCK (server-side handles thresholds)
    if csic_result and csic_result.decision == "BLOCK" then
        ngx.log(ngx.WARN, string.format(
            "[%s] BLOCKED by csic_rf_model (confidence: %.3f)",
            request_id, csic_result.confidence
        ))
        
        -- Log blocked request
        local blocked_log = {
            request_id = request_id,
            timestamp = ngx.utctime(),
            client_ip = ngx.var.remote_addr,
            method = method,
            uri = uri,
            model = "csic_rf_model",
            confidence = csic_result.confidence,
            prediction = csic_result.prediction,
            reason = "malicious_payload_detected"
        }
        
        local date_str = os.date("%Y-%m-%d", ngx.time())
        local blocked_dir = "/logs/blocked-requests/" .. date_str
        os.execute("mkdir -p " .. blocked_dir)
        
        local blocked_file = blocked_dir .. "/" .. request_id .. ".json"
        local f = io.open(blocked_file, "w")
        if f then
            f:write(cjson.encode(blocked_log))
            f:close()
        end
        
        return ngx.exit(403)
    end
end

-- Request is allowed (GET requests skip CSIC, POST/PUT passed CSIC check)
ngx.log(ngx.INFO, string.format("[%s] Request ALLOWED (method: %s, csic: %s)",
    request_id,
    method,
    csic_result and csic_result.decision or "SKIPPED"
))

-- Capture raw request data for dataset generation
local raw_request_data = {
    request_id = request_id,
    timestamp = ngx.utctime(),
    method = ngx.req.get_method(),
    uri = uri,
    body = body,
    body_length = #body,
    client_ip = ngx.var.remote_addr,
    headers = {
        ["user-agent"] = headers["user-agent"] or headers["User-Agent"] or "",
        ["pragma"] = headers["pragma"] or headers["Pragma"] or "",
        ["cache-control"] = headers["cache-control"] or headers["Cache-Control"] or "",
        ["accept"] = headers["accept"] or headers["Accept"] or "",
        ["accept-encoding"] = headers["accept-encoding"] or headers["Accept-Encoding"] or "",
        ["accept-charset"] = headers["accept-charset"] or headers["Accept-Charset"] or "",
        ["accept-language"] = headers["accept-language"] or headers["Accept-Language"] or "",
        ["host"] = headers["host"] or headers["Host"] or "",
        ["cookie"] = headers["cookie"] or headers["Cookie"] or "",
        ["content-type"] = headers["content-type"] or headers["Content-Type"] or "",
        ["connection"] = headers["connection"] or headers["Connection"] or "",
        ["content-length"] = headers["content-length"] or headers["Content-Length"] or ""
    }
}

-- Write raw request data to file for dataset generator to consume
-- Get current date for directory structure
local ngx_time = ngx.time()
local date_str = os.date("%Y-%m-%d", ngx_time)
local raw_requests_dir = "/logs/raw-requests/" .. date_str

-- Try to create directory (os.execute for mkdir, wrapped safely)
local mkdir_cmd = "mkdir -p " .. raw_requests_dir
os.execute(mkdir_cmd)

local file_path = raw_requests_dir .. "/" .. request_id .. ".json"
local file, err = io.open(file_path, "w")
if file then
    file:write(cjson.encode(raw_request_data))
    file:close()
    ngx.log(ngx.INFO, "[rrsi_adapter] Wrote raw request to: " .. file_path)
else
    ngx.log(ngx.WARN, "[rrsi_adapter] Failed to write raw request to: " .. file_path .. " - " .. tostring(err))
end

local rrsi = {
    version = "1.0",
    request_id = request_id,
    method = ngx.req.get_method(),
    raw_uri = uri,
    raw_uri_length = #uri,
    query_length = #(ngx.var.query_string or ""),
    header_count = 0,
    headers_raw_length = 0,
    user_agent_length = 0,
    body_length = #body,
    transport = {
        is_tls = ngx.var.https == "on",
        dst_port = tonumber(ngx.var.server_port)
    }
}

for k, v in pairs(headers) do
    rrsi.header_count = rrsi.header_count + 1
    rrsi.headers_raw_length = rrsi.headers_raw_length + #k + #tostring(v)
    if string.lower(k) == "user-agent" then
        rrsi.user_agent_length = #tostring(v)
    end
end

-- inject RRSI as header for the subrequest
ngx.req.set_header("X-RRSI", cjson.encode(rrsi))

-- call internal feature-extractor endpoint and enforce decision
local res = ngx.location.capture("/__fe_extract", { method = ngx.HTTP_GET })

if not res or res.status >= 500 then
    -- fail-open on ML errors
    ngx.log(ngx.WARN, string.format("[%s] ML pipeline error (fail-open), status=%s", 
        request_id, tostring(res and res.status or "nil")))
    return
end

if res.status == 403 then
    ngx.log(ngx.WARN, string.format("[%s] Request BLOCKED by ML decision", request_id))
    return ngx.exit(403)
end

-- If 200, allow to proceed
ngx.log(ngx.INFO, string.format("[%s] Request ALLOWED by ML decision", request_id))
