from .errors import ApiError


def task_values(data, *, updating=False):
    expected = {"title", "priority"}
    if updating:
        expected.add("version")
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
    if updating:
        version = data.get("version")
        if type(version) is not int or not 1 <= version <= 2147483647:
            errors["version"] = "Введите целую положительную версию до 2147483647."
    if errors:
        raise ApiError(400, "validation_error", "Проверьте поля задачи.", errors)
    return {"title": title.strip(), "priority": priority}


class TaskService:
    def __init__(self, repository):
        self.repository = repository

    def list(self, owner, priority=None):
        if priority is not None:
            if priority not in {"1", "2", "3", "4", "5"}:
                raise ApiError(400, "validation_error", "Фильтр priority должен быть от 1 до 5.")
            priority = int(priority)
        return self.repository.list(owner, priority)

    def get(self, pk, owner):
        return self.repository.get(pk, owner)

    def create(self, data, owner):
        return self.repository.create(task_values(data), owner)

    def update(self, pk, data, owner):
        values = task_values(data, updating=True)
        return self.repository.update(pk, values, owner, data["version"])

    def delete(self, pk, owner):
        self.repository.delete(pk, owner)
