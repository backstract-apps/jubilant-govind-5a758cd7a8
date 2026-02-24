"""
Auto-generated middleware file
Contains middleware functions and groups defined in the collection
"""

import os
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Callable, List, Dict, Any
import jwt
from clerk_backend_api import Clerk
from clerk_backend_api.security.types import AuthenticateRequestOptions
import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from textwrap import dedent


# Middleware: IP Filter Middleware
# Slug: ip_filter_middleware
async def ip_filter_middleware(request: Request) -> Dict[str, Any]:
    """
    IP Filter Middleware
    Generated from middleware ID: mid_6414ced2ca0e4374acbc5f75e2028855
    """
    try:
        from fastapi import FastAPI, Request, Response
        import os
        import socket
        import ipaddress
        import logging
        from typing import List, Optional, Set

        # Configure logger
        logger = logging.getLogger("uvicorn.error")

        def setup_ip_filter_middleware(app: FastAPI) -> FastAPI:
            """
            Setup IP Filter middleware with configurable IP whitelisting and blacklisting.
            Includes robust IP extraction logic for AWS/EKS environments.
            """

            # --- Configuration ---
            allowed_ips_str = os.getenv("IP_FILTER_ALLOWED_IPS", "")
            allowed_ips_list = (
                [ip.strip() for ip in allowed_ips_str.split(",") if ip.strip()]
                if allowed_ips_str
                else []
            )

            disallowed_ips_str = os.getenv("IP_FILTER_DISALLOWED_IPS", "")
            disallowed_ips_list = (
                [ip.strip() for ip in disallowed_ips_str.split(",") if ip.strip()]
                if disallowed_ips_str
                else []
            )

            enable_filter = os.getenv("IP_FILTER_ENABLED", "false").lower() == "true"
            whitelist_mode = (
                os.getenv("IP_FILTER_WHITELIST_MODE", "false").lower() == "true"
            )

            # Optional: Allow IP override via query param for testing (Be careful with this in prod)
            allow_query_override = (
                os.getenv("IP_FILTER_ALLOW_QUERY_OVERRIDE", "false").lower() == "true"
            )

            # --- Helper Functions ---
            domain_to_ip_cache: dict[str, Set[str]] = {}

            def resolve_domain_to_ips(domain: str) -> Set[str]:
                if domain in domain_to_ip_cache:
                    return domain_to_ip_cache[domain]
                try:
                    ip_addresses = set()
                    addr_info = socket.getaddrinfo(domain, None)
                    for addr in addr_info:
                        ip = addr[4][0]
                        ip_addresses.add(ip)
                    domain_to_ip_cache[domain] = ip_addresses
                    return ip_addresses
                except (socket.gaierror, socket.herror, OSError):
                    domain_to_ip_cache[domain] = set()
                    return set()

            def is_valid_ip(ip_str: str) -> bool:
                try:
                    ipaddress.ip_address(ip_str)
                    return True
                except ValueError:
                    return False

            def is_private_ip(ip_str: str) -> bool:
                """Check if IP is private (local network)"""
                try:
                    return ipaddress.ip_address(ip_str).is_private
                except ValueError:
                    return False

            def extract_public_ip(header_val: str) -> Optional[str]:
                """Extract the first public IP from a comma-separated header list"""
                if not header_val:
                    return None
                # X-Forwarded-For: <client>, <proxy1>, <proxy2>
                ips = [ip.strip() for ip in header_val.split(",")]
                for ip in ips:
                    if is_valid_ip(ip) and not is_private_ip(ip):
                        return ip
                return None

            def normalize_ip_list(ip_list: List[str]) -> Set[str]:
                normalized_ips = set()
                for item in ip_list:
                    item = item.strip()
                    if not item:
                        continue

                    if is_valid_ip(item):
                        normalized_ips.add(item)
                    else:
                        normalized_ips.update(resolve_domain_to_ips(item))
                return normalized_ips

            # Pre-process lists
            allowed_ips_set = (
                normalize_ip_list(allowed_ips_list) if allowed_ips_list else set()
            )
            disallowed_ips_set = (
                normalize_ip_list(disallowed_ips_list) if disallowed_ips_list else set()
            )

            # --- Robust Client IP Extraction ---
            def get_client_ip(request: Request) -> Optional[str]:
                client_ip = None

                # Priority 1: M-Current-ip header (custom frontend header)
                frontend_ip = request.headers.get("M-Current-ip")
                if frontend_ip and frontend_ip.strip():
                    # Validate it's an actual IP before accepting it
                    if is_valid_ip(frontend_ip.strip()):
                        client_ip = frontend_ip.strip()
                        logger.debug(f"Using IP from M-Current-ip header: {client_ip}")

                # Priority 2: Query parameter (Only if enabled via config)
                if not client_ip and allow_query_override:
                    override = request.query_params.get("client_ip_override")
                    if override and is_valid_ip(override):
                        client_ip = override.strip()
                        logger.debug(
                            f"Using client_ip from query parameter: {client_ip}"
                        )

                # Priority 3: Extract from X-Forwarded-For header (filter out private IPs)
                if not client_ip:
                    forwarded_for = request.headers.get("X-Forwarded-For")
                    if forwarded_for:
                        # We specifically look for a PUBLIC IP
                        public_ip = extract_public_ip(forwarded_for)
                        if public_ip:
                            client_ip = public_ip
                            logger.debug(
                                f"Extracted public IP from X-Forwarded-For: {client_ip}"
                            )

                # Priority 4: Check X-Real-IP header
                if not client_ip:
                    real_ip = request.headers.get("X-Real-IP")
                    if (
                        real_ip
                        and is_valid_ip(real_ip)
                        and not is_private_ip(real_ip.strip())
                    ):
                        client_ip = real_ip.strip()
                        logger.debug(f"Extracted IP from X-Real-IP: {client_ip}")

                # Priority 5: Fall back to direct client host (even if private)
                if not client_ip and request.client:
                    direct_ip = request.client.host
                    if is_valid_ip(direct_ip):
                        client_ip = direct_ip
                        if is_private_ip(direct_ip):
                            logger.debug(
                                f"Using private direct client host: {client_ip}"
                            )
                        else:
                            logger.debug(
                                f"Using public direct client host: {client_ip}"
                            )

                return client_ip

            # --- Middleware Logic ---
            @app.middleware("http")
            async def ip_filter_middleware(request: Request, call_next):
                if not enable_filter:
                    return await call_next(request)

                client_ip = get_client_ip(request)

                if not client_ip:
                    logger.warning(
                        "Could not determine client IP. Request allowed (default unsafe behavior)."
                    )
                    return await call_next(request)

                # 1. Check Disallow List
                if disallowed_ips_set and client_ip in disallowed_ips_set:
                    logger.warning(f"Blocking request from blacklisted IP: {client_ip}")
                    return Response(
                        content="Access denied: Your IP address is not allowed",
                        status_code=403,
                    )

                # 2. Check Allow List (Whitelist Mode)
                if whitelist_mode:
                    # If whitelist is empty, we might accidentally block everyone,
                    # so usually we skip check or block everyone. Here we block if list exists but IP isn't in it.
                    if allowed_ips_set and client_ip not in allowed_ips_set:
                        logger.warning(
                            f"Blocking request from non-whitelisted IP: {client_ip}"
                        )
                        return Response(
                            content="Access denied: Your IP address is not in the allowed list",
                            status_code=403,
                        )
                    elif not allowed_ips_set:
                        # Whitelist mode is ON, but list is EMPTY.
                        # Depending on strictness, you might want to block all.
                        pass

                return await call_next(request)

            return app

        return {}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Middleware error: {str(e)}")


