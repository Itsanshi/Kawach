"""
Inline Feature Extraction for Real-time ML Model Inference
Extracts features from HTTP requests for phishing_rf_model (URL) and csic_rf_model (headers/body)
"""

import math
import re
from typing import Dict, Any
from urllib.parse import urlparse, parse_qs
import logging

logger = logging.getLogger(__name__)

# ============================================================
# CSIC Label Encoders (mapping string values to integers)
# Based on the CSIC dataset categories
# ============================================================
CSIC_ENCODERS = {
    'Method': {'GET': 0, 'POST': 1, 'HEAD': 2, 'PUT': 3, 'DELETE': 4, 'PATCH': 5, 'OPTIONS': 6},
    'User-Agent': {
        'Mozilla': 0, 'Opera': 1, 'Safari': 2, 'Chrome': 3, 
        'Firefox': 4, 'Konqueror': 5, 'MSIE': 6, 'Other': 7
    },
    'connection': {'close': 0, 'keep-alive': 1, 'upgrade': 2, 'Other': 3},
    # Additional headers get mapped to presence (0/1) or simplified versions
}


class URLFeatureExtractor:
    """Extract features from URL for phishing_rf_model (85 features)"""
    
    @staticmethod
    def extract(uri: str) -> Dict[str, Any]:
        """
        Extract all 85 URL features for phishing detection
        
        Args:
            uri: Request URI (path + query)
            
        Returns:
            Dictionary with all URL features
        """
        try:
            # Parse URL
            parsed = urlparse(uri)
            domain = parsed.netloc or ""
            path = parsed.path or ""
            query = parsed.query or ""
            
            # Reconstruct full URL (might not have scheme/domain, so use as-is)
            full_url = uri
            
            features = {}
            
            # ============================================
            # Basic Length Features
            # ============================================
            features['Querylength'] = len(query)
            features['urlLen'] = len(full_url)
            features['domainlength'] = len(domain)
            features['pathLength'] = len(path)
            features['ArgLen'] = len(query)
            
            # ============================================
            # Token Count Features
            # ============================================
            domain_tokens = domain.split('.')
            path_tokens = [t for t in path.split('/') if t]
            query_tokens = query.split('&') if query else []
            
            features['domain_token_count'] = len(domain_tokens)
            features['path_token_count'] = len(path_tokens)
            
            # ============================================
            # Token Length Statistics
            # ============================================
            if domain_tokens:
                domain_token_lengths = [len(t) for t in domain_tokens]
                features['avgdomaintokenlen'] = sum(domain_token_lengths) / len(domain_token_lengths)
                features['longdomaintokenlen'] = max(domain_token_lengths)
            else:
                features['avgdomaintokenlen'] = 0
                features['longdomaintokenlen'] = 0
            
            if path_tokens:
                path_token_lengths = [len(t) for t in path_tokens]
                features['avgpathtokenlen'] = sum(path_token_lengths) / len(path_token_lengths)
                features['LongestPathTokenLength'] = max(path_token_lengths)
            else:
                features['avgpathtokenlen'] = 0
                features['LongestPathTokenLength'] = 0
            
            # ============================================
            # Structural Features
            # ============================================
            features['subDirLen'] = len(path) - len(path.rstrip('/'))
            features['fileNameLen'] = len(path.split('/')[-1]) if path else 0
            features['this.fileExtLen'] = len(path.split('.')[-1]) if '.' in path else 0
            
            # ============================================
            # Ratio Features
            # ============================================
            safe_div = lambda a, b: a / b if b > 0 else 0
            features['pathurlRatio'] = safe_div(len(path), len(full_url))
            features['ArgUrlRatio'] = safe_div(len(query), len(full_url))
            features['argDomanRatio'] = safe_div(len(query), len(domain))
            features['domainUrlRatio'] = safe_div(len(domain), len(full_url))
            features['pathDomainRatio'] = safe_div(len(path), len(domain))
            features['argPathRatio'] = safe_div(len(query), len(path)) if path else 0
            
            # ============================================
            # Character Composition Features
            # ============================================
            vowels = sum(1 for c in full_url.lower() if c in 'aeiou')
            features['charcompvowels'] = safe_div(vowels, len(full_url))
            
            # Count special characters
            special_chars = sum(1 for c in full_url if not c.isalnum() and c not in '.-_')
            features['charcompace'] = safe_div(special_chars, len(full_url))
            
            # ============================================
            # TLD Feature
            # ============================================
            tld = domain.split('.')[-1] if '.' in domain else domain
            features['tld'] = tld
            
            # ============================================
            # Digit Count Features
            # ============================================
            url_digits = sum(1 for c in full_url if c.isdigit())
            host_digits = sum(1 for c in domain if c.isdigit())
            dir_digits = sum(1 for c in path if c.isdigit())
            
            features['URL_DigitCount'] = url_digits
            features['host_DigitCount'] = host_digits
            features['Directory_DigitCount'] = dir_digits
            features['File_name_DigitCount'] = sum(1 for c in path.split('/')[-1] if c.isdigit())
            features['Extension_DigitCount'] = sum(1 for c in path.split('.')[-1] if c.isdigit())
            features['Query_DigitCount'] = sum(1 for c in query if c.isdigit())
            
            # ============================================
            # Letter Count Features
            # ============================================
            url_letters = sum(1 for c in full_url if c.isalpha())
            features['URL_Letter_Count'] = url_letters
            features['host_letter_count'] = sum(1 for c in domain if c.isalpha())
            features['Directory_LetterCount'] = sum(1 for c in path if c.isalpha())
            features['Filename_LetterCount'] = sum(1 for c in path.split('/')[-1] if c.isalpha())
            features['Extension_LetterCount'] = sum(1 for c in path.split('.')[-1] if c.isalpha())
            features['Query_LetterCount'] = sum(1 for c in query if c.isalpha())
            
            # ============================================
            # Special Character Features
            # ============================================
            features['spcharUrl'] = special_chars
            features['delimeter_Domain'] = domain.count('.')
            features['delimeter_path'] = path.count('/')
            features['delimeter_Count'] = domain.count('.') + path.count('/')
            
            # ============================================
            # Longest Word Features
            # ============================================
            def longest_word_length(text):
                words = re.split(r'[^a-zA-Z0-9]+', text)
                return max([len(w) for w in words]) if words else 0
            
            features['Domain_LongestWordLength'] = longest_word_length(domain)
            features['Path_LongestWordLength'] = longest_word_length(path)
            features['sub-Directory_LongestWordLength'] = longest_word_length(path)
            features['Arguments_LongestWordLength'] = longest_word_length(query)
            
            # ============================================
            # Rate Features
            # ============================================
            features['NumberRate_URL'] = safe_div(url_digits, len(full_url))
            features['NumberRate_Domain'] = safe_div(host_digits, len(domain))
            features['NumberRate_DirectoryName'] = safe_div(dir_digits, len(path))
            features['NumberRate_FileName'] = safe_div(
                features['File_name_DigitCount'],
                features['fileNameLen']
            )
            features['NumberRate_Extension'] = safe_div(
                features['Extension_DigitCount'],
                features['this.fileExtLen']
            )
            features['NumberRate_AfterPath'] = safe_div(
                features['Query_DigitCount'],
                len(query)
            )
            
            # ============================================
            # Symbol Count Features
            # ============================================
            def count_symbols(text):
                return sum(1 for c in text if not c.isalnum())
            
            features['SymbolCount_URL'] = count_symbols(full_url)
            features['SymbolCount_Domain'] = count_symbols(domain)
            features['SymbolCount_Directoryname'] = count_symbols(path)
            features['SymbolCount_FileName'] = count_symbols(path.split('/')[-1])
            features['SymbolCount_Extension'] = count_symbols(path.split('.')[-1])
            features['SymbolCount_Afterpath'] = count_symbols(query)
            
            # ============================================
            # Entropy Features
            # ============================================
            def shannon_entropy(text):
                if not text:
                    return 0
                freq = {}
                for c in text:
                    freq[c] = freq.get(c, 0) + 1
                entropy = 0
                for count in freq.values():
                    p = count / len(text)
                    entropy -= p * math.log2(p)
                return entropy
            
            features['Entropy_URL'] = shannon_entropy(full_url)
            features['Entropy_Domain'] = shannon_entropy(domain)
            features['Entropy_DirectoryName'] = shannon_entropy(path)
            features['Entropy_Filename'] = shannon_entropy(path.split('/')[-1])
            features['Entropy_Extension'] = shannon_entropy(path.split('.')[-1])
            features['Entropy_Afterpath'] = shannon_entropy(query)
            
            # ============================================
            # Pattern Detection Features
            # ============================================
            features['executable'] = 1 if path.endswith(('.exe', '.bat', '.cmd', '.com')) else 0
            features['isPortEighty'] = 1 if ':80' in domain or ':443' in domain else 0
            features['NumberofDotsinURL'] = full_url.count('.')
            
            # Check if IP in domain
            ip_pattern = r'\d+\.\d+\.\d+\.\d+'
            features['ISIpAddressInDomainName'] = 1 if re.search(ip_pattern, domain) else 0
            
            # ============================================
            # Longest Digit/Char Length Features
            # ============================================
            def longest_digit_sequence(text):
                matches = re.findall(r'\d+', text)
                return max([len(m) for m in matches]) if matches else 0
            
            features['ldl_url'] = longest_digit_sequence(full_url)
            features['ldl_domain'] = longest_digit_sequence(domain)
            features['ldl_path'] = longest_digit_sequence(path)
            features['ldl_filename'] = longest_digit_sequence(path.split('/')[-1])
            features['ldl_getArg'] = longest_digit_sequence(query)
            
            # ============================================
            # Digit Length Difference Features
            # ============================================
            def digit_length_diff(text):
                matches = re.findall(r'\d+', text)
                if len(matches) < 2:
                    return 0
                lengths = [len(m) for m in matches]
                return max(lengths) - min(lengths)
            
            features['dld_url'] = digit_length_diff(full_url)
            features['dld_domain'] = digit_length_diff(domain)
            features['dld_path'] = digit_length_diff(path)
            features['dld_filename'] = digit_length_diff(path.split('/')[-1])
            features['dld_getArg'] = digit_length_diff(query)
            
            # ============================================
            # Obfuscation Detection
            # ============================================
            percent_encoded = len(re.findall(r'%[0-9A-Fa-f]{2}', full_url))
            features['CharacterContinuityRate'] = safe_div(
                sum(1 for c in full_url if c.isalnum()),
                len(full_url)
            )
            features['URL_Type_obf_Type'] = percent_encoded
            
            # ============================================
            # Query & Keyword Features
            # ============================================
            features['URLQueries_variable'] = len(query_tokens) if query_tokens else 0
            features['URL_sensitiveWord'] = 1 if any(w in full_url.lower() for w in 
                ['login', 'admin', 'password', 'verify', 'confirm']) else 0
            
            # ============================================
            # Additional Features
            # ============================================
            features['LongestVariableValue'] = max(
                [len(v) for v in parse_qs(query).values()] + [0]
            )
            features['Min Packet Length'] = 0  # Placeholder (network-level feature)
            features['Max Packet Length'] = 0  # Placeholder (network-level feature)
            features['Packet Length Mean'] = 0  # Placeholder (network-level feature)
            features['Packet Length Std'] = 0  # Placeholder (network-level feature)
            features['Packet Length Variance'] = 0  # Placeholder (network-level feature)
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting URL features: {str(e)}")
            raise


