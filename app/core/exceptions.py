class DomainError(Exception):
    pass


class DeviceNotFoundError(DomainError):
    pass


class DeviceConflictError(DomainError):
    pass


class DeviceValidationError(DomainError):
    pass
