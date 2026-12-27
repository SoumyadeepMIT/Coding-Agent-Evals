"""Checks a user's password."""
from app import settings
from app.lockout import Lockout


class LoginService:
    def __init__(self, passwords):
        self.passwords = passwords
        self.lockout = Lockout()

    def login(self, user, password, now):
        """Return "ok", "wrong" or "locked"."""
        if self.lockout.is_locked(user, now):
            return "locked"
        if settings.REQUIRE_PASSWORD and self.passwords.get(user) != password:
            self.lockout.record_failure(user, now)
            return "wrong"
        self.lockout.record_success(user)
        return "ok"
