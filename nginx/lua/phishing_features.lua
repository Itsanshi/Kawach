-- Phishing URL Feature Extraction Module
-- Computes 79 features required by phishing_rf_model

local M = {}

-- ============================================================
-- HELPER FUNCTIONS
-- ============================================================

-- Count occurrences of a character in a string
local function count_char(str, char)
    local count = 0
    for _ in str:gmatch(char) do
        count = count + 1
    end
    return count
end

-- Count digits in a string
local function count_digits(str)
    local count = 0
    for _ in str:gmatch("%d") do
        count = count + 1
    end
    return count
end

-- Count letters in a string
local function count_letters(str)
    local count = 0
    for _ in str:gmatch("%a") do
        count = count + 1
    end
    return count
end

-- Count vowels in a string
local function count_vowels(str)
    local count = 0
    local lower = str:lower()
    for c in lower:gmatch(".") do
        if c == 'a' or c == 'e' or c == 'i' or c == 'o' or c == 'u' then
            count = count + 1
        end
    end
    return count
end

-- Count special characters (non-alphanumeric)
local function count_special_chars(str)
    local count = 0
    for c in str:gmatch(".") do
        if not c:match("%w") then
            count = count + 1
        end
    end
    return count
end

-- Count delimiters (., -, _, /)
local function count_delimiters(str)
    local count = 0
    for c in str:gmatch(".") do
        if c == '.' or c == '-' or c == '_' or c == '/' then
            count = count + 1
        end
    end
    return count
end

-- Split string by delimiter
local function split(str, delimiter)
    local result = {}
    local pattern = string.format("([^%s]+)", delimiter)
    for token in str:gmatch(pattern) do
        table.insert(result, token)
    end
    return result
end

-- Get longest token length from a list
local function longest_token_len(tokens)
    local max_len = 0
    for _, token in ipairs(tokens) do
        if #token > max_len then
            max_len = #token
        end
    end
    return max_len
end

-- Get average token length
local function avg_token_len(tokens)
    if #tokens == 0 then return 0 end
    local total = 0
    for _, token in ipairs(tokens) do
        total = total + #token
    end
    return total / #tokens
end

-- Calculate Shannon entropy
local function entropy(str)
    if not str or #str == 0 then return 0 end
    
    local freq = {}
    for c in str:gmatch(".") do
        freq[c] = (freq[c] or 0) + 1
    end
    
    local ent = 0
    local len = #str
    for _, count in pairs(freq) do
        local p = count / len
        ent = ent - p * math.log(p) / math.log(2)
    end
    return ent
end

-- Check if string looks like IP address
local function is_ip_address(str)
    local parts = split(str, ".")
    if #parts ~= 4 then return false end
    for _, part in ipairs(parts) do
        local num = tonumber(part)
        if not num or num < 0 or num > 255 then
            return false
        end
    end
    return true
end

-- Calculate longest digit/letter sequence
local function longest_digit_sequence(str)
    local max_len = 0
    local current_len = 0
    for c in str:gmatch(".") do
        if c:match("%d") then
            current_len = current_len + 1
            if current_len > max_len then
                max_len = current_len
            end
        else
            current_len = 0
        end
    end
    return max_len
end

local function longest_letter_sequence(str)
    local max_len = 0
    local current_len = 0
    for c in str:gmatch(".") do
        if c:match("%a") then
            current_len = current_len + 1
            if current_len > max_len then
                max_len = current_len
            end
        else
            current_len = 0
        end
    end
    return max_len
end

