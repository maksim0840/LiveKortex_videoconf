class InvalidRequestError(Exception):
    pass


class AuthenticationError(Exception):
    pass


class AuthenticationConfigurationError(Exception):
    pass


class AlreadyExistsError(Exception):
    pass


class EmailAlreadyRegisteredError(AlreadyExistsError):
    pass


class PermissionDeniedError(Exception):
    pass


class NotFoundError(Exception):
    pass


class OperationNotAvailableError(Exception):
    pass


class TooManyRequestsError(Exception):
    pass


class UsersUnavailableError(Exception):
    pass


class UsersTimeoutError(Exception):
    pass


class UsersServiceError(Exception):
    pass


class InvalidUsersResponseError(Exception):
    pass


class LiveKitUnavailableError(Exception):
    pass


class LiveKitTimeoutError(Exception):
    pass


class LiveKitServiceError(Exception):
    pass
