"""
Async HTTP client with retries and connection pooling
Used by service clients to talk to external Kawach services
"""

import asyncio
import logging
from typing import Any, Dict, Optional, Union

import aiohttp

from config import config

logger = logging.getLogger(__name__)


class HTTPError(Exception):
    """Raised when an HTTP request fails"""

    def __init__(self, message: str, status_code: int = 500, response: Optional[Any] = None):
        self.message = message
        self.status_code = status_code
        self.response = response
        super().__init__(message)


class HTTPClient:
    """Lightweight async HTTP client with retries and pooling"""

    def __init__(self, timeout: int = config.REQUEST_TIMEOUT, max_retries: int = config.MAX_RETRIES, retry_delay: int = config.RETRY_DELAY):
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            connector = aiohttp.TCPConnector(limit=100, enable_cleanup_closed=True)
            self._session = aiohttp.ClientSession(timeout=timeout, connector=connector)
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def _parse_response(self, response: aiohttp.ClientResponse) -> Union[Dict[str, Any], str]:
        content_type = response.headers.get("Content-Type", "")
        if "application/json" in content_type:
            try:
                return await response.json()
            except Exception as exc:
                # Fallback to plain text if body is empty or not valid JSON
                text = await response.text()
                if text.strip():
                    logger.warning(f"Parsing JSON failed, returning text fallback: {exc}")
                    return text
                # Empty body should not blow up a successful request
                if response.status < 400:
                    return {}
                logger.error(f"Failed to parse JSON error response: {exc}")
                raise HTTPError("Invalid JSON response", status_code=response.status, response=text)
        return await response.text()

    async def _request(self, method: str, url: str, **kwargs) -> Union[Dict[str, Any], str]:
        session = await self._get_session()
        last_error: Optional[Exception] = None

        for attempt in range(self.max_retries + 1):
            try:
                async with session.request(method, url, **kwargs) as resp:
                    payload = await self._parse_response(resp)
                    if resp.status >= 400:
                        message = ""
                        if isinstance(payload, dict):
                            message = payload.get("detail") or payload.get("message") or str(payload)
                        else:
                            message = str(payload)
                        raise HTTPError(message or "Request failed", status_code=resp.status, response=payload)
                    return payload
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                last_error = exc
                logger.warning(f"{method} {url} failed (attempt {attempt + 1}/{self.max_retries + 1}): {exc}")
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))
                    continue
                raise HTTPError(str(exc), status_code=503)

        raise HTTPError(str(last_error or "Request failed"), status_code=503)

    async def get(self, url: str, params: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None):
        return await self._request("GET", url, params=params, headers=headers)

    async def post(self, url: str, json_data: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None):
        return await self._request("POST", url, json=json_data, headers=headers)

    async def delete(self, url: str, headers: Optional[Dict[str, str]] = None):
        return await self._request("DELETE", url, headers=headers)


_http_client_instance: Optional[HTTPClient] = None


async def get_http_client() -> HTTPClient:
    """Return a shared HTTPClient instance"""
    global _http_client_instance
    if _http_client_instance is None:
        _http_client_instance = HTTPClient()
    return _http_client_instance
