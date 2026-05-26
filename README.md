# Sistema de Autenticación y Control de Acceso con Django

Tutorial completo para implementar autenticación (Login/Logout/Signup), autorización y permisos en Django, utilizando el modelo `auth.User` por defecto, `LoginRequiredMixin` y `PermissionRequiredMixin`.

## Tabla de Contenidos

1. [Requisitos](#1-requisitos)
2. [Estructura del Proyecto](#2-estructura-del-proyecto)
3. [Configuración Inicial](#3-configuración-inicial)
4. [Aplicación accounts (Autenticación)](#4-aplicación-accounts-autenticación)
5. [Aplicación core (Recursos Protegidos)](#5-aplicación-core-recursos-protegidos)
6. [Templates](#6-templates)
7. [Migraciones y Verificación](#7-migraciones-y-verificación)
8. [Prueba del Sistema](#8-prueba-del-sistema)
9. [Conceptos Cubiertos](#9-conceptos-cubiertos)

---

## 1. Requisitos

- Python 3.12+
- pip
- Virtualenv (opcional pero recomendado)

---

## 2. Estructura del Proyecto

```
seguridad_acceso_django/
├── manage.py
├── requirements.txt
├── .gitignore
├── seguridad_acceso_django/       # Configuración del proyecto
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── accounts/                       # App de autenticación
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py                    # SignUpForm, LoginForm
│   ├── models.py
│   ├── urls.py
│   ├── views.py                    # signup, login, logout, profile
│   ├── migrations/
│   └── templates/accounts/
│       ├── login.html
│       ├── signup.html
│       └── profile.html
├── core/                           # App de recursos protegidos
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py                   # Article con permisos personalizados
│   ├── urls.py
│   ├── views.py                    # Vistas con LoginRequiredMixin y PermissionRequiredMixin
│   ├── migrations/
│   └── templates/core/
│       ├── home.html
│       ├── dashboard.html
│       ├── editor_panel.html
│       └── admin_panel.html
└── templates/
    ├── base.html                   # Template base
    └── 403.html                    # Template de acceso denegado
```

---

## 3. Configuración Inicial

### 3.1. Crear entorno virtual e instalar Django

```bash
python3 -m venv .venv
source .venv/bin/activate       # Linux/macOS
# .venv\Scripts\activate        # Windows
pip install django
pip freeze > requirements.txt
```

### 3.2. Crear el proyecto y las apps

```bash
django-admin startproject seguridad_acceso_django .
python manage.py startapp accounts
python manage.py startapp core
```

### 3.3. Configurar `settings.py`

**Registrar las apps** en `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",    # App de autenticación
    "core",        # App de recursos protegidos
]
```

**Configurar directorio de templates** en `TEMPLATES`:

```python
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],   # Directorio global de templates
        "APP_DIRS": True,
        ...
    },
]
```

**Configurar URLs de autenticación** al final del archivo:

```python
LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/core/dashboard/"
LOGOUT_REDIRECT_URL = "/accounts/login/"
```

### 3.4. Configurar `urls.py` del proyecto

```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("core/", include("core.urls")),
]
```

---

## 4. Aplicación accounts (Autenticación)

### 4.1. `accounts/urls.py`

```python
from django.urls import path
from . import views

urlpatterns = [
    path("signup/", views.signup_view, name="signup"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile_view, name="profile"),
]
```

### 4.2. `accounts/forms.py`

Se definen dos formularios:

- **SignUpForm**: hereda de `UserCreationForm` y agrega el campo `email`.
- **LoginForm**: hereda de `AuthenticationForm` y personaliza las etiquetas y widgets.

```python
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django import forms


class SignUpForm(UserCreationForm):
    email = forms.EmailField(max_length=254, required=True, help_text="Requerido.")

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Usuario",
        widget=forms.TextInput(attrs={"autofocus": True}),
    )
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput,
    )
```

### 4.3. `accounts/views.py`

Cuatro vistas que implementan el flujo completo de autenticación:

```python
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import SignUpForm, LoginForm


def signup_view(request):
    """Registro de nuevo usuario.
    - GET: Muestra formulario vacío
    - POST: Valida, crea usuario, inicia sesión automática y redirige
    """
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Cuenta creada exitosamente.")
            return redirect("core:dashboard")
    else:
        form = SignUpForm()
    return render(request, "accounts/signup.html", {"form": form})


def login_view(request):
    """Inicio de sesión manual.
    - Usa authenticate() para verificar credenciales
    - Usa login() para crear la sesión
    - Maneja errores con messages.error()
    """
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get("username")
            password = form.cleaned_data.get("password")
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Bienvenido {user.username}.")
                return redirect("core:dashboard")
        else:
            messages.error(request, "Usuario o contraseña incorrectos.")
    else:
        form = LoginForm()
    return render(request, "accounts/login.html", {"form": form})


def logout_view(request):
    """Cierre de sesión manual.
    - logout() limpia la sesión del usuario
    - Redirige al login con mensaje de éxito
    """
    logout(request)
    messages.success(request, "Sesión cerrada exitosamente.")
    return redirect("accounts:login")


@login_required
def profile_view(request):
    """Perfil de usuario (requiere autenticación).
    - Muestra datos del usuario
    - Muestra grupos a los que pertenece
    - Muestra todos los permisos asignados
    """
    user = request.user
    groups = user.groups.all()
    permissions = user.get_all_permissions()
    return render(request, "accounts/profile.html", {
        "user": user,
        "groups": groups,
        "permissions": sorted(permissions),
    })
```

**Detalle del flujo de Login manual:**

1. El usuario envía el formulario con username y password.
2. `AuthenticationForm` valida que los campos sean correctos.
3. `authenticate()` verifica las credenciales contra la base de datos.
4. `login()` crea la sesión del usuario en el servidor.
5. Se redirige a `LOGIN_REDIRECT_URL` (dashboard).
6. Si las credenciales son inválidas, se muestra un mensaje de error.

**Detalle del flujo de Logout manual:**

1. El usuario hace clic en "Cerrar Sesión" (formulario POST con CSRF).
2. `logout()` elimina la sesión del usuario del servidor.
3. Se redirige a `LOGOUT_REDIRECT_URL` (página de login).
4. Se muestra un mensaje de confirmación.

---

## 5. Aplicación core (Recursos Protegidos)

### 5.1. `core/models.py` — Modelo Article con permisos personalizados

```python
from django.db import models
from django.contrib.auth.models import User


class Article(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="articles")
    published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        permissions = [
            ("can_edit_article", "Puede editar artículos"),
            ("can_publish_article", "Puede publicar artículos"),
            ("can_delete_article", "Puede eliminar artículos"),
        ]

    def __str__(self):
        return self.title
```

Los permisos personalizados definidos en `Meta.permissions` se crean automáticamente al ejecutar `migrate`. Django los almacena en la tabla `auth_permission` con el formato `app_label.codename` (ej: `core.can_edit_article`).

### 5.2. `core/admin.py`

```python
from django.contrib import admin
from .models import Article


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "published", "created_at")
    list_filter = ("published", "created_at")
    search_fields = ("title", "content")
```

### 5.3. `core/urls.py`

```python
from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("dashboard/", views.DashboardView.as_view(), name="dashboard"),
    path("editor/", views.EditorDashboardView.as_view(), name="editor_dashboard"),
    path("admin-panel/", views.AdminDashboardView.as_view(), name="admin_dashboard"),
]
```

### 5.4. `core/views.py`

```python
from django.shortcuts import render
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.views.generic import TemplateView


def home_view(request):
    """Vista pública — no requiere autenticación."""
    return render(request, "core/home.html")


class DashboardView(LoginRequiredMixin, TemplateView):
    """Vista protegida con LoginRequiredMixin.
    - Usuarios no autenticados son redirigidos a LOGIN_URL
    """
    template_name = "core/dashboard.html"


class EditorDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Vista protegida con LoginRequiredMixin + PermissionRequiredMixin.
    - Usuarios no autenticados → redirige a LOGIN_URL
    - Usuarios sin permiso 'core.can_edit_article' → HTTP 403
    """
    template_name = "core/editor_panel.html"
    permission_required = "core.can_edit_article"
    permission_denied_message = "No tienes permiso para acceder al panel de editores."


class AdminDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Vista protegida con LoginRequiredMixin + PermissionRequiredMixin.
    - Usuarios no autenticados → redirige a LOGIN_URL
    - Usuarios sin permiso 'core.can_publish_article' → HTTP 403
    """
    template_name = "core/admin_panel.html"
    permission_required = "core.can_publish_article"
    permission_denied_message = "No tienes permiso para acceder al panel de administración."
```

**Explicación de los mixins:**

| Mixin | Función |
|-------|---------|
| `LoginRequiredMixin` | Redirige a `LOGIN_URL` si el usuario no está autenticado |
| `PermissionRequiredMixin` | Retorna HTTP 403 si el usuario no tiene el permiso especificado |

**Orden de herencia correcto:**

```python
class MiVista(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
```

El mixin debe ir **antes** que la vista base (`TemplateView`) para que Django lo procese correctamente.

---

## 6. Templates

### 6.1. `templates/base.html`

Template base con:
- Barra de navegación que muestra diferentes enlaces según `user.is_authenticated`
- Sistema de mensajes (`messages`)
- Estilos CSS básicos
- Footer

### 6.2. `templates/403.html`

Template personalizado para errores HTTP 403 (acceso denegado). Django usa este archivo automáticamente cuando se produce un `PermissionDenied`.

### 6.3. Templates de accounts

- **`accounts/login.html`**: formulario de inicio de sesión con manejo de errores.
- **`accounts/signup.html`**: formulario de registro con todos los campos de `UserCreationForm`.
- **`accounts/profile.html`**: muestra datos del usuario, grupos y permisos.

### 6.4. Templates de core

- **`core/home.html`**: página pública de bienvenida.
- **`core/dashboard.html`**: panel principal (requiere login).
- **`core/editor_panel.html`**: panel para editores (requiere permiso `can_edit_article`).
- **`core/admin_panel.html`**: panel para administradores (requiere permiso `can_publish_article`).

---

## 7. Migraciones y Verificación

### 7.1. Ejecutar migraciones

```bash
python manage.py makemigrations
python manage.py migrate
```

Esto crea todas las tablas del modelo Auth de Django:
- `auth_user` — usuarios
- `auth_group` — grupos
- `auth_group_permissions` — permisos de grupos
- `auth_user_groups` — pertenencia de usuarios a grupos
- `auth_user_user_permissions` — permisos directos de usuarios
- `auth_permission` — catálogo de permisos
- `core_article` — modelo Article con sus permisos personalizados

### 7.2. Verificar el proyecto

```bash
python manage.py check
```

Debe mostrar solo warnings de seguridad (esperados en desarrollo), sin errores.

---

## 8. Prueba del Sistema

### 8.1. Crear superusuario

```bash
python manage.py createsuperuser
```

### 8.2. Crear grupos y asignar permisos desde el admin

1. Inicia el servidor: `python manage.py runserver`
2. Ingresa a `/admin/` con el superusuario
3. Crea un **Grupo** llamado `Editores` y asígnale el permiso `core | Article | Can edit article`
4. Crea un **Grupo** llamado `Administradores` y asígnale los permisos `Can edit article` y `Can publish article`
5. Crea usuarios de prueba y asígnales a los grupos

### 8.3. Probar el flujo

| Ruta | Función | Requisito |
|------|---------|-----------|
| `/` | Página de inicio | Pública |
| `/accounts/signup/` | Registro de usuario | Pública |
| `/accounts/login/` | Inicio de sesión | Pública |
| `/accounts/logout/` | Cierre de sesión | POST (autenticado) |
| `/accounts/profile/` | Perfil del usuario | `@login_required` |
| `/core/dashboard/` | Dashboard principal | `LoginRequiredMixin` |
| `/core/editor/` | Panel de editores | `can_edit_article` |
| `/core/admin-panel/` | Panel de admins | `can_publish_article` |

**Escenarios de prueba:**

1. Usuario no autenticado intenta acceder a `/core/dashboard/` → redirige a `/accounts/login/`
2. Usuario sin permisos intenta acceder a `/core/editor/` → HTTP 403 (template `403.html`)
3. Usuario con grupo `Editores` accede a `/core/editor/` → éxito
4. Usuario con grupo `Administradores` accede a `/core/admin-panel/` → éxito

---

## 9. Conceptos Cubiertos

### ✅ Control de accesos del sistema
- Vistas públicas: cualquiera puede acceder
- Vistas protegidas: solo usuarios autenticados
- Vistas restringidas: solo usuarios con permisos específicos

### ✅ Tablas del modelo Auth
- `auth_user`, `auth_group`, `auth_permission`
- `auth_user_groups`, `auth_group_permissions`, `auth_user_user_permissions`
- Se crean automáticamente con `migrate`

### ✅ Autorización y permisos
- Permisos personalizados vía `Meta.permissions` en el modelo
- Asignación de permisos a grupos desde el admin
- Verificación de permisos con `PermissionRequiredMixin`

### ✅ Redireccionamiento de accesos no autorizados
- `LOGIN_URL` redirige usuarios no autenticados al login
- Template `403.html` personalizado para accesos sin permiso
- `permission_denied_message` para mensajes contextuales

### ✅ LoginRequiredMixin
- Protege vistas basadas en clase
- Redirige automáticamente a `LOGIN_URL`
- Guarda la URL original para redirigir después del login

### ✅ PermissionRequiredMixin
- Protege vistas basadas en clase por permiso
- Retorna HTTP 403 si no se cumple el permiso
- Acepta `permission_required` y `permission_denied_message`

### 🔐 Login/Logout Manual
- **Login**: formulario con `AuthenticationForm` → `authenticate()` → `login()`
- **Logout**: `logout()` limpia la sesión → redirección
- **Signup**: formulario con `UserCreationForm` → guardar → login automático
- **Mensajes**: feedback al usuario con `django.contrib.messages`
