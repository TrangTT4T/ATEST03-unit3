"""Customer accounts by role, for login scenarios and set-up.

The Swag Labs demo accounts are read from the environment (``.env``, which git ignores):
never from a file in the repository. Offline (``--store fake``) the fake shop gets made-up
stand-ins, so the offline suite needs no ``.env``. Roles other than the registered ones are
built per call from them: an unknown user, a wrong password, an empty field.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from framework.domain import Credentials
from framework.errors import DataUnavailableError
from framework.testdata import random_password, unknown_login

USERNAME_VARIABLES: Mapping[str, str] = MappingProxyType(
    {"standard": "SWAG_USERNAME", "locked out": "SWAG_LOCKED_OUT_USERNAME"}
)
PASSWORD_VARIABLE = "SWAG_PASSWORD"  # noqa: S105 - the variable's name, not a password
MADE_UP_ROLES = ("unknown", "wrong password", "no username", "no password")  # built per call


@dataclass(frozen=True)
class Accounts:
    registered: Mapping[str, Credentials]  # role -> a real account of the shop

    @staticmethod
    def missing_variables(environ: Mapping[str, str]) -> list[str]:
        """The environment variables still empty (empty list = every account is there)."""
        names = [*USERNAME_VARIABLES.values(), PASSWORD_VARIABLE]
        return [name for name in names if not environ.get(name)]

    @classmethod
    def from_environment(cls, environ: Mapping[str, str]) -> Accounts:
        missing = cls.missing_variables(environ)
        if missing:
            raise DataUnavailableError(
                f"set {', '.join(missing)} in .env (copy .env.example; the values are on the "
                "Swag Labs login page)"
            )
        password = environ[PASSWORD_VARIABLE]
        return cls({role: Credentials(environ[name], password) for role, name in USERNAME_VARIABLES.items()})

    @classmethod
    def stand_ins(cls) -> Accounts:
        """Made-up accounts for the fake shop: same roles, no real data."""
        password = random_password()
        return cls(
            {role: Credentials(f"fake-{role.replace(' ', '-')}", password) for role in USERNAME_VARIABLES}
        )

    def customer(self, role: str) -> Credentials:
        """The login of ``role``: "standard", "locked out", or one of the made-up roles."""
        if role in self.registered:
            return self.registered[role]
        standard = self.registered["standard"]
        match role:
            case "unknown":
                return unknown_login()
            case "wrong password":
                return Credentials(standard.username, random_password())
            case "no username":
                return Credentials("", standard.password)
            case "no password":
                return Credentials(standard.username, "")
        raise DataUnavailableError(
            f"no customer role {role!r}; use one of {[*self.registered, *MADE_UP_ROLES]}"
        )
