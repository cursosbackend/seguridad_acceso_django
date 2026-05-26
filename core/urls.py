from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("editor/", views.EditorDashboardView.as_view(), name="editor_dashboard"),
    path("admin-panel/", views.AdminDashboardView.as_view(), name="admin_dashboard"),
]