# Middleware: Decrypt Token Middleware
# Slug: decrypt_token_middleware
async def decrypt_token_middleware(request: Request) -> Dict[str, Any]:
    """
    Decrypt Token Middleware
    Generated from middleware ID: mid_78b2f74e508941c88f363644a96a8263
    """
    try:
        # Authorization:Bearer <token> = request.headers.get('Authorization')

        import os
        import jwt
        from typing import Optional
        from fastapi import FastAPI, Request
        from starlette.middleware.base import BaseHTTPMiddleware
        from loguru import logger
        from sqlalchemy import text

        DECRYPTION_KEY_ID = os.getenv(
            "DECRYPTION_KEY_ID", ""
        )  # placeholder (unused for now)
        DECRYPTION_STRING = os.getenv("DECRYPTION_STRING", "")
        TABLE_NAME = os.getenv("TABLE_NAME", "{{TABLE_NAME}}")
        COLUMN_NAME = os.getenv("COLUMN_NAME", "{{COLUMN_NAME}}")
        ALGORITHM = os.getenv("DECRYPT_ALGORITHM", "HS256")
        KEY_NAME = os.getenv("KEY_NAME", "{{KEY_NAME}}")

        class DecryptTokenMiddleware(BaseHTTPMiddleware):
            async def dispatch(self, request: Request, call_next):
                try:
                    auth_header: Optional[str] = request.headers.get("Authorization")
                    if not auth_header or not auth_header.startswith("Bearer "):
                        return await call_next(request)
                    token = auth_header.split(" ", 1)[1].strip()

                    # Use provided string secret for decoding
                    secret_value: Optional[str] = DECRYPTION_STRING or None
                    if not secret_value:
                        logger.warning(
                            "DecryptTokenMiddleware: DECRYPTION_STRING is empty; skipping decode"
                        )
                        return await call_next(request)

                    try:
                        decoded_payload = jwt.decode(
                            token,
                            secret_value,
                            algorithms=[ALGORITHM],
                        )
                        setattr(request.state, "decoded_token", decoded_payload)
                        try:
                            if KEY_NAME:
                                key_val = decoded_payload.get(KEY_NAME)
                                setattr(request.state, "decoded_key_name", KEY_NAME)
                                setattr(request.state, "decoded_key_value", key_val)

                                # Fetch a record where COLUMN_NAME equals the decoded claim value
                                if key_val is not None:
                                    session_factory = (
                                        request.app.container.session_factory
                                    )
                                    async with session_factory() as session:
                                        stmt2 = text(
                                            f"SELECT * FROM {TABLE_NAME} WHERE {COLUMN_NAME} = :val LIMIT 1"
                                        )
                                        result2 = await session.execute(
                                            stmt2, {"val": str(key_val)}
                                        )
                                        row2 = result2.mappings().first()
                                        if row2:
                                            setattr(
                                                request.state,
                                                "matched_record",
                                                dict(row2),
                                            )
                        except Exception:
                            pass
                    except jwt.ExpiredSignatureError:
                        logger.warning("DecryptTokenMiddleware: token expired")
                    except jwt.InvalidTokenError:
                        logger.warning("DecryptTokenMiddleware: invalid token")
                except Exception as e:
                    logger.exception(e)
                return await call_next(request)

        return {}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Middleware error: {str(e)}")


