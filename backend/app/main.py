from __future__ import annotations

import os
from typing import Any, Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app import controllers, snowflake_client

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


@app.get("/api/map")
def read_map_data() -> dict[str, Any]:
    return controllers.get_map_data()


@app.get("/api/detail")
def read_detail_data(
    fips: str = Query(
        ...,
        min_length=1,
        description="Region used to fetch detail panel data.",
    ),
) -> dict[str, Any]:
    fips_to_region = {
        "13089": "Atlanta",
        "25025": "Boston", 
        "17031": "Chicago",
        "08031": "Denver",
        "48201": "Houston",
        "06037": "Los Angeles",
        "12086": "Miami",
        "27123": "Minneapolis",
        "36061": "New York City",
        "06075": "San Francisco",
        "53033": "Seattle",
        "29189": "St. Louis",
        "11001": "Washington D.C.",
    }
    
    region = fips_to_region.get(fips)
    if region is None:
        raise HTTPException(status_code=404, detail=f"Region not found for FIPS code: {fips}")

    return controllers.get_detail_data(region=region)


TrendQuery = Annotated[
    controllers.TrendType,
    Query(
        ...,
        alias="type",
        description="Trend category (pollutant_pm25, pollutant_no2, pollutant_ozone, gdp, population)",
    ),
]


@app.get("/api/trend")
def read_trend_data(
    trend_type: TrendQuery,
) -> dict[str, Any]:
    try:
        return controllers.get_trend_data(trend_type=trend_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# @app.get("/api/snowflake/ping")
# def snowflake_ping() -> dict[str, Any]:
#     """Run a light-weight query to prove the Snowflake connection works."""

#     if not snowflake_client.is_enabled():
#         raise HTTPException(
#             status_code=503,
#             detail="Snowflake integration disabled. Set WRITE_SNOWFLAKE=true to enable.",
#         )

#     try:
#         return snowflake_client.fetch_session_context()
#     except snowflake_client.SnowflakeConfigurationError as exc:
#         raise HTTPException(status_code=500, detail=str(exc)) from exc
#     except snowflake_client.SnowflakeUnavailable as exc:
#         raise HTTPException(status_code=502, detail=str(exc)) from exc
