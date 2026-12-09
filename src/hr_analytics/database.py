"""PostgreSQL connection management and environment configuration."""

import os
from dataclasses import dataclass
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from hr_analytics import PROJECT_ROOT


@dataclass(frozen=True)
class DatabaseConfig:
    """Connection parameters for PostgreSQL loaded from environment variables."""

    host: str
    port: int
    dbname: str
    user: str
    password: str

    @classmethod
    def from_env(
        cls,
        use_test_db: bool = False,
        env_path: Path | None = None,
        load_env: bool = True,
    ) -> "DatabaseConfig":
        """Load PostgreSQL configuration from environment variables and optional .env file."""
        if load_env:
            resolved_env = env_path if env_path is not None else PROJECT_ROOT / ".env"
            if resolved_env.exists():
                load_dotenv(resolved_env, override=False)

        host = os.getenv("PGHOST", "localhost").strip()
        port_raw = os.getenv("PGPORT", "5432").strip()
        db_var = "PGTESTDATABASE" if use_test_db else "PGDATABASE"
        dbname = os.getenv(db_var, "").strip()
        user = os.getenv("PGUSER", "").strip()
        password = os.getenv("PGPASSWORD", "")

        missing: list[str] = []
        if not host:
            missing.append("PGHOST")
        if not dbname:
            missing.append(db_var)
        if not user:
            missing.append("PGUSER")

        if missing:
            raise ValueError(
                f"Missing required PostgreSQL configuration variable(s): {', '.join(missing)}. "
                "Copy .env.example to .env and set your local database settings."
            )

        try:
            port = int(port_raw)
        except ValueError as exc:
            raise ValueError(f"PGPORT must be an integer, got '{port_raw}'.") from exc

        if not (1 <= port <= 65535):
            raise ValueError(f"PGPORT must be between 1 and 65535, got {port}.")

        return cls(
            host=host,
            port=port,
            dbname=dbname,
            user=user,
            password=password,
        )

    def to_connect_kwargs(self, connect_timeout: int = 5) -> dict[str, object]:
        """Return keyword arguments suitable for psycopg.connect()."""
        kwargs: dict[str, object] = {
            "host": self.host,
            "port": self.port,
            "dbname": self.dbname,
            "user": self.user,
            "connect_timeout": connect_timeout,
        }
        if self.password:
            kwargs["password"] = self.password
        return kwargs


def get_connection(
    config: DatabaseConfig | None = None,
    connect_timeout: int = 5,
) -> psycopg.Connection:
    """Open a PostgreSQL connection with clear error reporting on failure."""
    resolved_config = config if config is not None else DatabaseConfig.from_env()
    try:
        return psycopg.connect(**resolved_config.to_connect_kwargs(connect_timeout=connect_timeout))
    except psycopg.OperationalError as exc:
        raise ConnectionError(
            f"Could not connect to PostgreSQL database '{resolved_config.dbname}' "
            f"at {resolved_config.host}:{resolved_config.port} as user '{resolved_config.user}'. "
            "Verify PostgreSQL is running, the database exists, and .env values are accurate."
        ) from exc


def check_connection(config: DatabaseConfig | None = None) -> bool:
    """Return True if a simple SELECT 1 health check succeeds."""
    with get_connection(config=config) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
            row = cur.fetchone()
            return bool(row and row[0] == 1)
