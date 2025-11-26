from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app import snowflake_client

app = FastAPI(title="CSE5114 Visualization API")

frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
allow_origins = sorted({frontend_origin, "http://localhost:5173"})
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def read_health() -> dict[str, str]:
    """Health-check endpoint used by container orchestrations."""
    return {"status": "ok"}


@app.get("/api/message")
def read_message() -> dict[str, str]:
    return {"message": "Hello from FastAPI"}


@app.get("/api/snowflake/ping")
def snowflake_ping() -> dict[str, Any]:
    """Run a light-weight query to prove the Snowflake connection works."""

    if not snowflake_client.is_enabled():
        raise HTTPException(
            status_code=503,
            detail="Snowflake integration disabled. Set WRITE_SNOWFLAKE=true to enable.",
        )

    try:
        return snowflake_client.fetch_session_context()
    except snowflake_client.SnowflakeConfigurationError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except snowflake_client.SnowflakeUnavailable as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
