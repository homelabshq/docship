class DockshipException(Exception):
    """
    Base exception class for Dockship.
    """

    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)


class ValidationError(DockshipException):
    """
    Exception raised when user input is invalid.
    """


class NginxNotInstalled(DockshipException):
    """
    Exception raised when Nginx is not installed.
    """


class CertbotNotInstalled(DockshipException):
    """
    Exception raised when Certbot is not installed but SSL was requested.
    """


class NginxConfigError(DockshipException):
    """
    Exception raised when there is an error in the Nginx configuration.
    """


class SiteExistsError(DockshipException):
    """
    Exception raised when a site configuration already exists.
    """


class CommandError(DockshipException):
    """
    Exception raised when a system command fails.
    """
