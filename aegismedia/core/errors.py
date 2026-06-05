class AegisMediaError(Exception):
    """Base exception for AegisMedia."""


class ConfigError(AegisMediaError):
    """Raised when configuration is invalid."""


class ProcessingError(AegisMediaError):
    """Raised when a media item cannot be processed."""


class SecurityError(AegisMediaError):
    """Raised for auth or unsafe access failures."""


class NotFoundError(AegisMediaError):
    """Raised when an entity cannot be found."""
