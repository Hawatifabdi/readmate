class AIError(Exception):
    """A problem to show the user. `key` is a message key in app/messages.py."""

    def __init__(self, key: str, status: int = 502, http_code: int = 0):
        super().__init__(key)
        self.key, self.status, self.http_code = key, status, http_code