# Middleware: CORS Middleware
# Slug: cors_middleware
async def cors_middleware(request: Request) -> Dict[str, Any]:
    """
    CORS Middleware
    Generated from middleware ID: mid_6a12995025444db6ad32455159a9159b
    """
    try:

        def setup_cors_middleware(app: FastAPI):
            """
            Setup CORS middleware with configuration from environment variables
            """

            # Get CORS configuration from environment variables
            origins = os.getenv("CORS_ORIGIN", "*").split(",")
            methods = os.getenv("CORS_METHOD", "GET,POST,PUT,DELETE,OPTIONS").split(",")
            allowed_headers = os.getenv("CORS_HEADERS", "*").split(",")
            exposed_headers = (
                os.getenv("CORS_EXPOSED_HEADERS", "").split(",")
                if os.getenv("CORS_EXPOSED_HEADERS")
                else []
            )
            credentials = os.getenv("CORS_CREDENTIALS", "false").lower() == "true"
            max_age = int(os.getenv("CORS_MAX_AGE", "3600"))

            # Add CORS middleware
            app.add_middleware(
                CORSMiddleware,
                allow_origins=origins,
                allow_credentials=credentials,
                allow_methods=methods,
                allow_headers=allowed_headers,
                expose_headers=exposed_headers,
                max_age=max_age,
            )

            return app

        return {}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Middleware error: {str(e)}")


