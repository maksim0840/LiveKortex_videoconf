class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class InvalidRefreshTokenError(Exception):
    pass


class SecondFactorRequiredError(Exception):
    pass


class UserNotFoundError(Exception):
    pass


class GuestNotFoundError(Exception):
    pass
