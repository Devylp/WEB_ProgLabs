from django.urls import path

from reports import views as reports
from tasks import views

urlpatterns = [
    path("api/reports/", reports.submit, name="submit-report"),
    path("api/reports/<uuid:report_id>/", reports.detail, name="report"),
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
