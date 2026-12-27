"""Locks an account after too many wrong passwords."""
from app import settings


class Lockout:
    def __init__(self):
        self.failures = {}

    def record_failure(self, user, now):
        self.failures.setdefault(user, []).append(now)

    def record_success(self, user):
        self.failures.pop(user, None)

    def is_locked(self, user, now):
        """True if the user had MAX_FAILURES wrong passwords in the last WINDOW_SECONDS seconds."""
        recent = [t for t in self.failures.get(user, []) if now - t < settings.WINDOW_SECONDS]
        return len(recent) >= settings.MAX_FAILURES
