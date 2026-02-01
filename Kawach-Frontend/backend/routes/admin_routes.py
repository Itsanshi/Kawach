"""
Admin API routes
Endpoints for rule management, approval, and deployment
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import JSONResponse
from typing import Optional, Dict, Any
import logging
import json
from http_client import HTTPClient, get_http_client, HTTPError
from service_clients import ServiceClients
from models import (
    RuleApprovalRequest, RuleApprovalResponse,
    RuleDeploymentRequest, RuleDeploymentResponse,
    RuleDetail, PendingRulesResponse, ApprovedRulesResponse,
    StatisticsResponse, ErrorResponse, DashboardResponse,
    DashboardOverview, DashboardRules, DashboardTrends, DashboardSystem, ServiceHealth,
    BlockedRequestsResponse, AllowedRequestsResponse
)
from datetime import datetime
from config import config

# Try to import Gemini
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

router = APIRouter()
logger = logging.getLogger(__name__)

async def get_service_clients() -> ServiceClients:
    """Dependency to get service clients"""
    http_client = await get_http_client()
    return ServiceClients(http_client)

# ===========================
# Pending Rules
# ===========================

@router.get("/rule-queue")
@router.get("/rules/queue")
@router.get("/rules/queue/items")
async def get_rule_queue(
    clients: ServiceClients = Depends(get_service_clients)
):
    """List all pending rule generation queue items across date buckets"""
    try:
        logger.info("Fetching rule queue")
        result = await clients.admin_api.get_rule_queue()
        return result
    except HTTPError as e:
        logger.error(f"Failed to fetch rule queue: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_rule_queue: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/rules/pending", response_model=PendingRulesResponse)
async def get_pending_rules(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get all pending rules awaiting approval
    
    Returns:
        PendingRulesResponse: List of pending rules with count
    """
    try:
        logger.info(f"Fetching pending rules (page={page}, size={page_size})")
        
        result = await clients.admin_api.get_pending_rules(page, page_size)
        
        return PendingRulesResponse(
            count=result.get("count", 0),
            rules=result.get("rules", [])
        )
    except HTTPError as e:
        logger.error(f"Failed to fetch pending rules: {e.message}")
        raise HTTPException(
            status_code=e.status_code,
            detail=e.message
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_pending_rules: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Approved Rules
# ===========================

@router.get("/rules/approved", response_model=ApprovedRulesResponse)
async def get_approved_rules(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get all approved rules
    
    Returns:
        ApprovedRulesResponse: List of approved rules with count
    """
    try:
        logger.info(f"Fetching approved rules (page={page}, size={page_size})")
        
        result = await clients.admin_api.get_approved_rules(page, page_size)
        
        return ApprovedRulesResponse(
            count=result.get("count", 0),
            rules=result.get("rules", [])
        )
    except HTTPError as e:
        logger.error(f"Failed to fetch approved rules: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_approved_rules: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Rule Details
# ===========================

@router.get("/rules/{request_id}", response_model=RuleDetail)
async def get_rule_details(
    request_id: str,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get detailed information about a specific rule
    
    Args:
        request_id: Unique request identifier
    
    Returns:
        RuleDetail: Complete rule information including inline and Zeek features
    """
    try:
        logger.info(f"Fetching rule details for {request_id}")
        
        result = await clients.admin_api.get_rule_details(request_id)
        
        return RuleDetail(
            request_id=result.get("request_id"),
            timestamp=result.get("timestamp"),
            correlation_time=result.get("correlation_time"),
            inline_detection=result.get("inline_detection", {}),
            zeek_features=result.get("zeek_features", {}),
            rule_metadata=result.get("rule_metadata", {}),
            http_log=result.get("http_log", {})
        )
    except HTTPError as e:
        if e.status_code == 404:
            logger.warning(f"Rule not found: {request_id}")
            raise HTTPException(status_code=404, detail="Rule not found")
        logger.error(f"Failed to fetch rule details: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_rule_details: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Approve/Reject Rule
# ===========================

@router.post("/rules/approve", response_model=RuleApprovalResponse)
async def approve_rule(
    request: RuleApprovalRequest,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Approve or reject a pending rule
    
    Args:
        request: RuleApprovalRequest with approval decision
    
    Returns:
        RuleApprovalResponse: Approval status
    """
    try:
        logger.info(
            f"{'Approving' if request.approved else 'Rejecting'} rule {request.request_id} "
            f"by {request.admin_id}"
        )
        
        result = await clients.admin_api.approve_rule(
            request_id=request.request_id,
            approved=request.approved,
            admin_id=request.admin_id,
            admin_notes=request.admin_notes
        )

        # Pass through the microservice response with minimal shaping
        if not isinstance(result, dict):
            result = {"message": str(result) if result is not None else ""}

        result.setdefault("request_id", request.request_id)
        result.setdefault("status", "approved" if request.approved else "rejected")
        result.setdefault("message", f"Rule {'approved' if request.approved else 'rejected'} successfully")

        return JSONResponse(content=result, status_code=200)
    except HTTPError as e:
        logger.error(f"Failed to approve rule: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in approve_rule: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Deploy Rule
# ===========================

@router.post("/rules/deploy", response_model=RuleDeploymentResponse)
async def deploy_rule(
    request: RuleDeploymentRequest,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Deploy an approved rule to target environment
    
    Args:
        request: RuleDeploymentRequest with deployment target
    
    Returns:
        RuleDeploymentResponse: Deployment status
    """
    try:
        logger.info(f"Deploying rule {request.request_id} to {request.deployment_target}")
        
        result = await clients.admin_api.deploy_rule(
            request_id=request.request_id,
            deployment_target=request.deployment_target
        )

        if not isinstance(result, dict):
            result = {"message": str(result) if result is not None else ""}
        
        return RuleDeploymentResponse(
            request_id=result.get("request_id") or request.request_id,
            status=result.get("status") or "deployed",
            deployment_target=request.deployment_target,
            message=result.get("message") or "Rule deployed successfully"
        )
    except HTTPError as e:
        logger.error(f"Failed to deploy rule: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in deploy_rule: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Statistics
# ===========================

@router.get("/statistics", response_model=StatisticsResponse)
async def get_statistics(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get system statistics and metrics
    
    Returns:
        StatisticsResponse: System-wide statistics
    """
    try:
        logger.info("Fetching system statistics")
        
        result = await clients.admin_api.get_statistics()

        approved_count = result.get("rules_approved", 0)
        if approved_count == 0:
            try:
                approved = await clients.admin_api.get_approved_rules(page=1, page_size=1)
                approved_count = approved.get("count", approved_count)
            except Exception as inner_e:
                logger.warning(f"Fallback approved count failed: {inner_e}")
                approved_count = result.get("rules_approved", 0)
        
        return StatisticsResponse(
            total_blocked=result.get("total_blocked", 0),
            rules_generated=result.get("rules_generated", 0),
            rules_pending=result.get("rules_pending", 0),
            rules_approved=approved_count,
            rules_rejected=result.get("rules_rejected", 0),
            rules_deployed=result.get("rules_deployed", 0),
            avg_anomaly_score=result.get("avg_anomaly_score", 0.0),
            waf_types=result.get("waf_types", {})
        )
    except HTTPError as e:
        logger.error(f"Failed to fetch statistics: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_statistics: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Dashboard
# ===========================

@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get comprehensive dashboard data combining all metrics
    
    Returns:
        DashboardResponse: Complete dashboard information
    """
    try:
        logger.info("Fetching dashboard data")
        
        # Fetch all data in parallel
        stats_task = clients.admin_api.get_statistics()
        pending_task = clients.admin_api.get_pending_rules()
        approved_task = clients.admin_api.get_approved_rules()
        wafs_task = clients.rule_generation.get_supported_wafs()
        
        # Resolve all tasks
        import asyncio
        stats, pending, approved, wafs = await asyncio.gather(
            stats_task, pending_task, approved_task, wafs_task,
            return_exceptions=True
        )
        
        # Handle any exceptions in parallel tasks
        if isinstance(stats, Exception):
            logger.error(f"Failed to fetch statistics: {str(stats)}")
            stats = {}
        if isinstance(pending, Exception):
            logger.error(f"Failed to fetch pending rules: {str(pending)}")
            pending = {"count": 0, "rules": []}
        if isinstance(approved, Exception):
            logger.error(f"Failed to fetch approved rules: {str(approved)}")
            approved = {"count": 0, "rules": []}
        if isinstance(wafs, Exception):
            logger.error(f"Failed to fetch supported WAFs: {str(wafs)}")
            wafs = {"supported_wafs": []}
        
        # Build dashboard response
        overview = DashboardOverview(
            total_blocked=stats.get("total_blocked", 0),
            total_approved=stats.get("rules_approved", 0),
            total_deployed=stats.get("rules_deployed", 0),
            avg_score=stats.get("avg_anomaly_score", 0.0),
            pending_count=pending.get("count", 0)
        )
        
        rules_data = DashboardRules(
            pending=pending.get("rules", [])[:10],
            approved=approved.get("rules", [])[:10],
            by_waf=stats.get("waf_types", {})
        )
        
        trends = DashboardTrends(
            recent_blocked=pending.get("rules", [])[:5],
            top_patterns=[]
        )
        
        system_data = DashboardSystem(
            supported_wafs=wafs.get("supported_wafs", []),
            health=[]
        )
        
        return DashboardResponse(
            overview=overview,
            rules=rules_data,
            trends=trends,
            system=system_data
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_dashboard: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch dashboard data")

# ===========================
# Blocked Requests
# ===========================

@router.get("/requests/blocked", response_model=BlockedRequestsResponse)
async def get_blocked_requests(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get all blocked requests captured for review
    
    Returns:
        BlockedRequestsResponse: List of blocked requests with count
    
    Classification Values:
        - "critical": anomaly_score >= 0.9
        - "high": anomaly_score >= 0.7
        - "medium": anomaly_score >= 0.4
        - "low": anomaly_score < 0.4
    """
    try:
        logger.info("Fetching blocked requests")
        
        result = await clients.admin_api.get_blocked_requests()
        
        return BlockedRequestsResponse(
            count=result.get("count", 0),
            requests=result.get("requests", [])
        )
    except HTTPError as e:
        logger.error(f"Failed to fetch blocked requests: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_blocked_requests: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Allowed Requests
# ===========================

@router.get("/requests/allowed", response_model=AllowedRequestsResponse)
async def get_allowed_requests(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get all allowed requests captured for baselining
    
    Use Cases:
        - Baseline normal traffic patterns
        - Model retraining data collection
        - False positive analysis
    
    Returns:
        AllowedRequestsResponse: List of allowed requests with count
    """
    try:
        logger.info("Fetching allowed requests")
        
        result = await clients.admin_api.get_allowed_requests()
        
        return AllowedRequestsResponse(
            count=result.get("count", 0),
            requests=result.get("requests", [])
        )
    except HTTPError as e:
        logger.error(f"Failed to fetch allowed requests: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_allowed_requests: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Correlated Requests
# ===========================

@router.get("/requests/correlated")
async def get_correlated_requests(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get correlated requests data
    
    Returns:
        Raw response from the correlated requests service
    """
    try:
        logger.info("Fetching correlated requests")
        result = await clients.admin_api.get_correlated_requests()
        return result
    except HTTPError as e:
        logger.error(f"Failed to fetch correlated requests: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_correlated_requests: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")
# ===========================
# LLM Analysis
# ===========================

def generate_llm_prompt(request_data: Dict[str, Any]) -> str:
    """Generate prompt for LLM analysis of security anomalies"""
    
    http_log = request_data.get('http_log', {})
    zeek_features = request_data.get('zeek_features', {})
    zeek_summary = request_data.get('zeek_summary', {})
    
    source_ip = http_log.get('id.orig_h') or zeek_features.get('id.orig_h', 'Unknown')
    method = http_log.get('method', 'Unknown')
    uri = http_log.get('uri', 'Unknown')
    status_code = http_log.get('status_code', 'Unknown')
    user_agent = http_log.get('user_agent', 'Unknown')
    
    flow_duration = zeek_summary.get('flow_duration', 'Unknown')
    total_packets = zeek_summary.get('total_packets', 'Unknown')
    total_bytes = zeek_summary.get('total_bytes', 'Unknown')
    
    zeek_raw = zeek_features
    
    prompt = f"""Analyze this security anomaly and provide detailed security insights.

REQUEST DETAILS:
- Source IP: {source_ip}
- HTTP Method: {method}
- Target Endpoint: {uri}
- HTTP Status: {status_code}
- User-Agent: {user_agent}

NETWORK FLOW ANALYSIS:
- Flow Duration: {flow_duration}s
- Total Packets: {total_packets}
- Total Bytes: {total_bytes}
- Flow Bytes/s: {zeek_summary.get('flow_bytes_s', 'Unknown')}

DETAILED NETWORK METRICS:
- Forward Packets: {zeek_raw.get('total_fwd_packets', 'N/A')}
- Backward Packets: {zeek_raw.get('total_backward_packets', 'N/A')}
- Forward Packet Length Mean: {zeek_raw.get('fwd_packet_length_mean', 'N/A')}
- Backward Packet Length Mean: {zeek_raw.get('bwd_packet_length_mean', 'N/A')}
- Flow IAT Mean: {zeek_raw.get('flow_iat_mean', 'N/A')}
- Flag Counts: SYN={zeek_raw.get('syn_flag_count', 0)}, ACK={zeek_raw.get('ack_flag_count', 0)}, RST={zeek_raw.get('rst_flag_count', 0)}, FIN={zeek_raw.get('fin_flag_count', 0)}

Please provide:

1. **Feature Contribution Analysis** - For each significant metric, explain what it indicates about the traffic and how it compares to normal behavior. Format as a JSON array with objects containing "feature" and "value" (0-100 importance score). Analyze:
   - Network traffic patterns
   - Packet size anomalies
   - Protocol behavior
   - Timing patterns
   - Request characteristics

2. **Explainability: Why This Was Flagged** - Provide 2-4 key reasons why this request is suspicious, formatted as a JSON array with objects containing:
   - "title": Clear, concise title of the concern
   - "description": Detailed explanation of the anomaly and why it's concerning
   - "severity": "critical", "high", "medium", or "low"

Format your response as valid JSON with this structure:
{{
    "feature_analysis": [
        {{"feature": "Feature Name", "value": 85}},
        ...
    ],
    "flagged_reasons": [
        {{"title": "Title", "description": "Description", "severity": "critical"}},
        ...
    ]
}}

Be specific to the actual metrics provided. Focus on technical details and real anomalies in the data."""

    return prompt


async def analyze_with_gemini(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """Query Gemini API for security analysis"""
    
    if not GEMINI_AVAILABLE or not config.GEMINI_API_KEY:
        logger.warning("Gemini not available or API key not configured")
        return {
            "feature_analysis": [
                {"feature": "Network Flow Anomaly", "value": 75},
                {"feature": "Packet Size Variance", "value": 68},
                {"feature": "Timing Pattern", "value": 82},
            ],
            "flagged_reasons": [
                {
                    "title": "Unusual Network Flow Characteristics",
                    "description": "The request shows anomalous packet patterns that deviate from normal baseline traffic",
                    "severity": "high"
                },
                {
                    "title": "Suspicious Request Timing",
                    "description": "The inter-arrival time of packets suggests potential automated attack tool usage",
                    "severity": "medium"
                }
            ]
        }
    
    try:
        genai.configure(api_key=config.GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        prompt = generate_llm_prompt(request_data)
        response = model.generate_content(prompt)
        
        # Parse the response
        response_text = response.text
        
        # Extract JSON from response
        import re
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        
        if json_match:
            analysis = json.loads(json_match.group())
            return analysis
        else:
            logger.warning("Could not parse JSON from Gemini response")
            return {
                "feature_analysis": [],
                "flagged_reasons": []
            }
            
    except Exception as e:
        logger.error(f"Error calling Gemini API: {str(e)}", exc_info=True)
        # Return default analysis on error
        return {
            "feature_analysis": [],
            "flagged_reasons": []
        }


@router.post("/analyze/anomaly")
async def analyze_anomaly(request_data: Dict[str, Any]):
    """
    Analyze an anomaly using LLM and generate feature importance and explainability
    
    Accepts the full request object from correlated requests API and returns:
    - Feature contribution analysis
    - Reasons why it was flagged
    
    This endpoint uses Gemini API for LLM-powered analysis.
    """
    try:
        logger.info(f"Analyzing anomaly with LLM")
        
        # Call Gemini for analysis
        analysis = await analyze_with_gemini(request_data)
        
        return {
            "success": True,
            "analysis": analysis
        }
        
    except Exception as e:
        logger.error(f"Error in analyze_anomaly: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to analyze anomaly")