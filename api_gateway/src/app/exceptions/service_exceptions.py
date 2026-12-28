class InvalidRequestError(Exception):
    pass


class AuthenticationError(Exception):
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


class ConferenceServiceError(Exception):
    pass


class ConferenceTimeoutError(Exception):
    pass


class ConferenceUnavailableError(Exception):
    pass


class InvalidConferenceResponseError(Exception):
    pass
