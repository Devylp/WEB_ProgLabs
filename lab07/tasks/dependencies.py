from .repositories import TaskRepository
from .services import TaskService


def get_service():
    return TaskService(TaskRepository())
