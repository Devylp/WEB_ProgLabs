class ApiError(Exception):
    def __init__(self, status, code, message, fields=None):
        super().__init__(message)
        self.fields = fields or {}
        self.status = status
        self.code = code


def missing_task():
    return ApiError(404, "not_found", "Задача не найдена.")


def duplicate_title():
    return ApiError(409, "duplicate_title", "Задача с таким названием уже существует.")
