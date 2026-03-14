import pytest
from payments_api.utils.validators import validate_amount, validate_currency, validate_email, generate_id


class TestValidateAmount:
    def test_validate_amount_returns_true_for_100(self):
        assert validate_amount(100) is True

    def test_validate_amount_returns_true_for_1_minimum_boundary(self):
        assert validate_amount(1) is True

    def test_validate_amount_returns_false_for_0(self):
        assert validate_amount(0) is False

    def test_validate_amount_returns_false_for_negative_1(self):
        assert validate_amount(-1) is False

    def test_validate_amount_returns_false_for_decimal_9_99(self):
        assert validate_amount(9.99) is False

    def test_validate_amount_returns_false_for_null(self):
        assert validate_amount(None) is False

    def test_validate_amount_returns_false_for_string_100(self):
        assert validate_amount('100') is False


class TestValidateCurrency:
    def test_validate_currency_returns_true_for_usd(self):
        assert validate_currency('usd') is True

    def test_validate_currency_returns_false_for_us_too_short(self):
        assert validate_currency('us') is False

    def test_validate_currency_returns_false_for_usdd_too_long(self):
        assert validate_currency('usdd') is False

    def test_validate_currency_returns_false_for_empty_string(self):
        assert validate_currency('') is False


class TestValidateEmail:
    def test_validate_email_returns_true_for_alice_at_example_com(self):
        assert validate_email('alice@example.com') is True

    def test_validate_email_returns_false_for_string_with_no_at(self):
        assert validate_email('alice.example.com') is False

    def test_validate_email_returns_false_for_empty_string(self):
        assert validate_email('') is False


class TestGenerateId:
    def test_generate_id_returns_string_starting_with_given_prefix(self):
        result = generate_id('pay')
        assert result.startswith('pay_')

    def test_generate_id_returns_different_value_on_each_call(self):
        id1 = generate_id('pay')
        id2 = generate_id('pay')
        assert id1 != id2