# Middleware: Compression Middleware
# Slug: compression_middleware
async def compression_middleware(request: Request) -> Dict[str, Any]:
    """
    Compression Middleware
    Generated from middleware ID: mid_830e1cd620d04e65a5d5b6305bd9f3d8
    """
    try:
        from fastapi import FastAPI, Request, Response
        import os
        import gzip
        import brotli
        from typing import Optional

        def setup_compression_middleware(app: FastAPI) -> FastAPI:
            """
            Setup Compression middleware with configurable compression type, minimum size, and quality
            """

            # Get configuration from environment variables
            compression_type = os.getenv("COMPRESSION_TYPE", "gzip").lower()
            minimum_size_bytes = int(
                os.getenv("COMPRESSION_MINIMUM_SIZE_BYTES", "1000")
            )
            quality = int(os.getenv("COMPRESSION_QUALITY", "6"))

            # Validate compression type
            if compression_type not in ["gzip", "brotli"]:
                compression_type = "gzip"

            # Clamp quality values
            # Gzip: 0-9 (map 0-11 to 0-9)
            # Brotli: 0-11
            if compression_type == "gzip":
                quality = max(0, min(9, quality))
            else:  # brotli
                quality = max(0, min(11, quality))

            @app.middleware("http")
            async def compression_middleware(request: Request, call_next):
                # Process request
                response = await call_next(request)

                # Check if response should be compressed
                # Only compress if response has a body and meets minimum size requirement
                if response.status_code < 200 or response.status_code >= 300:
                    return response

                # Check Accept-Encoding header to see what client supports
                accept_encoding = request.headers.get("Accept-Encoding", "").lower()

                # Determine which compression to use based on client support and config
                use_compression = False
                encoding = None

                if compression_type == "brotli" and "br" in accept_encoding:
                    use_compression = True
                    encoding = "br"
                elif compression_type == "gzip" and (
                    "gzip" in accept_encoding or "*" in accept_encoding
                ):
                    use_compression = True
                    encoding = "gzip"
                elif compression_type == "brotli" and (
                    "gzip" in accept_encoding or "*" in accept_encoding
                ):
                    # Fallback to gzip if brotli not supported
                    use_compression = True
                    encoding = "gzip"
                    compression_type_used = "gzip"
                else:
                    return response

                # If already compressed, do nothing
                if response.headers.get("Content-Encoding"):
                    return response

                # Read response body
                response_body = b""
                async for chunk in response.body_iterator:
                    response_body += chunk

                # Helper to build an uncompressed response when we've already consumed the iterator
                def build_uncompressed_response() -> Response:
                    uncompressed_response = Response(
                        content=response_body,
                        status_code=response.status_code,
                        headers=dict(response.headers),
                        media_type=response.media_type,
                    )
                    # Ensure no Content-Encoding and correct Content-Length
                    if "Content-Encoding" in uncompressed_response.headers:
                        del uncompressed_response.headers["Content-Encoding"]
                    uncompressed_response.headers["Content-Length"] = str(
                        len(response_body)
                    )
                    return uncompressed_response

                # Check if body meets minimum size requirement
                if len(response_body) < minimum_size_bytes:
                    return build_uncompressed_response()

                # Compress the body
                try:
                    if encoding == "br":
                        compressed_body = brotli.compress(
                            response_body, quality=quality
                        )
                    else:  # gzip
                        compressed_body = gzip.compress(
                            response_body, compresslevel=quality
                        )

                    # Only use compression if it actually reduces size
                    if len(compressed_body) >= len(response_body):
                        return build_uncompressed_response()

                    # Create new response with compressed body
                    compressed_response = Response(
                        content=compressed_body,
                        status_code=response.status_code,
                        headers=dict(response.headers),
                        media_type=response.media_type,
                    )

                    # Set compression headers
                    compressed_response.headers["Content-Encoding"] = encoding
                    compressed_response.headers["Content-Length"] = str(
                        len(compressed_body)
                    )

                    # Remove Content-Length from original if it exists (we've set a new one)
                    if "Content-Length" in compressed_response.headers:
                        compressed_response.headers["Content-Length"] = str(
                            len(compressed_body)
                        )

                    return compressed_response

                except Exception:
                    # If compression fails, return original response
                    return build_uncompressed_response()

            return app

        return {}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Middleware error: {str(e)}")


