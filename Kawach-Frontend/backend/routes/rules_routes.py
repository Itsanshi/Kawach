"""
Rule Generation routes
Endpoints for rule creation and management
"""

from fastapi import APIRouter, HTTPException, Depends
import logging
from http_client import HTTPClient, get_http_client, HTTPError
from service_clients import ServiceClients
from models import (
    GenerateRuleRequest, GenerateRuleResponse,
    SupportedWAFsResponse
)

router = APIRouter()
logger = logging.getLogger(__name__)

async def get_service_clients() -> ServiceClients:
    """Dependency to get service clients"""
    http_client = await get_http_client()
    return ServiceClients(http_client)

# ===========================
# Generate Rule
# ===========================

@router.post("/generate", response_model=GenerateRuleResponse)
async def generate_rule(
    request: GenerateRuleRequest,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Generate a WAF-specific rule from correlated data
    
    Args:
        request: GenerateRuleRequest with rule parameters
    
    Returns:
        GenerateRuleResponse: Generated rule information
    """
    try:
        logger.info(
            f"Generating rule for {request.request_id} "
            f"(WAF: {request.waf_type}, Severity: {request.severity})"
        )
        
        result = await clients.rule_generation.generate_rule(
            request_id=request.request_id,
            waf_type=request.waf_type,
            severity=request.severity,
            action=request.action
        )
        
        return GenerateRuleResponse(
            request_id=result.get("request_id"),
            waf_type=result.get("waf_type"),
            rule_content=result.get("rule_content"),
            rule_id=result.get("rule_id"),
            file_path=result.get("file_path"),
            status=result.get("status", "pending_approval")
        )
    except HTTPError as e:
        if e.status_code == 404:
            logger.warning(f"No correlated data found for {request.request_id}")
            raise HTTPException(
                status_code=404,
                detail=f"No correlated data found for request {request.request_id}"
            )
        logger.error(f"Failed to generate rule: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in generate_rule: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Supported WAFs
# ===========================

@router.get("/supported-wafs", response_model=SupportedWAFsResponse)
async def get_supported_wafs(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get list of supported WAF types and their capabilities
    
    Returns:
        SupportedWAFsResponse: List of supported WAFs with adapter info
    """
    try:
        logger.info("Fetching supported WAFs")
        
        result = await clients.rule_generation.get_supported_wafs()
        
        return SupportedWAFsResponse(
            supported_wafs=result.get("supported_wafs", []),
            adapters=result.get("adapters", {})
        )
    except HTTPError as e:
        logger.error(f"Failed to fetch supported WAFs: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_supported_wafs: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Pending Rules from Generation Service
# ===========================

@router.get("/pending")
async def get_pending_rules_from_generation(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get pending rules directly from the rule generation service
    
    Returns:
        Rules pending from generation service
    """
    try:
        logger.info("Fetching pending rules from generation service")
        
        result = await clients.rule_generation.get_pending_rules()
        
        return result
    except HTTPError as e:
        logger.error(f"Failed to fetch pending rules: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_pending_rules_from_generation: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Rule Queue (rulelist)
# ===========================

@router.get("/queue")
async def get_rule_queue(
    clients: ServiceClients = Depends(get_service_clients)
):
    """Proxy rulelist queue from core rule generation service"""
    try:
        logger.info("Fetching rule queue from rule generation service")
        result = await clients.rule_generation.get_rule_queue()
        return result
    except HTTPError as e:
        logger.error(f"Failed to fetch rule queue: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_rule_queue: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Generated Rules (pass-through)
# ===========================

@router.get("/generated")
async def get_generated_rules(
    include_content: bool = False,
    clients: ServiceClients = Depends(get_service_clients)
):
    """Proxy generated rules from core rule generation service"""
    try:
        logger.info("Fetching generated rules from rule generation service")
        result = await clients.rule_generation.get_generated_rules(include_content=include_content)
        
        # Extract request_id from file_name for each item
        if result and "items" in result:
            for item in result["items"]:
                if "file_name" in item:
                    # Extract request_id from file_name
                    # Example: "req_17218011_1767464171008000_908253.conf" -> "req_17218011_1767464171008000"
                    file_name = item["file_name"]
                    # Remove .conf extension and get the part before the last underscore
                    if file_name.endswith(".conf"):
                        file_name = file_name[:-5]  # Remove .conf
                    # Split by underscore and rejoin all parts except the last one
                    parts = file_name.split("_")
                    if len(parts) > 1:
                        # Remove the last part (rule_id) and rejoin
                        item["request_id"] = "_".join(parts[:-1])
                    else:
                        item["request_id"] = file_name
        
        return result
    except HTTPError as e:
        logger.error(f"Failed to fetch generated rules: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_generated_rules: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")
