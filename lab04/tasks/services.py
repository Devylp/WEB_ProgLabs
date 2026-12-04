from .errors import ApiError


def task_values(data):
    expected = {"title", "priority"}
    errors = {}
    if data.keys() - expected:
        errors["body"] = "Разрешены только поля: " + ", ".join(sorted(expected))
    title = data.get("title")
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 120:
        errors["title"] = "Введите строку длиной от 1 до 120 символов."
    elif any(0xD800 <= ord(char) <= 0xDFFF or char == "\x00" for char in title):
        errors["title"] = "Название содержит недопустимый символ Unicode."
    priority = data.get("priority")
    if type(priority) is not int or not 1 <= priority <= 5:
        errors["priority"] = "Введите целое число от 1 до 5."
    if errors:
        raise ApiError(400, "validation_error", "Проверьте поля задачи.", errors)
    return {"title": title.strip(), "priority": priority}


class TaskService:
    def __init__(self, repository):
        self.repository = repository

    def list(self):
        return self.repository.list()

    def get(self, pk):
        return self.repository.get(pk)

    def create(self, data):
        return self.repository.create(task_values(data))

    def update(self, pk, data):
        values = task_values(data)
        return self.repository.update(pk, values)

    def delete(self, pk):
        self.repository.delete(pk)
