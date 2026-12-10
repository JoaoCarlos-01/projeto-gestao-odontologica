"""Configuração da conexão com o banco."""

from dataclasses import dataclass
from os import getenv


@dataclass(frozen=True)
class DatabaseConfig:
    username: str
    password: str
    host: str
    port: int
    database: str

    @classmethod
    def from_environment(cls) -> "DatabaseConfig":
        return cls(
            username=getenv("MYSQL_USER", "root"),
            password=getenv("MYSQL_PASSWORD", ""),
            host=getenv("MYSQL_HOST", "localhost"),
            port=int(getenv("MYSQL_PORT", "3306")),
            database=getenv("MYSQL_DATABASE", "clinica_odontologica"),
        )
