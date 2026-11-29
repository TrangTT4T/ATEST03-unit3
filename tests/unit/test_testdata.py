import pytest

from framework.accounts import Accounts
from framework.errors import DataUnavailableError
from framework.testdata import new_customer, unknown_login

ENVIRONMENT = {"SWAG_USERNAME": "std", "SWAG_LOCKED_OUT_USERNAME": "locked", "SWAG_PASSWORD": "pw"}


def test_new_customers_are_unique_and_allow_overrides() -> None:
    customer = new_customer(first_name="Ada")
    assert customer.first_name == "Ada"
    assert len({new_customer().last_name for _ in range(50)}) > 1
    assert customer.postal_code.isdigit()


def test_unknown_logins_never_repeat() -> None:
    assert len({unknown_login().username for _ in range(200)}) == 200


def test_accounts_come_from_the_environment() -> None:
    accounts = Accounts.from_environment(ENVIRONMENT)
    assert accounts.customer("standard").username == "std"
    assert accounts.customer("locked out").username == "locked"
    assert accounts.customer("no password").password == ""
    assert accounts.customer("wrong password").password not in {"", "pw"}


def test_missing_accounts_name_the_variables() -> None:
    with pytest.raises(DataUnavailableError, match="SWAG_PASSWORD"):
        Accounts.from_environment({"SWAG_USERNAME": "std", "SWAG_LOCKED_OUT_USERNAME": "x"})


def test_passwords_never_show_in_a_repr() -> None:
    assert "pw" not in repr(Accounts.from_environment(ENVIRONMENT).customer("standard"))


def test_an_unknown_role_lists_the_real_ones() -> None:
    with pytest.raises(DataUnavailableError, match="locked out"):
        Accounts.stand_ins().customer("admin")
