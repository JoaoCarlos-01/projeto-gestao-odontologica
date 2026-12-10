"""Repositórios de dados da aplicação."""

from datetime import datetime
from typing import Any

import pandas as pd
from sqlalchemy.engine import Engine

from .database import execute, fetch


ALLOWED_SIMPLE_TABLES = {"pacientes", "dentistas", "salas", "convenios"}
ALLOWED_REPORT_TABLES = {
    "pacientes",
    "dentistas",
    "salas",
    "convenios",
    "atendimentos",
    "vw_desempenho_dentistas",
    "vw_resumo_mensal",
    "vw_atendimentos_completos",
}
ALLOWED_REPORT_VIEWS = {
    "vw_desempenho_dentistas",
    "vw_resumo_mensal",
    "vw_atendimentos_completos",
}


class Repository:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def dashboard_counts(self) -> dict[str, int]:
        tables = ("pacientes", "dentistas", "atendimentos", "salas")
        return {
            table: int(fetch(self.engine, f"SELECT COUNT(*) AS total FROM {table}").iloc[0]["total"])
            for table in tables
        }

    def latest_appointments(self) -> pd.DataFrame:
        return fetch(
            self.engine,
            """
            SELECT a.id, p.nome AS paciente, d.nome AS dentista,
                   sa.nome AS sala, a.data_hora, a.valor, a.status
            FROM atendimentos a
            JOIN pacientes p ON p.id = a.paciente_id
            JOIN dentistas d ON d.id = a.dentista_id
            JOIN salas sa ON sa.id = a.sala_id
            ORDER BY a.data_hora DESC
            LIMIT 10
            """,
        )

    def options(self, table: str) -> dict[str, int]:
        self._validate_table(table, ALLOWED_SIMPLE_TABLES)
        dataframe = fetch(self.engine, f"SELECT id, nome FROM {table} ORDER BY nome")
        return {
            f"{row['nome']} (ID {row['id']})": int(row["id"])
            for _, row in dataframe.iterrows()
        }

    def list_simple(self, table: str) -> pd.DataFrame:
        self._validate_table(table, ALLOWED_SIMPLE_TABLES)
        return fetch(self.engine, f"SELECT id, nome FROM {table} ORDER BY id")

    def create_simple(self, table: str, name: str) -> None:
        self._validate_table(table, ALLOWED_SIMPLE_TABLES - {"pacientes"})
        execute(self.engine, f"INSERT INTO {table} (nome) VALUES (:name)", {"name": name})

    def update_simple(self, table: str, record_id: int, name: str) -> None:
        self._validate_table(table, ALLOWED_SIMPLE_TABLES - {"pacientes"})
        execute(
            self.engine,
            f"UPDATE {table} SET nome = :name WHERE id = :id",
            {"name": name, "id": record_id},
        )

    def delete_simple(self, table: str, record_id: int) -> None:
        self._validate_table(table, ALLOWED_SIMPLE_TABLES)
        execute(self.engine, f"DELETE FROM {table} WHERE id = :id", {"id": record_id})

    def patients(self) -> pd.DataFrame:
        return fetch(
            self.engine,
            """
            SELECT p.id, p.nome, p.convenio_id, c.nome AS convenio
            FROM pacientes p
            LEFT JOIN convenios c ON c.id = p.convenio_id
            ORDER BY p.id
            """,
        )

    def create_patient(self, name: str, insurance_id: int | None) -> None:
        execute(
            self.engine,
            "INSERT INTO pacientes (nome, convenio_id) VALUES (:name, :insurance_id)",
            {"name": name, "insurance_id": insurance_id},
        )

    def update_patient(self, record_id: int, name: str, insurance_id: int | None) -> None:
        execute(
            self.engine,
            """
            UPDATE pacientes
            SET nome = :name, convenio_id = :insurance_id
            WHERE id = :id
            """,
            {"name": name, "insurance_id": insurance_id, "id": record_id},
        )

    def appointments(self) -> pd.DataFrame:
        return fetch(
            self.engine,
            """
            SELECT a.id, p.nome AS paciente, d.nome AS dentista,
                   sa.nome AS sala, a.data_hora, a.valor, a.status
            FROM atendimentos a
            JOIN pacientes p ON p.id = a.paciente_id
            JOIN dentistas d ON d.id = a.dentista_id
            JOIN salas sa ON sa.id = a.sala_id
            ORDER BY a.data_hora DESC
            """,
        )

    def create_appointment(
        self,
        patient_id: int,
        dentist_id: int,
        room_id: int,
        appointment_datetime: datetime,
        value: float,
    ) -> None:
        execute(
            self.engine,
            """
            INSERT INTO atendimentos
                (paciente_id, dentista_id, sala_id, data_hora, valor, status)
            VALUES
                (:patient_id, :dentist_id, :room_id, :appointment_datetime, :value, 'agendado')
            """,
            {
                "patient_id": patient_id,
                "dentist_id": dentist_id,
                "room_id": room_id,
                "appointment_datetime": appointment_datetime,
                "value": value,
            },
        )

    def update_appointment(self, record_id: int, status: str, value: float) -> None:
        execute(
            self.engine,
            "UPDATE atendimentos SET status = :status, valor = :value WHERE id = :id",
            {"status": status, "value": value, "id": record_id},
        )

    def cancel_appointment(self, record_id: int) -> None:
        execute(
            self.engine,
            "UPDATE atendimentos SET status = 'cancelado' WHERE id = :id",
            {"id": record_id},
        )

    def report(self, table: str, columns: list[str], filter_column: str | None, filter_value: str) -> pd.DataFrame:
        self._validate_table(table, ALLOWED_REPORT_TABLES)
        if not columns:
            raise ValueError("Selecione pelo menos um campo.")
        selected = ", ".join(f"`{column.replace('`', '``')}`" for column in columns)
        statement = f"SELECT {selected} FROM `{table.replace('`', '``')}`"
        params: dict[str, Any] = {}
        if filter_column and filter_value:
            statement += f" WHERE CAST(`{filter_column.replace('`', '``')}` AS CHAR) LIKE :filter"
            params["filter"] = f"%{filter_value}%"
        return fetch(self.engine, statement, params)

    def report_view(self, view: str) -> pd.DataFrame:
        self._validate_table(view, ALLOWED_REPORT_VIEWS)
        return fetch(self.engine, f"SELECT * FROM {view}")

    @staticmethod
    def _validate_table(table: str, allowed_tables: set[str]) -> None:
        if table not in allowed_tables:
            raise ValueError("Tabela não permitida.")
