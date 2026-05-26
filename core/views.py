from django.shortcuts import render
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.views.generic import TemplateView


def home_view(request):
    return render(request, "core/home.html")


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "core/dashboard.html"


class EditorDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name = "core/editor_panel.html"
    permission_required = "core.can_edit_article"
    permission_denied_message = "No tienes permiso para acceder al panel de editores."


class AdminDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name = "core/admin_panel.html"
    permission_required = "core.can_publish_article"
    permission_denied_message = "No tienes permiso para acceder al panel de administración."