# Middleware: Request Logger Middleware
# Slug: request_logger_middleware
async def request_logger_middleware(request: Request) -> Dict[str, Any]:
    """
    Request Logger Middleware
    Generated from middleware ID: mid_3edffaaf0d4c4c7cbfbfb52c9d1a7fd8
    """
    try:
        import os
        import time
        import logging
        import json
        from fastapi import FastAPI, Request, Response
        from typing import Dict, Any

        # Configure logging
        logging.basicConfig(level=logging.INFO)
        logger = logging.getLogger(__name__)

        def setup_request_logger_middleware(app: FastAPI) -> FastAPI:
            """
            Setup Request Logger middleware with configurable logging fields
            """

            # Get configuration from environment variables
            log_method = os.getenv("REQUEST_LOG_METHOD", "true").lower() == "true"
            log_status = os.getenv("REQUEST_LOG_STATUS", "true").lower() == "true"
            log_headers = os.getenv("REQUEST_LOG_HEADERS", "false").lower() == "true"
            log_body = os.getenv("REQUEST_LOG_BODY", "false").lower() == "true"
            log_url = os.getenv("REQUEST_LOG_URL", "true").lower() == "true"
            log_response_time = (
                os.getenv("REQUEST_LOG_RESPONSE_TIME", "true").lower() == "true"
            )
            log_query_params = (
                os.getenv("REQUEST_LOG_QUERY_PARAMS", "false").lower() == "true"
            )
            log_level = os.getenv("REQUEST_LOG_LEVEL", "INFO").upper()

            # Set log level
            numeric_level = getattr(logging, log_level, logging.INFO)
            logger.setLevel(numeric_level)

            @app.middleware("http")
            async def request_logger_middleware(request: Request, call_next):
                # Record start time
                start_time = time.time()

                # Extract request information
                method = request.method
                url = str(request.url)
                path = request.url.path
                query_params = dict(request.query_params)
                headers = dict(request.headers)

                # Get request body if needed
                body = None
                if log_body and request.method in ["POST", "PUT", "PATCH"]:
                    try:
                        body_bytes = await request.body()
                        if body_bytes:
                            body = body_bytes.decode("utf-8")
                            # Try to parse as JSON for better formatting
                            try:
                                body = json.loads(body)
                            except json.JSONDecodeError:
                                pass  # Keep as string if not valid JSON
                    except Exception:
                        body = "[Unable to read body]"

                # Process request
                response = await call_next(request)

                # Calculate response time
                process_time = time.time() - start_time
                response_time_ms = round(process_time * 1000, 3)

                # Build log message components
                log_parts = []

                if log_method:
                    log_parts.append(method)

                if log_url:
                    log_parts.append(path)

                if log_status:
                    log_parts.append(str(response.status_code))

                if log_response_time:
                    log_parts.append(f"{response_time_ms} ms")

                # Add additional info if enabled
                additional_info = []

                if log_query_params and query_params:
                    additional_info.append(f"query={query_params}")

                if log_headers and headers:
                    # Filter sensitive headers
                    filtered_headers = {
                        k: v
                        for k, v in headers.items()
                        if k.lower() not in ["authorization", "cookie", "x-api-key"]
                    }
                    if filtered_headers:
                        additional_info.append(f"headers={filtered_headers}")

                if log_body and body is not None:
                    # Truncate large bodies
                    body_str = str(body)
                    if len(body_str) > 500:
                        body_str = body_str[:500] + "... [truncated]"
                    additional_info.append(f"body={body_str}")

                # Combine all parts
                log_message = " ".join(log_parts)
                if additional_info:
                    log_message += " - " + " | ".join(additional_info)

                # Log the request
                if response.status_code >= 500:
                    logger.error(log_message)
                elif response.status_code >= 400:
                    logger.warning(log_message)
                else:
                    logger.info(log_message)

                # Add response time header
                response.headers["X-Process-Time"] = str(response_time_ms)

                return response

            return app

        return {}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Middleware error: {str(e)}")


# Middleware: Security Headers Middleware
# Slug: security_headers_middleware
async def security_headers_middleware(request: Request) -> Dict[str, Any]:
    """
    Security Headers Middleware
    Generated from middleware ID: mid_917a69a580d14aa8987a56acf7429602
    """
    try:
        from fastapi import FastAPI, Request, Response
        import os
        from typing import Optional, List
        from urllib.parse import urlparse

        def setup_security_headers_middleware(app: FastAPI) -> FastAPI:
            """
            Setup Security Headers middleware with configurable security headers, HTTPS enforcement, and trusted host validation
            """

            # Get configuration from environment variables
            enable_strict_transport_security = (
                os.getenv("SECURITY_HEADERS_STRICT_TRANSPORT_SECURITY", "false").lower()
                == "true"
            )
            enable_x_frame_options = (
                os.getenv("SECURITY_HEADERS_X_FRAME_OPTIONS", "false").lower() == "true"
            )
            enable_x_content_type_options = (
                os.getenv("SECURITY_HEADERS_X_CONTENT_TYPE_OPTIONS", "false").lower()
                == "true"
            )
            enable_content_security_policy = (
                os.getenv("SECURITY_HEADERS_CONTENT_SECURITY_POLICY", "false").lower()
                == "true"
            )
            enable_referer_policy = (
                os.getenv("SECURITY_HEADERS_REFERER_POLICY", "false").lower() == "true"
            )

            # HTTPS enforcement
            force_https = (
                os.getenv("SECURITY_HEADERS_FORCE_HTTPS", "false").lower() == "true"
            )

            # Trusted host validation
            trusted_host_enabled = (
                os.getenv("SECURITY_HEADERS_TRUSTED_HOST", "false").lower() == "true"
            )
            trusted_hosts = os.getenv("SECURITY_HEADERS_TRUSTED_HOST_LIST", "").split(
                ","
            )
            trusted_hosts = [host.strip() for host in trusted_hosts if host.strip()]

            # Security header values (with defaults). If env is unset or blank/whitespace, use defaults.
            strict_transport_security_value = (
                os.getenv("SECURITY_HEADERS_HSTS_VALUE") or ""
            ).strip() or "max-age=31536000; includeSubDomains"
            x_frame_options_value = (
                os.getenv("SECURITY_HEADERS_X_FRAME_OPTIONS_VALUE") or ""
            ).strip() or "DENY"
            x_content_type_options_value = (
                os.getenv("SECURITY_HEADERS_X_CONTENT_TYPE_OPTIONS_VALUE") or ""
            ).strip() or "nosniff"
            content_security_policy_value = (
                os.getenv("SECURITY_HEADERS_CSP_VALUE") or ""
            ).strip() or "default-src 'self'"
            referer_policy_value = (
                os.getenv("SECURITY_HEADERS_REFERER_POLICY_VALUE") or ""
            ).strip() or "strict-origin-when-cross-origin"

            @app.middleware("http")
            async def security_headers_middleware(request: Request, call_next):
                # Trusted host validation
                if trusted_host_enabled and trusted_hosts:
                    host = request.headers.get("Host", "")
                    # Remove port if present
                    host_without_port = host.split(":")[0] if ":" in host else host

                    # Check if host is in trusted list
                    if host_without_port not in trusted_hosts:
                        return Response(content="Invalid Host header", status_code=400)

                # Force HTTPS redirect
                if force_https:
                    # Check if request is HTTP (not HTTPS)
                    url = str(request.url)
                    if url.startswith("http://"):
                        # Get the HTTPS URL
                        https_url = url.replace("http://", "https://", 1)
                        return Response(
                            status_code=301, headers={"Location": https_url}
                        )

                # Process request
                response = await call_next(request)

                # Add security headers based on configuration
                if enable_strict_transport_security:
                    response.headers["Strict-Transport-Security"] = (
                        strict_transport_security_value
                    )

                if enable_x_frame_options:
                    response.headers["X-Frame-Options"] = x_frame_options_value

                if enable_x_content_type_options:
                    response.headers["X-Content-Type-Options"] = (
                        x_content_type_options_value
                    )

                if enable_content_security_policy:
                    response.headers["Content-Security-Policy"] = (
                        content_security_policy_value
                    )

                if enable_referer_policy:
                    response.headers["Referer-Policy"] = referer_policy_value

                return response

            return app

        return {}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Middleware error: {str(e)}")


