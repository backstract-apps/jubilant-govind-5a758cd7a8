from middleware.request_log_storage.handler import install_request_log_db_handler
from middleware.request_log_storage.loguru_sink import install_loguru_db_sink

# Install for the middleware logger; controlled by env REQUEST_LOG_DB_ENABLED=true|false
install_request_log_db_handler()
install_loguru_db_sink()