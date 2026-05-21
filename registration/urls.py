from django.urls import path

from . import views

app_name = "registration"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("jobs/<int:job_id>/", views.job_detail, name="job_detail"),
    path("jobs/<int:job_id>/progress/", views.job_progress, name="job_progress"),
    path("jobs/<int:job_id>/stop/", views.stop_job, name="stop_job"),
]
