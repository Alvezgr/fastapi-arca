class ArcaException(Exception):
    """Base exception for all ARCA related errors."""

    pass


class AuthenticationError(ArcaException):
    """Raised when authentication with ARCA fails."""

    pass


class CertificateExpired(AuthenticationError):
    pass


class UntrustedCertificate(AuthenticationError):
    pass


class CorruptCertificate(AuthenticationError):
    pass


class CannotValidateTogether(ArcaException):
    pass


class ValidationError(ArcaException):
    pass