# Middleware: Rate Limiter Middleware
# Slug: rate_limiter_middleware
async def rate_limiter_middleware(request: Request) -> Dict[str, Any]:
    """
    Rate Limiter Middleware
    Generated from middleware ID: mid_1d28c4d65c0940faa1ea57114330213b
    """
    try:
        from fastapi import FastAPI, Request, Response, HTTPException
        import os
        import time
        import asyncio
        from typing import Dict, Tuple
        from collections import defaultdict

        def setup_rate_limiter_middleware(app: FastAPI) -> FastAPI:
            """
            Setup Rate Limiter middleware with configurable capacity, refill rate, and exempted paths
            Uses token bucket algorithm for rate limiting
            """

            # Get configuration from environment variables
            capacity = int(
                os.getenv("RATE_LIMITER_CAPACITY", "2000")
            )  # Maximum requests per minute
            refill_rate = int(
                os.getenv("RATE_LIMITER_REFILL_RATE", "600")
            )  # Tokens added per minute
            exempted_path = os.getenv("RATE_LIMITER_EXEMPTED_PATH", "")

            # Validate configuration
            if capacity <= 0:
                capacity = 2000
            if refill_rate <= 0:
                refill_rate = 600
            if refill_rate > capacity:
                refill_rate = capacity  # Refill rate cannot exceed capacity

            # Token bucket storage: {client_id: (tokens, last_refill_time)}
            token_buckets: Dict[str, Tuple[float, float]] = defaultdict(
                lambda: (float(capacity), time.time())
            )

            # Lock for thread-safe access to token buckets
            bucket_lock = asyncio.Lock()

            def get_client_id(request: Request) -> str:
                """
                Get client identifier (IP address) for rate limiting
                """
                # Try to get real IP from various headers (for proxied requests)
                forwarded_for = request.headers.get("X-Forwarded-For")
                if forwarded_for:
                    # X-Forwarded-For can contain multiple IPs, take the first one
                    client_ip = forwarded_for.split(",")[0].strip()
                else:
                    real_ip = request.headers.get("X-Real-IP")
                    if real_ip:
                        client_ip = real_ip
                    else:
                        client_ip = request.client.host if request.client else "unknown"

                return client_ip

            def is_path_exempted(path: str, exempted_path: str) -> bool:
                """
                Check if the request path is exempted from rate limiting
                """
                if not exempted_path:
                    return False

                # Exact match or prefix match
                return path == exempted_path or path.startswith(
                    exempted_path.rstrip("/") + "/"
                )

            def refill_tokens(client_id: str) -> Tuple[float, float]:
                """
                Refill tokens for a client based on elapsed time
                Returns (current_tokens, last_refill_time)
                Note: This should be called within the bucket_lock context
                """
                current_time = time.time()
                tokens, last_refill = token_buckets[client_id]

                # Calculate time elapsed since last refill (in minutes)
                elapsed_minutes = (current_time - last_refill) / 60.0

                # Calculate tokens to add
                tokens_to_add = elapsed_minutes * refill_rate

                # Refill tokens (but don't exceed capacity)
                new_tokens = min(capacity, tokens + tokens_to_add)

                # Update last refill time
                new_last_refill = current_time

                # Update bucket
                token_buckets[client_id] = (new_tokens, new_last_refill)

                return (new_tokens, new_last_refill)

            async def consume_token(client_id: str) -> bool:
                """
                Try to consume a token from the client's bucket
                Returns True if token was consumed, False if rate limit exceeded
                """
                async with bucket_lock:
                    tokens, last_refill = refill_tokens(client_id)

                    if tokens >= 1.0:
                        # Consume one token
                        token_buckets[client_id] = (tokens - 1.0, last_refill)
                        return True
                    else:
                        # Rate limit exceeded
                        return False

            @app.middleware("http")
            async def rate_limiter_middleware(request: Request, call_next):
                # Get request path
                path = request.url.path

                # Check if path is exempted
                if is_path_exempted(path, exempted_path):
                    # Process request without rate limiting
                    response = await call_next(request)
                    return response

                # Get client identifier
                client_id = get_client_id(request)

                # Try to consume a token
                allowed = await consume_token(client_id)

                if not allowed:
                    # Rate limit exceeded
                    raise HTTPException(
                        status_code=429,
                        detail="Rate limit exceeded. Too many requests.",
                        headers={
                            "Retry-After": "60",  # Suggest retrying after 60 seconds
                            "X-RateLimit-Limit": str(capacity),
                            "X-RateLimit-Remaining": "0",
                        },
                    )

                # Process request
                response = await call_next(request)

                # Add rate limit headers to response
                async with bucket_lock:
                    tokens, _ = refill_tokens(client_id)
                    remaining = max(0, int(tokens))
                    response.headers["X-RateLimit-Limit"] = str(capacity)
                    response.headers["X-RateLimit-Remaining"] = str(remaining)

                return response

            return app

        return {}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Middleware error: {str(e)}")


