class LiveKitServiceError(Exception):
    pass


class LiveKitUnavailableError(LiveKitServiceError):
    pass


class LiveKitTimeoutError(LiveKitServiceError):
    pass


class LiveKitRoomAlreadyExistsError(LiveKitServiceError):
    pass


class LiveKitRoomNotFoundError(LiveKitServiceError):
    pass
