import ipaddress
import os
import re
import socket
from collections.abc import Callable
from typing import Any
from urllib.parse import urlparse

import asyncpg

from src.ai.config import AISettings, get_ai_settings
from src.engine.registry import BaseReaction, BaseService, ServiceRegistry

_METADATA_HOSTS = frozenset({"169.254.169.254", "metadata.google.internal"})
_SQL_LINE_COMMENT_RE = re.compile(r"--[^\n]*")
_SQL_BLOCK_COMMENT_RE = re.compile(r"/\*[\s\S]*?\*/")
_SQL_STRING_LITERAL_RE = re.compile(r"'(?:''|[^'])*'")
_ALLOWED_START_KEYWORDS = frozenset({"select", "with", "explain"})
_FORBIDDEN_SQL_KEYWORDS = re.compile(
    r"(?i)\b(?:"
    r"insert|update|delete|drop|alter|truncate|create|grant|revoke|"
    r"copy|call|do|execute|vacuum|reindex|set|reset|lock|listen|notify|"
    r"pg_read_file|pg_read_binary_file|pg_write_file|pg_ls_dir|"
    r"pg_terminate_backend|pg_cancel_backend|dblink|dblink_exec|lo_import|lo_export"
    r")\b"
)

HostResolver = Callable[[str], list[str]]
_CUSTOM_HOST_RESOLVER: HostResolver | None = None


def configure_db_host_resolver(resolver: HostResolver | None) -> None:
    """Allow dependency injection of DNS resolution (used in unit tests for SSRF checks)."""
    global _CUSTOM_HOST_RESOLVER
    _CUSTOM_HOST_RESOLVER = resolver


class DatabaseToolError(Exception):
    """Structured error for external read-only PostgreSQL tool failures."""

    def __init__(self, message: str, *, status_code: int = 422) -> None:
        super().__init__(message)
        self.status_code = status_code


def _default_resolve_host(hostname: str) -> list[str]:
    infos = socket.getaddrinfo(hostname, None, proto=socket.IPPROTO_TCP)
    return sorted({info[4][0] for info in infos if info[4]})


def _internal_blocked_hosts(settings: AISettings) -> set[str]:
    blocked = set(_METADATA_HOSTS)
    raw_db_url = os.getenv("DATABASE_URL", "")
    if raw_db_url:
        parsed_internal = urlparse(raw_db_url)
        if parsed_internal.hostname:
            blocked.add(parsed_internal.hostname.lower())
    for item in settings.ai_db_internal_host_blocklist.split(","):
        cleaned = item.strip().lower()
        if cleaned:
            blocked.add(cleaned)
    return blocked