# Middleware: Request ID Middleware
# Slug: request_id_middleware
async def request_id_middleware(request: Request) -> Dict[str, Any]:
    """
    Request ID Middleware
    Generated from middleware ID: mid_564edecec24c43d7b5f118e62db5bba9
    """
    try:
        from fastapi import FastAPI, Request, Response
        import os
        import uuid
        import json
        from typing import Optional, Dict, Any

        def setup_request_id_middleware(app: FastAPI) -> FastAPI:
            """
            Setup Request ID middleware with configurable ID type and custom profile
            """

            # Get configuration from environment variables
            id_type = os.getenv("REQUEST_ID_TYPE", "uuid").lower()
            custom_profile_json = os.getenv("REQUEST_ID_CUSTOM_PROFILE", "")
            header_name = os.getenv("REQUEST_ID_HEADER_NAME", "X-Request-ID")

            # Parse custom profile if provided
            custom_profile: Optional[Dict[str, Any]] = None
            if custom_profile_json:
                try:
                    custom_profile = json.loads(custom_profile_json)
                except json.JSONDecodeError:
                    custom_profile = None

            # Validate ID type
            valid_id_types = ["uuid", "x-request-id", "custom"]
            if id_type not in valid_id_types:
                id_type = "uuid"

            def generate_request_id(request: Request) -> str:
                """
                Generate or extract request ID based on configured ID type
                """
                if id_type == "x-request-id":
                    # Use existing X-Request-ID header if present, otherwise generate UUID
                    existing_id = request.headers.get(
                        "X-Request-ID"
                    ) or request.headers.get("x-request-id")
                    if existing_id:
                        return existing_id
                    return str(uuid.uuid4())

                elif id_type == "custom" and custom_profile:
                    # Use custom profile to generate ID
                    # Custom profile can specify:
                    # - prefix: string prefix for the ID
                    # - suffix: string suffix for the ID
                    # - format: "uuid" or "hex" or "numeric"
                    # - length: length for hex/numeric formats

                    prefix = custom_profile.get("prefix", "")
                    suffix = custom_profile.get("suffix", "")
                    format_type = custom_profile.get("format", "uuid").lower()
                    length = int(custom_profile.get("length", 16))

                    if format_type == "uuid":
                        generated_id = str(uuid.uuid4())
                    elif format_type == "hex":
                        generated_id = uuid.uuid4().hex[:length]
                    elif format_type == "numeric":
                        # Generate numeric ID from UUID
                        generated_id = str(uuid.uuid4().int)[:length]
                    else:
                        generated_id = str(uuid.uuid4())

                    # Combine prefix, generated ID, and suffix
                    return f"{prefix}{generated_id}{suffix}"

                else:
                    # Default: generate UUID
                    return str(uuid.uuid4())

            @app.middleware("http")
            async def request_id_middleware(request: Request, call_next):
                # Generate or extract request ID
                request_id = generate_request_id(request)

                # Store request ID in request state for use in other middleware/handlers
                request.state.request_id = request_id

                # Process request
                response = await call_next(request)

                # Add request ID to response headers
                response.headers[header_name] = request_id

                return response

            return app

        return {}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Middleware error: {str(e)}")