class HeaderFeatureExtractor:
    """Extract features from HTTP headers for csic_rf_model (15 features)"""
    
    @staticmethod
    def extract(method: str, headers: Dict[str, str], body: str, uri: str) -> Dict[str, Any]:
        """
        Extract all 15 features for CSIC detection (raw values, encoding handled by inference)
        
        Args:
            method: HTTP method
            headers: HTTP headers dict
            body: Request body
            uri: Request URI
            
        Returns:
            Dictionary with 15 CSIC features as RAW values (will be encoded by model_inference)
        """
        try:
            # Normalize header keys (case-insensitive lookup)
            def get_header(name):
                for k, v in headers.items():
                    if k.lower() == name.lower():
                        return v
                return ""
            
            # Extract features as RAW STRING VALUES
            # The model_inference.py will apply proper LabelEncoder encoding
            # Never pre-encode here - let the saved encoders handle it
            
            features = {
                'Method': method.upper(),  # Raw HTTP method
                'User-Agent': get_header('user-agent'),  # Raw User-Agent string
                'Pragma': get_header('pragma'),  # Raw header value
                'Cache-Control': get_header('cache-control'),  # Raw header value
                'Accept': get_header('accept'),  # Raw header value
                'Accept-encoding': get_header('accept-encoding'),  # Raw header value
                'Accept-charset': get_header('accept-charset'),  # Raw header value
                'language': get_header('accept-language'),  # Raw header value
                'host': get_header('host'),  # Raw header value
                'cookie': get_header('cookie'),  # Raw header value
                'content-type': get_header('content-type'),  # Raw header value
                'connection': get_header('connection'),  # Raw header value
                'lenght': len(body),  # Note: 'lenght' is misspelled in original model
                'content': body if body else "",  # Raw body content
                'URL': uri,  # Raw URI
            }
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting header features: {str(e)}")
            raise


# Placeholder classes for flow features (will be used with Zeek later)
class FlowFeatureExtractor:
    """Extract features from Zeek flow logs for DDoS/PortScan detection"""
    
    @staticmethod
    def extract(flow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Placeholder for flow feature extraction"""
        return {}
