##! Blocked Request Tagger
##! Tags requests that were blocked by the ML pipeline (HTTP 403 responses)
##! Writes to a separate log for rule generation and admin review

@load base/protocols/http

module BlockedRequestTagger;

export {
    redef enum Log::ID += { LOG };

    type Info: record {
        ts: time &log;
        uid: string &log;
        id: conn_id &log;
        request_id: string &log &optional;
        method: string &log &optional;
        host: string &log &optional;
        uri: string &log &optional;
        user_agent: string &log &optional;
        status_code: count &log;
        referrer: string &log &optional;
        blocked_reason: string &log &optional;
    };

    global blocked_request_ids: set[string] &create_expire=10min;
}

event zeek_init() {
    Log::create_stream(BlockedRequestTagger::LOG, [$columns=Info, $path="blocked-requests"]);
}

# Track request IDs
global request_id_map: table[string] of string &create_expire=5min;

event http_header(c: connection, is_orig: bool, name: string, value: string) {
    if (!is_orig)
        return;

    if (name == "X-REQUEST-ID" || name == "X-Request-ID" || name == "x-request-id") {
        request_id_map[c$uid] = value;
    }
}

event http_reply(c: connection, version: string, code: count, reason: string) {
    # Only log blocked requests (403 Forbidden)
    if (code != 403)
        return;
    
    local info: Info = [
        $ts = network_time(),
        $uid = c$uid,
        $id = c$id,
        $status_code = code
    ];

    if (c$uid in request_id_map) {
        info$request_id = request_id_map[c$uid];
        add blocked_request_ids[request_id_map[c$uid]];
    }
    
    if (c$http?$method)
        info$method = c$http$method;
    if (c$http?$host)
        info$host = c$http$host;
    if (c$http?$uri)
        info$uri = c$http$uri;
    if (c$http?$user_agent)
        info$user_agent = c$http$user_agent;
    if (c$http?$referrer)
        info$referrer = c$http$referrer;
    
    info$blocked_reason = "ML_ANOMALY_DETECTION";

    Log::write(BlockedRequestTagger::LOG, info);
    
    local req_id = (info?$request_id) ? info$request_id : "unknown";
    print fmt("BLOCKED REQUEST: %s - %s %s%s (Status: %d)", 
              req_id, info$method, info$host, info$uri, code);
}