# Middleware Group Dependency Functions


async def default69_dependency(request: Request) -> Dict[str, Any]:
    """
    Dependency function for middleware group: default69
    Executes all middlewares in the group in sequence
    """
    result = {}

    # Execute request_id_middleware
    middleware_result = await request_id_middleware(request)
    if isinstance(middleware_result, dict):
        result.update(middleware_result)
        # Store middleware variables in request.state for API handlers to access
        for key, value in middleware_result.items():
            setattr(request.state, key, value)

    # Execute cors_middleware
    middleware_result = await cors_middleware(request)
    if isinstance(middleware_result, dict):
        result.update(middleware_result)
        # Store middleware variables in request.state for API handlers to access
        for key, value in middleware_result.items():
            setattr(request.state, key, value)

    # Execute request_logger_middleware
    middleware_result = await request_logger_middleware(request)
    if isinstance(middleware_result, dict):
        result.update(middleware_result)
        # Store middleware variables in request.state for API handlers to access
        for key, value in middleware_result.items():
            setattr(request.state, key, value)

    return result


async def default_dependency(request: Request) -> Dict[str, Any]:
    """
    Dependency function for middleware group: default
    Executes all middlewares in the group in sequence
    """
    result = {}

    # Execute security_headers_middleware
    middleware_result = await security_headers_middleware(request)
    if isinstance(middleware_result, dict):
        result.update(middleware_result)
        # Store middleware variables in request.state for API handlers to access
        for key, value in middleware_result.items():
            setattr(request.state, key, value)

    # Execute decrypt_token_middleware
    middleware_result = await decrypt_token_middleware(request)
    if isinstance(middleware_result, dict):
        result.update(middleware_result)
        # Store middleware variables in request.state for API handlers to access
        for key, value in middleware_result.items():
            setattr(request.state, key, value)

    # Execute compression_middleware
    middleware_result = await compression_middleware(request)
    if isinstance(middleware_result, dict):
        result.update(middleware_result)
        # Store middleware variables in request.state for API handlers to access
        for key, value in middleware_result.items():
            setattr(request.state, key, value)

    # Execute request_id_middleware
    middleware_result = await request_id_middleware(request)
    if isinstance(middleware_result, dict):
        result.update(middleware_result)
        # Store middleware variables in request.state for API handlers to access
        for key, value in middleware_result.items():
            setattr(request.state, key, value)

    # Execute ip_filter_middleware
    middleware_result = await ip_filter_middleware(request)
    if isinstance(middleware_result, dict):
        result.update(middleware_result)
        # Store middleware variables in request.state for API handlers to access
        for key, value in middleware_result.items():
            setattr(request.state, key, value)

    # Execute rate_limiter_middleware
    middleware_result = await rate_limiter_middleware(request)
    if isinstance(middleware_result, dict):
        result.update(middleware_result)
        # Store middleware variables in request.state for API handlers to access
        for key, value in middleware_result.items():
            setattr(request.state, key, value)

    # Execute request_logger_middleware
    middleware_result = await request_logger_middleware(request)
    if isinstance(middleware_result, dict):
        result.update(middleware_result)
        # Store middleware variables in request.state for API handlers to access
        for key, value in middleware_result.items():
            setattr(request.state, key, value)

    # Execute cors_middleware
    middleware_result = await cors_middleware(request)
    if isinstance(middleware_result, dict):
        result.update(middleware_result)
        # Store middleware variables in request.state for API handlers to access
        for key, value in middleware_result.items():
            setattr(request.state, key, value)

    return result
