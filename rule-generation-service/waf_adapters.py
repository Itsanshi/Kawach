"""
WAF Adapters - Plug-and-play support for multiple WAF types
"""

from abc import ABC, abstractmethod
from typing import Dict, Any
from datetime import datetime
import os
import json
import google.generativeai as genai


class WAFAdapter(ABC):
    """Base class for WAF adapters"""
    
    def __init__(self):
        """Initialize Gemini API if API key is available"""
        self.gemini_model = None
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            try:
                genai.configure(api_key=api_key)
                self.gemini_model = genai.GenerativeModel('gemini-2.5-flash')
            except Exception as e:
                print(f"Warning: Failed to initialize Gemini API: {e}")
    
    def generate_rule_with_gemini(self, request_id: str, correlated_data: Dict[str, Any], 
                                   severity: str, action: str) -> str:
        """Use Gemini API to generate intelligent WAF rule"""
        if not self.gemini_model:
            return self._fallback_generate_rule(request_id, correlated_data, severity, action)
        
        try:
            # Prepare context for Gemini
            inline_detection = correlated_data.get("inline_detection", {})
            zeek_features = correlated_data.get("zeek_features", {})
            http_log = correlated_data.get("http_log", {})
            
            prompt = self._build_gemini_prompt(
                request_id=request_id,
                inline_detection=inline_detection,
                zeek_features=zeek_features,
                http_log=http_log,
                severity=severity,
                action=action,
                waf_type=self.get_waf_type()
            )
            
            # Generate rule using Gemini
            response = self.gemini_model.generate_content(prompt)
            return response.text
            
        except Exception as e:
            print(f"Gemini API error: {e}, falling back to template-based generation")
            return self._fallback_generate_rule(request_id, correlated_data, severity, action)
    
    def _build_gemini_prompt(self, request_id: str, inline_detection: Dict, 
                            zeek_features: Dict, http_log: Dict, 
                            severity: str, action: str, waf_type: str) -> str:
        """Build detailed prompt for Gemini API"""
        
        anomaly_score = inline_detection.get("anomaly_score", 0)
        reasons = inline_detection.get("reasons", [])
        features = inline_detection.get("features", {})
        
        method = http_log.get("method", "UNKNOWN")
        uri = http_log.get("uri", "/")
        user_agent = http_log.get("user_agent", "")
        status_code = http_log.get("status_code", 0)
        
        # Extract key network features
        network_summary = {
            "total_packets": zeek_features.get("total_fwd_packets", 0) + zeek_features.get("total_backward_packets", 0),
            "flow_duration": zeek_features.get("flow_duration", 0),
            "packet_length_mean": zeek_features.get("packet_length_mean", 0),
            "flow_bytes_s": zeek_features.get("flow_bytes_s", 0),
            "destination_port": zeek_features.get("destination_port", 0)
        }
        
        prompt = f"""You are a cybersecurity expert specializing in Web Application Firewall (WAF) rule generation.

DETECTED THREAT DETAILS:
- Request ID: {request_id}
- Anomaly Score: {anomaly_score:.2f} (threshold: 0.7)
- Detection Reasons: {', '.join(reasons)}
- Action: {action}
- Severity: {severity}

HTTP REQUEST INFORMATION:
- Method: {method}
- URI: {uri}
- User Agent: {user_agent}
- Response Status: {status_code}

INLINE DETECTION FEATURES:
{json.dumps(features, indent=2)}

NETWORK FLOW ANALYSIS (ZEEK):
{json.dumps(network_summary, indent=2)}

TASK:
Generate a production-ready {waf_type.upper()} WAF rule that:
1. Accurately blocks this type of attack pattern
2. Minimizes false positives
3. Includes detailed comments explaining the detection logic
4. Follows {waf_type} best practices and syntax
5. Is ready for admin review and deployment

The rule should be specific enough to catch similar attacks but general enough to avoid breaking legitimate traffic. Focus on the key attack indicators from the detection reasons and features.

Generate ONLY the WAF rule configuration, no additional explanations."""

        return prompt
    
    @abstractmethod
    def generate_rule(self, request_id: str, correlated_data: Dict[str, Any], 
                     severity: str, action: str) -> str:
        """Generate WAF-specific rule content"""
        pass
    
    @abstractmethod
    def _fallback_generate_rule(self, request_id: str, correlated_data: Dict[str, Any],
                                severity: str, action: str) -> str:
        """Fallback template-based rule generation when Gemini is unavailable"""
        pass
    
    @abstractmethod
    def generate_rule_id(self, request_id: str) -> str:
        """Generate WAF-specific rule ID"""
        pass
    
    @abstractmethod
    def get_waf_type(self) -> str:
        """Return WAF type name"""
        pass


