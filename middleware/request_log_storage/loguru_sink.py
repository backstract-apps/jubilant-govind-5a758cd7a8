import os
import re
from typing import Any, Dict

from loguru import logger

from .repository import log_raw_message_to_db, ensure_table_exists, log_request_to_db
from .formatters import normalize_log_format_from_env

_SINK_INSTALLED = False


def _parse_loguru_message(message: str) -> Dict[str, Any]:
    """
    Parse the log message with all fields
    """
    data: Dict[str, Any] = {}
    try:
        m = re.search(r"(GET|POST|PUT|PATCH|DELETE|OPTIONS|HEAD)\s+(\S+?)(?:\s+query_params=|\s+Status:)", message)
        if m:
            data["method"] = m.group(1)
            data["path"] = m.group(2)
        
        # Extract query params if present
        q = re.search(r"query_params=(\{[^}]+\})", message)
        if q:
            data["query_params"] = q.group(1)
        
        s = re.search(r"Status:\s+(\d{3})", message)
        if s:
            data["status_code"] = int(s.group(1))
        
        t = re.search(r"Time:\s*([0-9]+(?:\.[0-9]+)?)ms", message)
        if t:
            data["duration_ms"] = float(t.group(1))
        
        # Extract client_ip
        ip = re.search(r"client_ip=(\S+)", message)
        if ip and ip.group(1) != "None":
            data["client_ip"] = ip.group(1)
        
        # Extract user_agent
        ua = re.search(r"user_agent=([^\s]+(?:\s+[^\s]+)*?)(?:\s+content_length=|\s+⏱️)", message)
        if ua and ua.group(1) != "None":
            data["user_agent"] = ua.group(1)
        
        # Extract content_length
        cl = re.search(r"content_length=(\d+)", message)
        if cl:
            data["content_length"] = int(cl.group(1))
        
    except Exception as e:
        # Log parsing errors to help debug
        print(f"[DEBUG] Error parsing loguru message: {e}")
        print(f"[DEBUG] Message was: {message[:200]}")
    return data


def _sink(message):
    try:
        # Loguru passes a Message object when serialize=False
        # Extract the actual text from the message
        if hasattr(message, 'record'):
            text = message.record.get('message', '')
        elif isinstance(message, str):
            text = message
        else:
            text = str(message)
        
        text = text.strip()
        
        # Debug: Print what we're receiving
        if os.getenv("DEBUG_REQUEST_LOGGER", "false").lower() == "true":
            print(f"[DEBUG] Sink received: {text[:200]}")
        
        parsed = _parse_loguru_message(text)
        
        if not parsed:
            # Log when parsing returns empty
            if os.getenv("DEBUG_REQUEST_LOGGER", "false").lower() == "true":
                print(f"[DEBUG] Parsing returned empty dict for: {text[:200]}")
            return
        
        # Debug: Print parsed data
        if os.getenv("DEBUG_REQUEST_LOGGER", "false").lower() == "true":
            print(f"[DEBUG] Parsed data: {parsed}")
        
        # Use the configured log format instead of hardcoded "App"
        style = normalize_log_format_from_env()
        
        if os.getenv("DEBUG_REQUEST_LOGGER", "false").lower() == "true":
            print(f"[DEBUG] Using style: {style}")
        
        log_request_to_db(parsed, style=style)
        
    except Exception as e:
        # IMPORTANT: Don't swallow exceptions silently - at least print them
        print(f"[ERROR] Failed to log request to DB: {e}")
        import traceback
        traceback.print_exc()


def install_loguru_db_sink() -> None:
    global _SINK_INSTALLED
    if _SINK_INSTALLED:
        return
    enabled = (os.getenv("REQUEST_LOG_DB_ENABLED", "true") or "true").strip().lower() == "true"
    if not enabled:
        return
    ensure_table_exists()
    # Add a level threshold of INFO to match the app's typical request logs
    # Use serialize=False to get plain text, not JSON
    logger.add(_sink, level="INFO", serialize=False, format="{message}")
    _SINK_INSTALLED = True
