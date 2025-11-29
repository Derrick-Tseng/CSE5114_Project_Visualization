"""Snowflake connectivity helpers used by the FastAPI application."""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from typing import Any, Dict, Optional

import snowflake.connector
from cryptography.hazmat.primitives import serialization
from snowflake.connector import SnowflakeConnection
from snowflake.connector.errors import Error as SnowflakeError

_BOOL_TRUTHY = {"1", "true", "yes", "on"}


class SnowflakeConfigurationError(RuntimeError):
    """Raised when the Snowflake configuration is incomplete."""


class SnowflakeDisabled(RuntimeError):
    """Raised when Snowflake access is disabled via environment variables."""


class SnowflakeUnavailable(RuntimeError):
    """Raised when Snowflake cannot be reached."""


@dataclass(frozen=True)
class SnowflakeConfig:
    enabled: bool
    url: Optional[str]
    account: Optional[str]
    user: Optional[str]
    password: Optional[str]
    database: Optional[str]
    schema: Optional[str]
    warehouse: Optional[str]
    role: Optional[str]
    authenticator: Optional[str]
    private_key_b64: Optional[str]
    private_key_passphrase: Optional[str]
    # ← 新增，用于 Programmatic Access Token / OAuth
    # token: Optional[str] = None

@lru_cache(maxsize=1)
def get_config() -> SnowflakeConfig:
    url = os.getenv("SF_URL")
    account = _account_from_url(url)
    enabled = _env_bool("WRITE_SNOWFLAKE", default=False)

    return SnowflakeConfig(
        enabled=enabled,
        url=url,
        account=account,
        user=os.getenv("SF_USER"),
        password=os.getenv("SF_PASSWORD"),
        database=os.getenv("SF_DATABASE"),
        schema=os.getenv("SF_SCHEMA"),
        warehouse=os.getenv("SF_WAREHOUSE"),
        role=os.getenv("SF_ROLE"),
        authenticator=os.getenv("SF_AUTHENTICATOR", "snowflake"),
        private_key_b64=os.getenv("SF_PRIVATE_KEY_B64"),
        private_key_passphrase=os.getenv("SF_PRIVATE_KEY_PASSPHRASE"),
        # ← 新增，将 SF_TOKEN 注入 config
        # token=os.getenv("SF_TOKEN"),
    )


def is_enabled() -> bool:
    """Return True if Snowflake access is enabled."""

    config = get_config()
    return config.enabled


def get_connection() -> SnowflakeConnection:
    """Create a fresh Snowflake connection using the current configuration."""

    config = get_config()
    if not config.enabled:
        raise SnowflakeDisabled("Snowflake access disabled. Set WRITE_SNOWFLAKE=true to enable.")

    params = _build_connect_params(config)

    try:
        return snowflake.connector.connect(**params)
    except SnowflakeError as exc:  # pragma: no cover - connector handles specifics
        raise SnowflakeUnavailable(str(exc)) from exc


def fetch_session_context() -> Dict[str, Any]:
    """Return minimal context values proving the Snowflake session works."""

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT CURRENT_VERSION(), CURRENT_REGION(), CURRENT_ACCOUNT(), CURRENT_DATABASE(), "
                "CURRENT_SCHEMA(), CURRENT_WAREHOUSE(), CURRENT_ROLE(), CURRENT_TIMESTAMP()"
            )
            row = cursor.fetchone()

    if not row:
        raise SnowflakeUnavailable("Snowflake returned no data for session context query.")

    version, region, account, database, schema, warehouse, role, current_ts = row
    timestamp = current_ts.isoformat() if isinstance(current_ts, datetime) else current_ts

    return {
        "version": version,
        "region": region,
        "account": account,
        "database": database,
        "schema": schema,
        "warehouse": warehouse,
        "role": role,
        "timestamp": timestamp,
    }


def _build_connect_params(config: SnowflakeConfig) -> Dict[str, Any]:
    missing = [name for name in ("account", "user") if not getattr(config, name)]
    if missing:
        raise SnowflakeConfigurationError(
            "Missing required Snowflake settings: " + ", ".join(missing)
        )

    params: Dict[str, Any] = {
        "account": config.account,
        "user": config.user,
        "database": config.database,
        "schema": config.schema,
        "warehouse": config.warehouse,
        "role": config.role,
        "authenticator": config.authenticator,
    }

    private_key = _load_private_key(config)
    if private_key is not None:
        params["private_key"] = private_key
    elif config.password:
        params["password"] = config.password

    if "private_key" not in params and "password" not in params:
        raise SnowflakeConfigurationError(
            "Provide either SF_PRIVATE_KEY_B64 or SF_PASSWORD for Snowflake authentication."
        )

    # Remove keys with None values to avoid connector warnings
    return {key: value for key, value in params.items() if value is not None}

# def _build_connect_params(config: SnowflakeConfig) -> Dict[str, Any]:
#     missing = [name for name in ("account", "user") if not getattr(config, name)]
#     if missing:
#         raise SnowflakeConfigurationError(
#             "Missing required Snowflake settings: " + ", ".join(missing)
#         )

#     params: Dict[str, Any] = {
#         "account": config.account,
#         "user": config.user,
#         "database": config.database,
#         "schema": config.schema,
#         "warehouse": config.warehouse,
#         "role": config.role,
#     }

#     # --- ① 如果 authenticator=oauth，则使用 Programmatic Token ---
#     if config.authenticator == "oauth":
#         if not config.token:
#             raise SnowflakeConfigurationError("SF_TOKEN is required for OAuth authentication.")
#         params["authenticator"] = "oauth"
#         params["token"] = config.token
#         return params  # ← OAuth 不需要继续检查密码/私钥

#     # --- ② Key pair 认证 ---
#     private_key = _load_private_key(config)
#     if private_key is not None:
#         params["private_key"] = private_key
#         params["authenticator"] = "snowflake"
#         return params

#     # --- ③ Password 认证 ---
#     if config.password:
#         params["password"] = config.password
#         params["authenticator"] = "snowflake"
#         return params

#     # --- ④ 都没有，报错 ---
#     raise SnowflakeConfigurationError(
#         "Provide either SF_TOKEN (OAuth), SF_PRIVATE_KEY_B64, or SF_PASSWORD for Snowflake authentication."
#     )



def _load_private_key(config: SnowflakeConfig):
    if not config.private_key_b64:
        return None

    try:
        key_bytes = base64.b64decode(config.private_key_b64)
    except (ValueError, TypeError) as exc:
        raise SnowflakeConfigurationError("SF_PRIVATE_KEY_B64 is not valid base64 data.") from exc

    passphrase = (
        config.private_key_passphrase.encode("utf-8")
        if config.private_key_passphrase
        else None
    )

    try:
        return serialization.load_pem_private_key(key_bytes, password=passphrase)
    except ValueError as exc:
        raise SnowflakeConfigurationError("Unable to parse provided Snowflake private key.") from exc


def _account_from_url(url: Optional[str]) -> Optional[str]:
    if not url:
        return None

    sanitized = url.replace("https://", "").replace("http://", "")
    suffix = ".snowflakecomputing.com"
    if sanitized.endswith(suffix):
        sanitized = sanitized[: -len(suffix)]
    return sanitized or None


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in _BOOL_TRUTHY