class ModSecurityAdapter(WAFAdapter):
    """ModSecurity WAF Adapter"""
    
    def get_waf_type(self) -> str:
        return "modsecurity"
    
    def generate_rule_id(self, request_id: str) -> str:
        # Generate unique rule ID based on request_id hash
        return str(900000 + (hash(request_id) % 100000))
    
    def generate_rule(self, request_id: str, correlated_data: Dict[str, Any],
                     severity: str, action: str) -> str:
        """Generate ModSecurity SecRule using Gemini API"""
        return self.generate_rule_with_gemini(request_id, correlated_data, severity, action)
    
    def _fallback_generate_rule(self, request_id: str, correlated_data: Dict[str, Any],
                                severity: str, action: str) -> str:
        """Fallback template-based ModSecurity rule generation"""
        
        inline_data = correlated_data.get("inline_detection", {})
        features = inline_data.get("features", {})
        reasons = inline_data.get("reasons", [])
        score = inline_data.get("anomaly_score", 0)
        
        rule_id = self.generate_rule_id(request_id)
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        
        # Build rule based on features
        conditions = []
        
        # Path entropy check
        if features.get("path_entropy", 0) > 3:
            conditions.append("REQUEST_URI \"@rx [^a-zA-Z0-9/_.-]{5,}\"")
        
        # Query length check
        if features.get("query_length", 0) > 10:
            conditions.append("QUERY_STRING \"@ge 10\"")
        
        # User agent checks
        if features.get("user_agent_length", 0) == 0:
            conditions.append("HTTP_USER_AGENT \"@streq \"")
        
        # Default to URI-based rule if no specific conditions
        if not conditions:
            conditions.append("REQUEST_URI \"@rx .*\"")
        
        # Map action
        action_map = {
            "block": "deny,status:403",
            "log": "pass,log",
            "challenge": "deny,status:429"
        }
        modsec_action = action_map.get(action, "deny,status:403")
        
        # Build rule
        rule_parts = [
            f"# Generated by Kawach ML-WAF",
            f"# Request ID: {request_id}",
            f"# Generated: {timestamp}",
            f"# Anomaly Score: {score:.2f}",
            f"# Reasons: {', '.join(reasons)}",
            f"# Status: Pending Admin Approval",
            "",
            f"SecRule {conditions[0]} \\",
            f"    \"id:{rule_id},\\",
            f"    phase:2,\\",
            f"    {modsec_action},\\",
            f"    severity:'{severity}',\\",
            f"    msg:'Kawach ML-WAF: Anomalous request detected (Score: {score:.2f})',\\",
            f"    tag:'kawach-ml',\\",
            f"    tag:'anomaly-detection',\\",
            f"    tag:'{request_id}',\\",
            f"    logdata:'Reasons: {', '.join(reasons)}'\""
        ]
        
        return "\n".join(rule_parts)


class NginxAdapter(WAFAdapter):
    """NGINX WAF Adapter (using njs or map directives)"""
    
    def get_waf_type(self) -> str:
        return "nginx"
    
    def generate_rule_id(self, request_id: str) -> str:
        return f"nginx_{request_id}"
    
    def generate_rule(self, request_id: str, correlated_data: Dict[str, Any],
                     severity: str, action: str) -> str:
        """Generate NGINX configuration rule using Gemini API"""
        return self.generate_rule_with_gemini(request_id, correlated_data, severity, action)
    
    def _fallback_generate_rule(self, request_id: str, correlated_data: Dict[str, Any],
                                severity: str, action: str) -> str:
        """Fallback template-based NGINX rule generation"""
        
        inline_data = correlated_data.get("inline_detection", {})
        features = inline_data.get("features", {})
        reasons = inline_data.get("reasons", [])
        score = inline_data.get("anomaly_score", 0)
        
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        
        # Build NGINX location blocks or map directives
        rule_parts = [
            f"# Generated by Kawach ML-WAF",
            f"# Request ID: {request_id}",
            f"# Generated: {timestamp}",
            f"# Anomaly Score: {score:.2f}",
            f"# Reasons: {', '.join(reasons)}",
            f"# Status: Pending Admin Approval",
            "",
            f"# Add to server block:",
            f"location ~* \"pattern_here\" {{",
            f"    # Detected anomaly score: {score:.2f}",
            f"    return 403 'Blocked by Kawach ML-WAF';",
            f"    access_log /var/log/nginx/kawach_blocked.log;",
            f"}}"
        ]
        
        return "\n".join(rule_parts)


class CloudflareAdapter(WAFAdapter):
    """Cloudflare WAF Adapter"""
    
    def get_waf_type(self) -> str:
        return "cloudflare"
    
    def generate_rule_id(self, request_id: str) -> str:
        return f"cf_{request_id}"
    
    def generate_rule(self, request_id: str, correlated_data: Dict[str, Any],
                     severity: str, action: str) -> str:
        """Generate Cloudflare WAF rule using Gemini API"""
        return self.generate_rule_with_gemini(request_id, correlated_data, severity, action)
    
    def _fallback_generate_rule(self, request_id: str, correlated_data: Dict[str, Any],
                                severity: str, action: str) -> str:
        """Fallback template-based Cloudflare rule generation"""
        
        inline_data = correlated_data.get("inline_detection", {})
        features = inline_data.get("features", {})
        reasons = inline_data.get("reasons", [])
        score = inline_data.get("anomaly_score", 0)
        
        # Cloudflare uses JSON-based rules
        rule = {
            "description": f"Kawach ML-WAF: {request_id}",
            "expression": "(http.request.uri.path contains \"anomalous\")",
            "action": action,
            "enabled": False,  # Disabled until admin approval
            "metadata": {
                "request_id": request_id,
                "anomaly_score": score,
                "reasons": reasons,
                "generated_by": "kawach-ml-waf"
            }
        }
        
        return json.dumps(rule, indent=2)


