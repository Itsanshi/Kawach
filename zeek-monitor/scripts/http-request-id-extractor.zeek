##! HTTP Request ID Extractor
##! Extracts X-Request-ID header from HTTP requests for correlation with inline ML pipeline

@load base/protocols/http

module HTTPRequestID;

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
        status_code: count &log &optional;
        response_body_len: count &log &optional;
    };

    global request_id_map: table[string] of string &create_expire=5min;
}

redef record HTTP::Info += {
    extracted_request_id: string &optional;
};

event zeek_init() {
    Log::create_stream(HTTPRequestID::LOG, [$columns=Info, $path="http-request-id"]);
}

event http_header(c: connection, is_orig: bool, name: string, value: string) {
    if (!is_orig)
        return;

    if (name == "X-REQUEST-ID" || name == "X-Request-ID" || name == "x-request-id") {
        if (c$http?$extracted_request_id)
            return;
        
        c$http$extracted_request_id = value;
        request_id_map[c$uid] = value;
        
        print fmt("Extracted Request ID: %s for connection %s", value, c$uid);
    }
}

event http_request(c: connection, method: string, original_URI: string, 
                   unescaped_URI: string, version: string) {
    if (!c$http?$extracted_request_id && c$uid in request_id_map) {
        c$http$extracted_request_id = request_id_map[c$uid];
    }
}

event http_reply(c: connection, version: string, code: count, reason: string) {
    if (!c$http?$extracted_request_id)
        return;

    local info: Info = [
        $ts=network_time(),
        $uid=c$uid,
        $id=c$id,
        $request_id=c$http$extracted_request_id
    ];

    if (c$http?$method)
        info$method = c$http$method;
    if (c$http?$host)
        info$host = c$http$host;
    if (c$http?$uri)
        info$uri = c$http$uri;
    if (c$http?$user_agent)
        info$user_agent = c$http$user_agent;
    
    info$status_code = code;
    
    if (c$http?$response_body_len)
        info$response_body_len = c$http$response_body_len;

    Log::write(HTTPRequestID::LOG, info);
}
