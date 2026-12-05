class InvalidTotpCodeError(Exception):
    pass


class InvalidTotpChallengeError(Exception):
    pass


class TotpSetupError(Exception):
    pass


class TotpConfigurationError(Exception):
    pass


class InvalidAccessTokenError(Exception):
    pass
