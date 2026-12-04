from django.urls import path

from tasks import views

urlpatterns = [
    path("", views.home, name="home"),
    path("api/tasks/", views.collection, name="task-list"),
    path("api/tasks/<int:task_id>/", views.item, name="task-detail"),
]

handler400 = "tasks.views.bad_request"
handler404 = "tasks.views.not_found"
handler500 = "tasks.views.server_error"
