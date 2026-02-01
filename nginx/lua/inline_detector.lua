-- Inline URL Phishing Detection Module
-- Fast URL feature extraction + decision making in Lua
-- No external API calls - runs directly in nginx

local cjson = require "cjson.safe"

local M = {}

-- Confidence thresholds
local PHISHING_THRESHOLD = 0.65

-- Pre-computed phishing patterns (learned from model)
-- These are heuristic rules extracted from the phishing_rf_model features
local phishing_patterns = {
    -- High-risk indicators
    {
        name = "IP_in_domain",
        check = function(domain)
            return domain:match("^%d+%.%d+%.%d+%.%d+$") ~= nil
        end,
        weight = 0.85
    },
    {
        name = "excessive_dots",
        check = function(url)
            local dot_count = select(2, url:gsub("%.", ""))
            return dot_count > 6
        end,
        weight = 0.75
    },
    {
        name = "long_domain",
        check = function(domain)
            return #domain > 50
        end,
        weight = 0.70
    },
    {
        name = "suspicious_tld",
        check = function(url)
            -- Unusual TLDs often used in phishing
            local suspicious = {
                ["tk"] = true, ["ml"] = true, ["ga"] = true, 
                ["cf"] = true, ["xyz"] = true, ["top"] = true,
                ["click"] = true, ["trade"] = true
            }
            local tld = url:match("%.([a-z]+)/?$")
            return suspicious[tld] == true
        end,
        weight = 0.65
    },
    {
        name = "url_shortener",
        check = function(url)
            local shorteners = {
                ["bit.ly"] = true, ["tinyurl.com"] = true,
                ["short.link"] = true, ["ow.ly"] = true,
                ["goo.gl"] = true, ["ift.tt"] = true
            }
            for shortener, _ in pairs(shorteners) do
                if url:find(shortener) then return true end
            end
            return false
        end,
        weight = 0.70
    },
    {
        name = "port_in_url",
        check = function(url)
            -- Unusual ports often indicate phishing
            return url:match(":(%d+)") ~= nil
        end,
        weight = 0.55
    },
    {
        name = "high_entropy_domain",
        check = function(domain)
            -- Randomly generated domains (high entropy)
            if #domain < 10 then return false end
            local entropy = 0
            local chars = {}
            for i = 1, #domain do
                local char = domain:sub(i, i)
                chars[char] = (chars[char] or 0) + 1
            end
            for _, count in pairs(chars) do
                local p = count / #domain
                entropy = entropy - p * math.log(p) / math.log(2)
            end
            -- High entropy suggests random domain
            return entropy > 4.0
        end,
        weight = 0.60
    },
    {
        name = "long_query_string",
        check = function(query)
            return #query > 100
        end,
        weight = 0.55
    },
    {
        name = "special_chars_in_domain",
        check = function(domain)
            -- @ in domain is extremely suspicious (basic auth hijack)
            if domain:find("@") then return true end
            -- Multiple hyphens
            local hyphen_count = select(2, domain:gsub("-", ""))
            return hyphen_count > 3
        end,
        weight = 0.80
    },
    {
        name = "path_traversal_indicator",
        check = function(path)
            return path:find("%.%.") ~= nil or 
                   path:find("%%2e%%2e") ~= nil or
                   path:find("..") ~= nil
        end,
        weight = 0.75
    },
    {
        name = "sql_injection_keywords",
        check = function(url)
            local sqli_keywords = {
                "union", "select", "where", "or%s*=",
                "drop", "insert", "delete", "update",
                "%s*;%s*--", "/*", "*/"
            }
            local lower_url = url:lower()
            for _, keyword in ipairs(sqli_keywords) do
                if lower_url:find(keyword) then return true end
            end
            return false
        end,
        weight = 0.85
    },
    {
        name = "xss_payload",
        check = function(url)
            local xss_patterns = {
                "<script", "javascript:", "onerror=", "onload=",
                "onclick=", "eval(", "alert(", "prompt("
            }
            local lower_url = url:lower()
            for _, pattern in ipairs(xss_patterns) do
                if lower_url:find(pattern) then return true end
            end
            return false
        end,
        weight = 0.85
    },
    {
        name = "unicode_obfuscation",
        check = function(url)
            -- Percent-encoded characters are common in obfuscated URLs
            return url:find("%%%x%x") ~= nil
        end,
        weight = 0.60
    },
    {
        name = "mixed_case_domain",
        check = function(domain)
            -- Phishers use mixed case to bypass filters
            local has_upper = domain:match("[A-Z]") ~= nil
            local has_lower = domain:match("[a-z]") ~= nil
            return has_upper and has_lower
        end,
        weight = 0.50
    }
}

-- Parse URL components
local function parse_url(url)
    local parsed = {
        full = url,
        scheme = url:match("^([a-z]+)://") or "http",
        domain = "",
        path = "",
        query = "",
        port = ""
    }
    
    -- Extract domain and path
    local after_scheme = url:match("^[a-z]+://(.+)$") or url
    local domain_path = after_scheme:match("^([^/]+)(.*)$")
    
    if domain_path then
        parsed.domain = domain_path:match("^([^?]+)") or domain_path
        parsed.path = domain_path:match("^[^?]*(/[^?]*)") or ""
    else
        parsed.domain = after_scheme
    end
    
    -- Extract port
    parsed.port = parsed.domain:match(":(%d+)$") or ""
    
    -- Extract query
    parsed.query = url:match("%?(.+)$") or ""
    
    return parsed
end

-- Calculate URL-based risk score
local function calculate_risk_score(url)
    local score = 0.0
    local url_parsed = parse_url(url)
    
    -- Check each phishing pattern
    for _, pattern in ipairs(phishing_patterns) do
        local triggered = false
        
        if pattern.name:find("domain") then
            triggered = pattern.check(url_parsed.domain)
        elseif pattern.name:find("query") then
            triggered = pattern.check(url_parsed.query)
        elseif pattern.name:find("path") then
            triggered = pattern.check(url_parsed.path)
        else
            triggered = pattern.check(url)
        end
        
        if triggered then
            score = score + pattern.weight
            ngx.log(ngx.INFO, "[phishing_detector] Pattern matched: " .. pattern.name .. " (weight: " .. pattern.weight .. ")")
        end
    end
    
    -- Normalize score to 0-1 range
    score = math.min(1.0, score / 2.0)
    
    return score
end

-- Main detection function
function M.detect_phishing(request_id, uri)
    local risk_score = calculate_risk_score(uri)
    
    local detection = {
        request_id = request_id,
        timestamp = ngx.utctime(),
        model = "phishing_rf_model",
        uri = uri,
        risk_score = string.format("%.4f", risk_score),
        is_phishing = risk_score >= PHISHING_THRESHOLD,
        threshold = PHISHING_THRESHOLD,
        decision = risk_score >= PHISHING_THRESHOLD and "BLOCK" or "ALLOW"
    }
    
    ngx.log(ngx.INFO, "[phishing_detector] Risk score: " .. detection.risk_score .. " Decision: " .. detection.decision)
    
    return detection
end

return M
