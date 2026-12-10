"""Operações de acesso ao banco de dados."""

from collections.abc import Mapping
from typing import Any

import pandas as pd
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine, URL

from .config import DatabaseConfig


def create_database_engine(config: DatabaseConfig) -> Engine:
    url = URL.create(
        "mysql+pymysql",
        username=config.username,
        password=config.password,
        host=config.host,
        port=config.port,
        database=config.database,
    )
    engine = create_engine(url, pool_pre_ping=True)
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return engine


def fetch(engine: Engine, statement: str, params: Mapping[str, Any] | None = None) -> pd.DataFrame:
    with engine.connect() as connection:
        return pd.read_sql(text(statement), connection, params=dict(params or {}))


def execute(engine: Engine, statement: str, params: Mapping[str, Any] | None = None) -> None:
    with engine.begin() as connection:
        connection.execute(text(statement), dict(params or {}))


def table_columns(engine: Engine, table_name: str) -> list[str]:
    inspector = inspect(engine)
    return [column["name"] for column in inspector.get_columns(table_name)]
