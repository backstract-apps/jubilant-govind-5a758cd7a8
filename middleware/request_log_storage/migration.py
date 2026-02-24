from sqlalchemy import text
from database import engine


DDL = """
CREATE TABLE IF NOT EXISTS mayson_request_logger (
    
    
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    

    method TEXT,
    path TEXT,
    status_code INTEGER,
    
    
    duration_ms REAL,
    
    
    client_ip TEXT,
    user_agent TEXT,
    content_length INTEGER,
    query_params TEXT,
    style TEXT,
    message TEXT


);

"""


def run() -> None:
    with engine.connect() as conn:
        conn.execute(text(DDL))
        conn.commit()


if __name__ == "__main__":
    run()