def _is_forbidden_ip(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified


def validate_external_db_host(hostname: str, settings: AISettings) -> None:
    """Block SSRF against cloud metadata, AREA's internal DB, and private/loopback IPs."""
    host = hostname.strip().lower()
    if not host:
        raise DatabaseToolError("Database host is required.", status_code=422)

    if host in _internal_blocked_hosts(settings):
        raise DatabaseToolError(
            f"Database host '{host}' is blocked (internal/metadata host).",
            status_code=403,
        )

    if settings.ai_db_allow_private_hosts:
        return

    try:
        ipaddress.ip_address(host)
        ips = [host]
    except ValueError:
        resolver = _CUSTOM_HOST_RESOLVER or _default_resolve_host
        try:
            ips = resolver(host)
        except OSError as exc:
            raise DatabaseToolError(f"Could not resolve database host '{host}': {exc}", status_code=422) from exc

    if not ips:
        raise DatabaseToolError(f"Database host '{host}' resolved to no IP addresses.", status_code=422)

    for ip_str in ips:
        if _is_forbidden_ip(ip_str):
            raise DatabaseToolError(
                f"Database host '{host}' resolves to blocked private/loopback address.",
                status_code=403,
            )


def _parse_connection_params(credentials: dict[str, Any], settings: AISettings) -> dict[str, Any]:
    raw_url = str(credentials.get("connection_url") or credentials.get("database_url") or "").strip()
    if raw_url:
        parsed = urlparse(raw_url)
        if parsed.scheme not in {"postgres", "postgresql"}:
            raise DatabaseToolError("Database connection_url must use postgresql:// scheme.", status_code=422)
        if not parsed.hostname:
            raise DatabaseToolError("Database connection_url is missing a hostname.", status_code=422)
        validate_external_db_host(parsed.hostname, settings)
        ssl_mode = str(credentials.get("sslmode") or "").strip().lower() or None
        return {
            "dsn": raw_url,
            "ssl": "require" if ssl_mode == "require" else (False if ssl_mode == "disable" else None),
        }

    host = str(credentials.get("host") or "").strip()
    database = str(credentials.get("database") or "").strip()
    user = str(credentials.get("username") or credentials.get("user") or "").strip()
    password = str(credentials.get("password") or "")
    port_raw = credentials.get("port", 5432)
    try:
        port = int(port_raw)
    except (TypeError, ValueError) as exc:
        raise DatabaseToolError("Database port must be an integer.", status_code=422) from exc
    if not (1 <= port <= 65535):
        raise DatabaseToolError("Database port must be between 1 and 65535.", status_code=422)
    if not host or not database or not user:
        raise DatabaseToolError(
            "Provide either connection_url or host, database, and username for PostgreSQL.",
            status_code=422,
        )
    validate_external_db_host(host, settings)
    ssl_mode = str(credentials.get("sslmode") or "prefer").strip().lower()
    ssl_arg: str | bool | None = "require" if ssl_mode == "require" else (False if ssl_mode == "disable" else None)
    return {
        "host": host,
        "port": port,
        "database": database,
        "user": user,
        "password": password,
        "ssl": ssl_arg,
    }


def validate_readonly_sql(query: str) -> str:
    """Validate that a SQL query is a single read-only SELECT/WITH/EXPLAIN statement."""
    cleaned = query.strip()
    if not cleaned:
        raise DatabaseToolError("SQL query must not be empty.", status_code=422)

    no_comments = _SQL_BLOCK_COMMENT_RE.sub(" ", _SQL_LINE_COMMENT_RE.sub(" ", cleaned)).strip()
    if no_comments.endswith(";"):
        no_comments = no_comments[:-1].strip()
    if not no_comments:
        raise DatabaseToolError("SQL query must not be empty.", status_code=422)

    # Strip string literals before checking for stacked statements or forbidden keywords
    scrubbed = _SQL_STRING_LITERAL_RE.sub("''", no_comments)
    if ";" in scrubbed:
        raise DatabaseToolError("Multiple SQL statements are forbidden in read-only mode.", status_code=422)

    first_word = scrubbed.split(None, 1)[0].lower()
    if first_word not in _ALLOWED_START_KEYWORDS:
        raise DatabaseToolError(
            f"Only SELECT, WITH, or EXPLAIN queries are permitted (got '{first_word.upper()}').",
            status_code=422,
        )
    match = _FORBIDDEN_SQL_KEYWORDS.search(scrubbed)
    if match is not None:
        raise DatabaseToolError(
            f"Forbidden SQL keyword '{match.group(0).upper()}' in read-only query.",
            status_code=422,
        )
    return no_comments


def _json_safe_cell(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


class PostgresQueryReadonlyReaction(BaseReaction):
    """Execute a safe read-only SELECT query against a user's external PostgreSQL database."""

    name = "query_readonly"
    description = (
        "Run a single read-only SELECT/WITH SQL query on the user's external PostgreSQL database "
        "(SSRF-protected, bounded rows, READ ONLY transaction)."
    )
    output_keys = frozenset({"columns", "rows", "row_count", "truncated", "query_executed"})
    required_params = frozenset({"query"})
    sample_output = {
        "columns": ["id", "name", "status"],
        "rows": [{"id": 1, "name": "example", "status": "open"}],
        "row_count": 1,
        "truncated": False,
        "query_executed": "SELECT id, name, status FROM items LIMIT 50",
    }

    async def execute(
        self,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        settings = get_ai_settings()
        conn_params = _parse_connection_params(credentials, settings)
        sql = validate_readonly_sql(str(config.get("query") or ""))
        raw_max_rows = config.get("max_rows", settings.ai_db_default_max_rows)
        try:
            max_rows = max(1, min(int(raw_max_rows), settings.ai_db_max_rows_limit))
        except (TypeError, ValueError):
            max_rows = settings.ai_db_default_max_rows

        first_word = sql.split(None, 1)[0].lower()
        effective_sql = (
            f"SELECT * FROM ({sql}) AS _area_q LIMIT {max_rows + 1}" if first_word in {"select", "with"} else sql
        )
        connect_timeout = min(timeout_sec or 5.0, 10.0)
        stmt_timeout_ms = min(settings.ai_db_statement_timeout_ms, int(connect_timeout * 1000))

        conn = await asyncpg.connect(**conn_params, timeout=connect_timeout)
        try:
            async with conn.transaction(readonly=True):
                await conn.execute(f"SET LOCAL statement_timeout = {int(stmt_timeout_ms)}")
                records = await conn.fetch(effective_sql)
        finally:
            await conn.close()

        truncated = len(records) > max_rows
        sliced = records[:max_rows]
        columns = list(sliced[0].keys()) if sliced else []
        rows = [{col: _json_safe_cell(rec[col]) for col in columns} for rec in sliced]
        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "truncated": truncated,
            "query_executed": sql,
        }


class DatabaseService(BaseService):
    """External PostgreSQL database connector (read-only queries, AES-256-GCM credentials, SSRF guard)."""

    name = "database"
    display_name = "PostgreSQL"
    auth_type = "api_key"
    execution_mode = "internal"
    triggers = ()
    reactions = (PostgresQueryReadonlyReaction(),)

    async def verify_credentials(self, credentials: dict[str, Any]) -> dict[str, Any]:
        settings = get_ai_settings()
        conn_params = _parse_connection_params(credentials, settings)
        conn = await asyncpg.connect(**conn_params, timeout=5.0)
        try:
            async with conn.transaction(readonly=True):
                await conn.execute("SET LOCAL statement_timeout = 3000")
                await conn.fetchval("SELECT 1")
        finally:
            await conn.close()
        return {"ok": True, "service": self.name, "read_only_check": "passed"}


def register(registry: ServiceRegistry) -> None:
    """Register the external PostgreSQL service into the central ServiceRegistry."""
    registry.register(DatabaseService())