-- Character Continuity Rate
local function character_continuity_rate(str)
    if #str < 2 then return 0 end
    local continuity = 0
    local prev_type = nil
    
    for c in str:gmatch(".") do
        local curr_type
        if c:match("%d") then
            curr_type = "digit"
        elseif c:match("%a") then
            curr_type = "letter"
        else
            curr_type = "special"
        end
        
        if prev_type == curr_type then
            continuity = continuity + 1
        end
        prev_type = curr_type
    end
    
    return continuity / (#str - 1)
end

-- Sensitive words check
local SENSITIVE_WORDS = {
    "login", "signin", "account", "banking", "secure", "verify", 
    "update", "confirm", "password", "paypal", "ebay", "amazon",
    "microsoft", "apple", "google", "facebook", "admin", "wallet",
    "credential", "suspend", "unusual", "activity", "locked"
}

local function has_sensitive_word(str)
    local lower = str:lower()
    for _, word in ipairs(SENSITIVE_WORDS) do
        if lower:find(word) then
            return 1
        end
    end
    return 0
end

-- ============================================================
-- MAIN FEATURE EXTRACTION
-- ============================================================

function M.extract_features(url)
    local features = {}
    
    -- Parse URL components
    local protocol, rest = url:match("^(%w+)://(.+)$")
    if not protocol then
        rest = url
        protocol = "http"
    end
    
    -- Split host and path
    local host_and_path = rest or ""
    local host, path_and_query = host_and_path:match("^([^/]+)(.*)$")
    host = host or ""
    path_and_query = path_and_query or ""
    
    -- Split path and query
    local path, query = path_and_query:match("^([^?]*)%??(.*)$")
    path = path or ""
    query = query or ""
    
    -- Extract domain (host without port)
    local domain = host:match("^([^:]+)") or host
    
    -- Split path into directory and filename
    local dir_path = ""
    local filename = ""
    local extension = ""
    
    local last_slash = path:match(".*/()")
    if last_slash then
        dir_path = path:sub(1, last_slash - 1)
        filename = path:sub(last_slash)
    else
        filename = path
    end
    
    -- Extract extension
    extension = filename:match("%.([^%.]+)$") or ""
    
    -- Domain tokens
    local domain_tokens = split(domain, ".")
    local path_tokens = split(path, "/")
    
    -- TLD (last domain token)
    local tld = domain_tokens[#domain_tokens] or ""
    
    -- ============================================================
    -- COMPUTE ALL 79 FEATURES
    -- ============================================================
    
    -- 1. Querylength
    features["Querylength"] = #query
    
    -- 2. domain_token_count
    features["domain_token_count"] = #domain_tokens
    
    -- 3. path_token_count
    features["path_token_count"] = #path_tokens
    
    -- 4. avgdomaintokenlen
    features["avgdomaintokenlen"] = avg_token_len(domain_tokens)
    
    -- 5. longdomaintokenlen
    features["longdomaintokenlen"] = longest_token_len(domain_tokens)
    
    -- 6. avgpathtokenlen
    features["avgpathtokenlen"] = avg_token_len(path_tokens)
    
    -- 7. tld (encoded as length for numeric feature)
    features["tld"] = #tld
    
    -- 8. charcompvowels (vowel ratio)
    local total_chars = #url
    features["charcompvowels"] = total_chars > 0 and count_vowels(url) / total_chars or 0
    
    -- 9. charcompace (special char ratio - "ace" likely typo for "space" or special)
    features["charcompace"] = total_chars > 0 and count_special_chars(url) / total_chars or 0
    
    -- 10-14. ldl (longest digit length) variants
    features["ldl_url"] = longest_digit_sequence(url)
    features["ldl_domain"] = longest_digit_sequence(domain)
    features["ldl_path"] = longest_digit_sequence(path)
    features["ldl_filename"] = longest_digit_sequence(filename)
    features["ldl_getArg"] = longest_digit_sequence(query)
    
    -- 15-19. dld (longest letter sequence) variants - "dld" likely means this
    features["dld_url"] = longest_letter_sequence(url)
    features["dld_domain"] = longest_letter_sequence(domain)
    features["dld_path"] = longest_letter_sequence(path)
    features["dld_filename"] = longest_letter_sequence(filename)
    features["dld_getArg"] = longest_letter_sequence(query)
    
    -- 20-26. Length features
    features["urlLen"] = #url
    features["domainlength"] = #domain
    features["pathLength"] = #path
    features["subDirLen"] = #dir_path
    features["fileNameLen"] = #filename
    features["this.fileExtLen"] = #extension
    features["ArgLen"] = #query
    
    -- 27-32. Ratio features
    features["pathurlRatio"] = #url > 0 and #path / #url or 0
    features["ArgUrlRatio"] = #url > 0 and #query / #url or 0
    features["argDomanRatio"] = #domain > 0 and #query / #domain or 0
    features["domainUrlRatio"] = #url > 0 and #domain / #url or 0
    features["pathDomainRatio"] = #domain > 0 and #path / #domain or 0
    features["argPathRatio"] = #path > 0 and #query / #path or 0
    
    -- 33. executable (ends with executable extension)
    local exec_exts = {exe=1, bat=1, cmd=1, msi=1, scr=1, com=1, pif=1, js=1, vbs=1}
    features["executable"] = exec_exts[extension:lower()] and 1 or 0
    
    -- 34. isPortEighty
    local port = host:match(":(%d+)$")
    features["isPortEighty"] = (not port or port == "80" or port == "443") and 1 or 0
    
    -- 35. NumberofDotsinURL
    features["NumberofDotsinURL"] = count_char(url, "%.")
    
    -- 36. ISIpAddressInDomainName
    features["ISIpAddressInDomainName"] = is_ip_address(domain) and 1 or 0
    
    -- 37. CharacterContinuityRate
    features["CharacterContinuityRate"] = character_continuity_rate(url)
    
    -- 38. LongestVariableValue
    local max_arg_len = 0
    for val in query:gmatch("=([^&]*)") do
        if #val > max_arg_len then max_arg_len = #val end
    end
    features["LongestVariableValue"] = max_arg_len
    
    -- 39-44. Digit counts
    features["URL_DigitCount"] = count_digits(url)
    features["host_DigitCount"] = count_digits(host)
    features["Directory_DigitCount"] = count_digits(dir_path)
    features["File_name_DigitCount"] = count_digits(filename)
    features["Extension_DigitCount"] = count_digits(extension)
    features["Query_DigitCount"] = count_digits(query)
    
    -- 45-50. Letter counts
    features["URL_Letter_Count"] = count_letters(url)
    features["host_letter_count"] = count_letters(host)
    features["Directory_LetterCount"] = count_letters(dir_path)
    features["Filename_LetterCount"] = count_letters(filename)
    features["Extension_LetterCount"] = count_letters(extension)
    features["Query_LetterCount"] = count_letters(query)
    
    -- 51-55. Longest word/token length
    features["LongestPathTokenLength"] = longest_token_len(path_tokens)
    features["Domain_LongestWordLength"] = longest_token_len(domain_tokens)
    features["Path_LongestWordLength"] = longest_token_len(split(path, "[%-_/]"))
    features["sub-Directory_LongestWordLength"] = longest_token_len(split(dir_path, "[%-_/]"))
    local arg_tokens = split(query, "[=&]")
    features["Arguments_LongestWordLength"] = longest_token_len(arg_tokens)
    
    -- 56. URL_sensitiveWord
    features["URL_sensitiveWord"] = has_sensitive_word(url)
    
    -- 57. URLQueries_variable (number of query parameters)
    local query_param_count = 0
    for _ in query:gmatch("=") do
        query_param_count = query_param_count + 1
    end
    features["URLQueries_variable"] = query_param_count
    
    -- 58-60. Special char / delimiter counts
    features["spcharUrl"] = count_special_chars(url)
    features["delimeter_Domain"] = count_delimiters(domain)
    features["delimeter_path"] = count_delimiters(path)
    features["delimeter_Count"] = count_delimiters(url)
    
    -- 61-66. Number rate (digit ratio)
    features["NumberRate_URL"] = #url > 0 and count_digits(url) / #url or 0
    features["NumberRate_Domain"] = #domain > 0 and count_digits(domain) / #domain or 0
    features["NumberRate_DirectoryName"] = #dir_path > 0 and count_digits(dir_path) / #dir_path or 0
    features["NumberRate_FileName"] = #filename > 0 and count_digits(filename) / #filename or 0
    features["NumberRate_Extension"] = #extension > 0 and count_digits(extension) / #extension or 0
    features["NumberRate_AfterPath"] = #query > 0 and count_digits(query) / #query or 0
    
    -- 67-72. Symbol counts
    features["SymbolCount_URL"] = count_special_chars(url)
    features["SymbolCount_Domain"] = count_special_chars(domain)
    features["SymbolCount_Directoryname"] = count_special_chars(dir_path)
    features["SymbolCount_FileName"] = count_special_chars(filename)
    features["SymbolCount_Extension"] = count_special_chars(extension)
    features["SymbolCount_Afterpath"] = count_special_chars(query)
    
    -- 73-78. Entropy
    features["Entropy_URL"] = entropy(url)
    features["Entropy_Domain"] = entropy(domain)
    features["Entropy_DirectoryName"] = entropy(dir_path)
    features["Entropy_Filename"] = entropy(filename)
    features["Entropy_Extension"] = entropy(extension)
    features["Entropy_Afterpath"] = entropy(query)
    
    return features
end

return M