class AWSWAFAdapter(WAFAdapter):
    """AWS WAF Adapter"""
    
    def get_waf_type(self) -> str:
        return "aws_waf"
    
    def generate_rule_id(self, request_id: str) -> str:
        return f"aws_{request_id}"
    
    def generate_rule(self, request_id: str, correlated_data: Dict[str, Any],
                     severity: str, action: str) -> str:
        """Generate AWS WAF rule using Gemini API"""
        return self.generate_rule_with_gemini(request_id, correlated_data, severity, action)
    
    def _fallback_generate_rule(self, request_id: str, correlated_data: Dict[str, Any],
                                severity: str, action: str) -> str:
        """Fallback template-based AWS WAF rule generation"""
        
        inline_data = correlated_data.get("inline_detection", {})
        features = inline_data.get("features", {})
        reasons = inline_data.get("reasons", [])
        score = inline_data.get("anomaly_score", 0)
        
        # AWS WAF uses JSON-based rules
        rule = {
            "Name": f"KawachML_{request_id}",
            "Priority": 1,
            "Statement": {
                "ByteMatchStatement": {
                    "SearchString": "anomalous",
                    "FieldToMatch": {
                        "UriPath": {}
                    },
                    "TextTransformations": [
                        {
                            "Priority": 0,
                            "Type": "NONE"
                        }
                    ],
                    "PositionalConstraint": "CONTAINS"
                }
            },
            "Action": {
                action.capitalize(): {}
            },
            "VisibilityConfig": {
                "SampledRequestsEnabled": True,
                "CloudWatchMetricsEnabled": True,
                "MetricName": f"KawachML_{request_id}"
            }
        }
        
        return json.dumps(rule, indent=2)


class CustomAdapter(WAFAdapter):
    """Custom WAF Adapter - Generic template"""
    
    def get_waf_type(self) -> str:
        return "custom"
    
    def generate_rule_id(self, request_id: str) -> str:
        return f"custom_{request_id}"
    
    def generate_rule(self, request_id: str, correlated_data: Dict[str, Any],
                     severity: str, action: str) -> str:
        """Generate custom WAF rule using Gemini API"""
        return self.generate_rule_with_gemini(request_id, correlated_data, severity, action)
    
    def _fallback_generate_rule(self, request_id: str, correlated_data: Dict[str, Any],
                                severity: str, action: str) -> str:
        """Fallback template-based custom rule generation"""
        
        inline_data = correlated_data.get("inline_detection", {})
        features = inline_data.get("features", {})
        reasons = inline_data.get("reasons", [])
        score = inline_data.get("anomaly_score", 0)
        
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        
        rule_parts = [
            f"# Custom WAF Rule - Generated by Kawach ML-WAF",
            f"# Request ID: {request_id}",
            f"# Generated: {timestamp}",
            f"# Anomaly Score: {score:.2f}",
            f"# Reasons: {', '.join(reasons)}",
            "",
            f"# Features detected:",
        ]
        
        for key, value in features.items():
            rule_parts.append(f"#   {key}: {value}")
        
        rule_parts.extend([
            "",
            f"# Suggested Action: {action}",
            f"# Severity: {severity}",
            f"# Status: Pending Admin Approval",
            "",
            "# Implement this rule according to your WAF syntax"
        ])
        
        return "\n".join(rule_parts)


class WAFAdapterFactory:
    """Factory for creating WAF adapters"""
    
    _adapters = {
        "modsecurity": ModSecurityAdapter,
        "nginx": NginxAdapter,
        "cloudflare": CloudflareAdapter,
        "aws_waf": AWSWAFAdapter,
        "custom": CustomAdapter
    }
    
    @classmethod
    def get_adapter(cls, waf_type: str) -> WAFAdapter:
        """Get adapter instance for specified WAF type"""
        adapter_class = cls._adapters.get(waf_type.lower())
        if not adapter_class:
            raise ValueError(f"Unsupported WAF type: {waf_type}. Supported: {list(cls._adapters.keys())}")
        return adapter_class()
    
    @classmethod
    def get_supported_types(cls) -> list:
        """Get list of supported WAF types"""
        return list(cls._adapters.keys())
    
    @classmethod
    def get_adapter_info(cls) -> dict:
        """Get information about all adapters"""
        return {
            waf_type: adapter_class().get_waf_type()
            for waf_type, adapter_class in cls._adapters.items()
        }
    
    @classmethod
    def register_adapter(cls, waf_type: str, adapter_class: type):
        """Register a new custom adapter"""
        if not issubclass(adapter_class, WAFAdapter):
            raise ValueError("Adapter class must inherit from WAFAdapter")
        cls._adapters[waf_type.lower()] = adapter_class
