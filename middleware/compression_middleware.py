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
    minimum_size_bytes = int(os.getenv("COMPRESSION_MINIMUM_SIZE_BYTES", "1000"))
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
            uncompressed_response.headers["Content-Length"] = str(len(response_body))
            return uncompressed_response

        # Check if body meets minimum size requirement
        if len(response_body) < minimum_size_bytes:
            return build_uncompressed_response()

        # Compress the body
        try:
            if encoding == "br":
                compressed_body = brotli.compress(response_body, quality=quality)
            else:  # gzip
                compressed_body = gzip.compress(response_body, compresslevel=quality)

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
            compressed_response.headers["Content-Length"] = str(len(compressed_body))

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
