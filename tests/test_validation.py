from datetime import date, datetime, time
from unittest import TestCase

from gestao_odontologica.validation import (
    normalize_name,
    validate_future_datetime,
    validate_name,
    validate_positive_amount,
)


class ValidationTest(TestCase):
    def test_normalize_name_removes_extra_spaces(self) -> None:
        self.assertEqual(normalize_name("  Ana   Silva "), "Ana Silva")

    def test_validate_name_rejects_empty_value(self) -> None:
        with self.assertRaisesRegex(ValueError, "obrigatório"):
            validate_name("   ")

    def test_validate_positive_amount_rejects_zero(self) -> None:
        with self.assertRaisesRegex(ValueError, "maior que zero"):
            validate_positive_amount(0)

    def test_validate_future_datetime_rejects_past(self) -> None:
        with self.assertRaisesRegex(ValueError, "passado"):
            validate_future_datetime(date(2000, 1, 1), time(10))

    def test_validate_future_datetime_accepts_future(self) -> None:
        future = datetime.now().replace(year=datetime.now().year + 1)
        result = validate_future_datetime(future.date(), future.time())
        self.assertEqual(result.date(), future.date())
