class LedgerError(Exception):
    """Base exception for ledger-related errors."""


class InvalidTransfer(LedgerError):
    """Raised when a transfer request is invalid."""


class AccountNotFound(LedgerError):
    """Raised when an account does not exist."""


class InsufficientFunds(LedgerError):
    """Raised when an account has insufficient funds."""