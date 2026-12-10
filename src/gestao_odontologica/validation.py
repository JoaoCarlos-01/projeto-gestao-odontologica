"""Regras de validação da aplicação."""

from datetime import date, datetime


def normalize_name(value: str) -> str:
    return " ".join(value.split())


def validate_name(value: str, field_name: str = "Nome") -> str:
    normalized = normalize_name(value)
    if not normalized:
        raise ValueError(f"{field_name} é obrigatório.")
    if len(normalized) > 100:
        raise ValueError(f"{field_name} deve ter no máximo 100 caracteres.")
    return normalized


def validate_positive_amount(value: float) -> float:
    if value <= 0:
        raise ValueError("O valor deve ser maior que zero.")
    if value > 99999999.99:
        raise ValueError("O valor informado é muito alto.")
    return round(value, 2)


def validate_future_datetime(session_date: date, session_time) -> datetime:
    session_datetime = datetime.combine(session_date, session_time)
    if session_datetime < datetime.now():
        raise ValueError("A data e hora da sessão não podem estar no passado.")
    return session_datetime
