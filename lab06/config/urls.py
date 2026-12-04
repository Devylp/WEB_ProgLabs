from django.urls import path

from tasks import views

urlpatterns = [
    path("", views.index),
    path("openapi.json", views.openapi),
    path("api/tasks/", views.collection, name="tasks"),
    path("api/tasks/<int:pk>/", views.detail, name="task"),
    path("api/csrf/", views.csrf_token),
    path("api/login/", views.login_view),
    path("api/logout/", views.logout_view),
    path("api/profile/", views.profile),
]

handler400 = "tasks.views.bad_request"
handler404 = "tasks.views.not_found"
handler500 = "tasks.views.server_error"
