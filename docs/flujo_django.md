# Flujo de Django: Desde la URL hasta la Respuesta

Diagramas Mermaid que documentan el ciclo completo de una petición en Django, desde que el usuario ingresa una URL hasta que recibe la respuesta HTML.

---

## Índice

1. [Ciclo de vida de una petición](#1-ciclo-de-vida-de-una-petición)
2. [Flujo de Login](#2-flujo-de-login)
3. [Flujo de Logout](#3-flujo-de-logout)
4. [Flujo de Registro (Signup)](#4-flujo-de-registro-signup)
5. [Flujo de Protección con LoginRequiredMixin](#5-flujo-de-protección-con-loginrequiredmixin)
6. [Flujo de Protección con PermissionRequiredMixin](#6-flujo-de-protección-con-permissionrequiredmixin)
7. [Modelo Auth: Tablas y Relaciones](#7-modelo-auth-tablas-y-relaciones)
8. [Middleware Pipeline](#8-middleware-pipeline)
9. [Mapa de URLs del Proyecto](#9-mapa-de-urls-del-proyecto)

---

## 1. Ciclo de vida de una petición

```mermaid
sequenceDiagram
    actor U as Usuario/Navegador
    participant WSGI as WSGI Server<br/>(runserver)
    participant MW as Middleware Pipeline
    participant URL as URL Resolver<br/>(urls.py)
    participant V as View<br/>(views.py)
    participant M as Model<br/>(models.py)
    participant T as Template<br/>(templates/)
    participant R as Response

    U->>WSGI: GET /accounts/login/ HTTP/1.1
    WSGI->>MW: django.core.handlers.WSGIHandler<br/>environ + Request
    MW->>MW: SecurityMiddleware
    MW->>MW: SessionMiddleware<br/>(recupera sesión existente)
    MW->>MW: CommonMiddleware
    MW->>MW: CsrfViewMiddleware<br/>(token CSRF)
    MW->>MW: AuthenticationMiddleware<br/>(request.user = User)
    MW->>MW: MessageMiddleware<br/>(request._messages)
    MW->>URL: Resolver.resolve('/accounts/login/')

    URL->>URL: Busca en urlpatterns<br/>accounts/ → include("accounts.urls")
    URL->>URL: Encuentra path("login/", login_view)
    URL-->>MW: Función: login_view<br/>Args: request

    MW->>V: Llama a login_view(request)

    V->>V: GET → instancia LoginForm()
    V-->>T: Renderiza login.html<br/>Context: {"form": LoginForm()}

    T->>R: Template engine procesa<br/>HTML + CSRF token
    R-->>MW: HttpResponse (HTML)
    MW->>MW: Response middleware<br/>(seguridad, sesión, etc.)
    MW-->>WSGI: HttpResponse
    WSGI-->>U: HTTP 200 OK<br/>Content-Type: text/html
```

### Flujo de una petición POST (Login)

```mermaid
sequenceDiagram
    actor U as Usuario
    participant WSGI as WSGI
    participant MW as Middleware
    participant URL as URL Resolver
    participant V as login_view
    participant Auth as django.contrib.auth
    participant DB as Base de Datos
    participant T as Template
    participant R as Response

    U->>WSGI: POST /accounts/login/<br/>username=admin&password=123
    WSGI->>MW: Request (método POST)
    MW->>URL: Resolver
    URL-->>MW: login_view
    MW->>V: login_view(request.POST)

    V->>V: Instancia LoginForm(request, data=POST)
    V->>Auth: form.is_valid()
    Auth->>Auth: AuthenticationForm.clean()
    Auth->>DB: auth_user (username lookup)
    DB-->>Auth: User object
    Auth->>Auth: check_password(password)
    Auth-->>V: cleaned_data válido

    V->>Auth: authenticate(request, username, password)
    Auth->>DB: Verifica credenciales
    DB-->>Auth: User or None

    alt Credenciales válidas
        Auth-->>V: User object
        V->>Auth: login(request, user)
        Auth->>Auth: request.session[SESSION_KEY] = user.pk
        Auth->>Auth: request.session[BACKEND_SESSION_KEY] = backend
        Auth->>Auth: rotate_token(request) (seguridad)
        V->>V: messages.success("Bienvenido admin")
        V-->>U: redirect("/core/dashboard/") → HTTP 302
    else Credenciales inválidas
        Auth-->>V: None
        V->>V: form.add_error(...)
        V->>V: messages.error("Usuario o contraseña incorrectos")
        V-->>T: render(login.html, {"form": form})
        T->>R: HTML con errores
        R-->>U: HTTP 200 OK<br/>(misma página con errores)
    end
```

---

## 2. Flujo de Login

```mermaid
flowchart TD
    A([Usuario visita /accounts/login/]) --> B{¿Método?}
    
    B -->|GET| C[Instancia LoginForm vacío]
    C --> D[Renderiza login.html]
    D --> E([Usuario ve formulario])
    
    B -->|POST| F[Instancia LoginForm con datos]
    F --> G{form.is_valid()?}
    
    G -->|No| H[Errores en formulario]
    H --> D
    
    G -->|Sí| I[authenticate() - verifica credenciales]
    I --> J{Usuario existe y<br/>contraseña correcta?}
    
    J -->|No| K[Mensaje error<br/>"Credenciales inválidas"]
    K --> D
    
    J -->|Sí| L[login() - crea sesión en servidor]
    L --> M[request.session[SESSION_KEY] = user.pk]
    M --> N[Mensaje éxito<br/>"Bienvenido usuario"]
    N --> O[redirect('/core/dashboard/')]
    O --> P([Usuario redirigido al Dashboard])
```

### Componentes involucrados en el Login

```mermaid
classDiagram
    class LoginView {
        +get(request)
        +post(request)
        -form: LoginForm
    }
    class LoginForm {
        +username: CharField
        +password: CharField
        +clean()
        +is_valid()
    }
    class AuthenticationBackend {
        +authenticate(request, username, password)
        +get_user(user_id)
    }
    class SessionEngine {
        +SessionStore()
        +save()
    }
    class AuthMessages {
        +login(request, user)
        +logout(request)
        +authenticate(request, **credentials)
    }
    class User {
        +pk: int
        +username: str
        +password: str
        +is_active: bool
        +check_password(raw_password)
        +get_group_permissions()
        +get_all_permissions()
    }
    class HttpResponseRedirect {
        +status_code: 302
        +url: str
    }

    LoginView --> LoginForm : usa
    LoginView --> AuthMessages : llama
    AuthMessages --> AuthenticationBackend : delega
    AuthMessages --> SessionEngine : crea sesión
    AuthMessages --> User : recupera/valida
    LoginView --> HttpResponseRedirect : retorna
    AuthenticationBackend --> User : consulta DB
```

---

## 3. Flujo de Logout

```mermaid
sequenceDiagram
    actor U as Usuario
    participant V as logout_view
    participant Auth as django.contrib.auth
    participant Session as Session Engine
    participant T as Template
    participant R as Response

    U->>V: POST /accounts/logout/ (CSRF token)
    Note over V: El logout se hace vía POST<br/>para evitar CSRF

    V->>Auth: logout(request)
    Auth->>Session: request.session.flush()
    Session->>Session: Elimina todos los datos de sesión
    Session->>Session: Crea nueva sesión vacía (seguridad)
    Auth->>Auth: request.user = AnonymousUser()
    
    V->>V: messages.success("Sesión cerrada exitosamente")
    V->>R: redirect("accounts:login")
    R-->>U: HTTP 302 → /accounts/login/
```

### Comparación Login vs Logout

```mermaid
flowchart LR
    subgraph Login
        L1[POST /accounts/login/] --> L2[authenticate()] --> L3[login()] --> L4[Sesión creada] --> L5[302 → Dashboard]
    end
    
    subgraph Logout
        O1[POST /accounts/logout/] --> O2[logout()] --> O3[Sesión destruida] --> O4[User→Anonymous] --> O5[302 → Login]
    end
    
    L4 -.->|Datos de sesión| DB[(Session Table)]
    O3 -.->|Registro eliminado| DB
```

---

## 4. Flujo de Registro (Signup)

```mermaid
flowchart TD
    A([Usuario visita /accounts/signup/]) --> B{¿Método?}
    
    B -->|GET| C[Instancia SignUpForm vacío]
    C --> D[Renderiza signup.html]
    D --> E([Usuario ve formulario de registro])
    
    B -->|POST| F[Instancia SignUpForm con datos]
    F --> G{form.is_valid()?}
    
    G -->|No| H[Errores de validación:<br/>- contraseña débil<br/>- usuario duplicado<br/>- email inválido]
    H --> D
    
    G -->|Sí| I[form.save() - crea User en DB]
    I --> J[INSERT INTO auth_user<br/>(username, email, password)]
    J --> K[login(request, user) - auto-login]
    K --> L[Messages éxito<br/>"Cuenta creada"]
    L --> M[redirect('/core/dashboard/')]
    M --> N([Usuario autenticado en Dashboard])
```

```mermaid
sequenceDiagram
    actor U as Usuario
    participant V as signup_view
    participant Form as SignUpForm
    participant DB as Base de Datos
    participant Auth as django.contrib.auth
    participant R as Response

    U->>V: POST /accounts/signup/<br/>username=juan&email=j@e.co&password1=abc&password2=abc
    
    V->>Form: SignUpForm(request.POST)
    Form->>Form: is_valid()
    
    Form->>Form: validate_password()<br/>UserAttributeSimilarityValidator<br/>MinimumLengthValidator<br/>CommonPasswordValidator<br/>NumericPasswordValidator
    
    alt Contraseña muy común
        Form-->>U: Error: "This password is too common."
    end
    
    alt Username ya existe
        Form-->>U: Error: "A user with that username already exists."
    end
    
    Form->>DB: form.save() → INSERT auth_user
    DB-->>Form: User object (with pk)
    
    Form->>Auth: set_password(abc) → hasheado
    Note over Auth: Almacena: pbkdf2_sha256$...<br/>(nunca texto plano)
    
    V->>Auth: login(request, user)
    Auth->>Auth: Crea sesión (igual que login normal)
    
    V->>V: messages.success("Cuenta creada exitosamente")
    V->>R: redirect("core:dashboard")
    R-->>U: HTTP 302 → /core/dashboard/
```

---

## 5. Flujo de Protección con LoginRequiredMixin

```mermaid
sequenceDiagram
    actor U as Usuario
    participant V as DashboardView<br/>(LoginRequiredMixin)
    participant Mixin as LoginRequiredMixin
    participant URL as URL Resolver
    participant R as Response

    U->>URL: GET /core/dashboard/

    URL->>V: Resuelve → DashboardView.as_view()
    
    V->>Mixin: dispatch(request)
    Mixin->>Mixin: request.user.is_authenticated?
    
    alt Usuario autenticado
        Mixin-->>V: Continúa a get()
        V->>V: render(dashboard.html)
        V-->>U: HTTP 200 - Dashboard
    else Usuario anónimo
        Mixin-->>Mixin: resolve_url(settings.LOGIN_URL)
        Note over Mixin: settings.LOGIN_URL = "/accounts/login/"
        Mixin->>Mixin: Guarda next param en URL
        Note over Mixin: /accounts/login/?next=/core/dashboard/
        Mixin-->>U: HTTP 302 → Redirect al Login
    end
```

### Redirección post-login con `next`

```mermaid
flowchart TD
    A[Usuario no autenticado] --> B[Intenta acceder a<br/> /core/dashboard/]
    B --> C[LoginRequiredMixin intercepta]
    C --> D[Redirige a<br/> /accounts/login/?next=/core/dashboard/]
    D --> E[Usuario ingresa credenciales]
    E --> F{Login exitoso?}
    F -->|Sí| G[Django detecta parámetro next]
    G --> H[Redirige a next:<br/> /core/dashboard/]
    F -->|No| I[Error - mismo formulario]
    I --> E
```

### Implementación simplificada de LoginRequiredMixin

```python
class LoginRequiredMixin:
    """Código conceptual de cómo funciona internamente"""
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            # Redirige al login guardando la URL original
            path = request.get_full_path()
            login_url = settings.LOGIN_URL
            return redirect(f"{login_url}?next={path}")
        return super().dispatch(request, *args, **kwargs)
```

---

## 6. Flujo de Protección con PermissionRequiredMixin

```mermaid
sequenceDiagram
    actor U as Usuario
    participant V as EditorDashboardView
    participant LoginM as LoginRequiredMixin
    participant PermM as PermissionRequiredMixin
    participant User as request.user
    participant R as Response

    U->>V: GET /core/editor/

    V->>LoginM: dispatch()<br/>¿Usuario autenticado?
    
    alt No autenticado
        LoginM-->>U: 302 → /accounts/login/
    end

    LoginM-->>PermM: dispatch()<br/>¿Usuario tiene permiso?
    
    PermM->>User: user.has_perm('core.can_edit_article')
    User->>User: Revisa:<br/>1. Permisos directos (user_permissions)<br/>2. Permisos de grupos (groups.permissions)<br/>3. is_superuser → todo permitido
    
    alt Tiene permiso
        User-->>PermM: True
        PermM-->>V: Continúa a get()
        V->>V: render(editor_panel.html)
        V-->>U: HTTP 200 - Panel Editor
    else No tiene permiso
        User-->>PermM: False
        PermM-->>PermM: raise PermissionDenied
        Note over PermM: Django busca template<br/>templates/403.html
        PermM-->>U: HTTP 403 - Acceso Denegado
    end
```

### Ruta del permiso: Usuario → Grupo → Permiso

```mermaid
flowchart LR
    subgraph Base de Datos
        U[(auth_user)]
        UG[(auth_user_groups)]
        G[(auth_group)]
        GP[(auth_group_permissions)]
        P[(auth_permission)]
        UP[(auth_user_user_permissions)]
    end

    U -->|"user.groups (M2M)"| UG
    UG -->|"group"| G
    G -->|"group.permissions (M2M)"| GP
    GP -->|"permission"| P
    U -->|"user.user_permissions (M2M)"| UP
    UP -->|"permission"| P

    style U fill:#3498db,color:#fff
    style G fill:#2ecc71,color:#fff
    style P fill:#e74c3c,color:#fff
```

### Orden de herencia correcto

```mermaid
classDiagram
    class EditorDashboardView {
        +permission_required = "core.can_edit_article"
        +template_name = "core/editor_panel.html"
    }
    class LoginRequiredMixin {
        +dispatch(request)
        -redirige si no autenticado
    }
    class PermissionRequiredMixin {
        +dispatch(request)
        -403 si no tiene permiso
    }
    class TemplateView {
        +get(request)
        +render()
    }

    EditorDashboardView --> LoginRequiredMixin : hereda (1°)
    EditorDashboardView --> PermissionRequiredMixin : hereda (2°)
    EditorDashboardView --> TemplateView : hereda (3°)
    
    note for EditorDashboardView: "Orden MRO:<br/>1. LoginRequiredMixin<br/>2. PermissionRequiredMixin<br/>3. TemplateView"
```

---

## 7. Modelo Auth: Tablas y Relaciones

```mermaid
erDiagram
    auth_user {
        int id PK
        varchar username UK
        varchar password
        varchar email
        boolean is_active
        boolean is_staff
        boolean is_superuser
        datetime last_login
        datetime date_joined
    }
    
    auth_group {
        int id PK
        varchar name UK
    }
    
    auth_permission {
        int id PK
        varchar codename
        varchar name
        int content_type_id FK
    }
    
    auth_user_groups {
        int id PK
        int user_id FK
        int group_id FK
    }
    
    auth_user_user_permissions {
        int id PK
        int user_id FK
        int permission_id FK
    }
    
    auth_group_permissions {
        int id PK
        int group_id FK
        int permission_id FK
    }
    
    django_content_type {
        int id PK
        varchar app_label
        varchar model
    }
    
    core_article {
        int id PK
        varchar title
        text content
        int author_id FK
        boolean published
        datetime created_at
        datetime updated_at
    }

    auth_user ||--o{ auth_user_groups : "tiene"
    auth_user ||--o{ auth_user_user_permissions : "tiene"
    auth_group ||--o{ auth_user_groups : "pertenece"
    auth_group ||--o{ auth_group_permissions : "tiene"
    auth_permission ||--o{ auth_group_permissions : "asignado a"
    auth_permission ||--o{ auth_user_user_permissions : "asignado a"
    auth_permission }|--|| django_content_type : "pertenece a"
    auth_user ||--o{ core_article : "escribe"
    django_content_type ||--o{ auth_permission : "define"

    auth_user_groups }o--|| auth_user : "FK"
    auth_user_groups }o--|| auth_group : "FK"
```

### Consultas SQL que Django genera

```mermaid
sequenceDiagram
    participant App as Aplicación
    participant ORM as Django ORM
    participant DB as SQLite
    
    App->>ORM: user.has_perm('core.can_edit_article')
    
    ORM->>DB: SELECT id, password, is_superuser<br/>FROM auth_user<br/>WHERE id = 1
    
    ORM->>DB: SELECT permission.id<br/>FROM auth_permission<br/>INNER JOIN auth_user_user_permissions<br/>ON permission.id = permission_id<br/>WHERE user_id = 1<br/>AND codename = 'can_edit_article'
    
    ORM->>DB: SELECT permission.id<br/>FROM auth_permission<br/>INNER JOIN auth_group_permissions<br/>ON permission.id = permission_id<br/>INNER JOIN auth_user_groups<br/>ON group_id = auth_group_permissions.group_id<br/>WHERE user_id = 1<br/>AND codename = 'can_edit_article'
    
    alt is_superuser = True
        DB-->>ORM: Superusuario - todos los permisos
        ORM-->>App: True
    else Permiso directo o de grupo encontrado
        DB-->>ORM: 1 row
        ORM-->>App: True
    else No encontrado
        DB-->>ORM: 0 rows
        ORM-->>App: False
    end
```

---

## 8. Middleware Pipeline

```mermaid
flowchart LR
    subgraph Request Pipeline
        direction LR
        R1[SecurityMiddleware] --> R2[SessionMiddleware]
        R2 --> R3[CommonMiddleware]
        R3 --> R4[CsrfViewMiddleware]
        R4 --> R5[AuthenticationMiddleware]
        R5 --> R6[MessageMiddleware]
        R6 --> VIEW[View]
    end
    
    subgraph Response Pipeline
        direction LR
        VIEW --> R6
        R6 --> R5
        R5 --> R4
        R4 --> R3
        R3 --> R2
        R2 --> R1
        R1 --> USER([Usuario])
    end

    style VIEW fill:#f39c12,color:#fff
```

### Función de cada middleware

| Middleware | En Request | En Response |
|-----------|-----------|-------------|
| **SecurityMiddleware** | Rewrite URLs (SSL) | Headers de seguridad |
| **SessionMiddleware** | Lee cookie de sesión → `request.session` | Guarda sesión en cookie |
| **CommonMiddleware** | URL rewriting, disable client-side caching | ETags |
| **CsrfViewMiddleware** | Verifica token CSRF en POST | Inyecta token CSRF |
| **AuthenticationMiddleware** | `request.user = User` o `AnonymousUser` | - |
| **MessageMiddleware** | `request._messages` | Almacena mensajes en cookie/sesión |

---

## 9. Mapa de URLs del Proyecto

```mermaid
flowchart TD
    ROOT[/] --> ADMIN[/admin/]
    ROOT --> ACCOUNTS[/accounts/]
    ROOT --> CORE[/core/]
    
    ADMIN --> ADMIN_LOGIN[login/ - Admin login]
    ADMIN --> ADMIN_INDEX[index - Dashboard admin]
    ADMIN --> ADMIN_MODELS["usuarios/ - CRUD Users<br/>grupos/ - CRUD Groups<br/>articulos/ - CRUD Articles"]
    
    ACCOUNTS --> SIGNUP[signup/ - GET/POST]
    ACCOUNTS --> LOGIN[login/ - GET/POST]
    ACCOUNTS --> LOGOUT[logout/ - POST]
    ACCOUNTS --> PROFILE[profile/ - GET]
    
    CORE --> HOME["/ - Página de inicio<br/>(pública)"]
    CORE --> DASHBOARD["dashboard/<br/>(LoginRequiredMixin)"]
    CORE --> EDITOR["editor/<br/>(LoginRequiredMixin +<br/>PermissionRequiredMixin:<br/>can_edit_article)"]
    CORE --> ADMIN_PANEL["admin-panel/<br/>(LoginRequiredMixin +<br/>PermissionRequiredMixin:<br/>can_publish_article)"]

    style SIGNUP fill:#2ecc71,color:#fff
    style LOGIN fill:#3498db,color:#fff
    style LOGOUT fill:#e74c3c,color:#fff
    style PROFILE fill:#f39c12,color:#fff
    style DASHBOARD fill:#9b59b6,color:#fff
    style EDITOR fill:#e67e22,color:#fff
    style ADMIN_PANEL fill:#e67e22,color:#fff
    style HOME fill:#95a5a6,color:#fff
```

### Resumen de cada vista

| URL | Vista | Archivo | Template | Protección |
|-----|-------|---------|----------|------------|
| `/accounts/signup/` | `signup_view` | `accounts/views.py` | `accounts/signup.html` | Pública |
| `/accounts/login/` | `login_view` | `accounts/views.py` | `accounts/login.html` | Pública |
| `/accounts/logout/` | `logout_view` | `accounts/views.py` | - (redirect) | POST required |
| `/accounts/profile/` | `profile_view` | `accounts/views.py` | `accounts/profile.html` | `@login_required` |
| `/` | `home_view` | `core/views.py` | `core/home.html` | Pública |
| `/core/dashboard/` | `DashboardView` | `core/views.py` | `core/dashboard.html` | `LoginRequiredMixin` |
| `/core/editor/` | `EditorDashboardView` | `core/views.py` | `core/editor_panel.html` | `LoginRequiredMixin` + `PermissionRequiredMixin` |
| `/core/admin-panel/` | `AdminDashboardView` | `core/views.py` | `core/admin_panel.html` | `LoginRequiredMixin` + `PermissionRequiredMixin` |

---

## Estructura final del proyecto

```mermaid
flowchart LR
    subgraph Django Project
        P[seguridad_acceso_django/]
        
        subgraph Config
            S[settings.py]
            U[urls.py]
            W[wsgi.py]
        end
        
        subgraph App Accounts
            AV[views.py<br/>- signup_view<br/>- login_view<br/>- logout_view<br/>- profile_view]
            AF[forms.py<br/>- SignUpForm<br/>- LoginForm]
            AU[urls.py]
            AT["templates/accounts/<br/>- login.html<br/>- signup.html<br/>- profile.html"]
        end
        
        subgraph App Core
            CV[views.py<br/>- DashboardView<br/>- EditorDashboardView<br/>- AdminDashboardView]
            CM[models.py<br/>- Article]
            CU[urls.py]
            CA[admin.py]
            CT["templates/core/<br/>- home.html<br/>- dashboard.html<br/>- editor_panel.html<br/>- admin_panel.html"]
        end
        
        subgraph Templates Global
            B[base.html]
            E[403.html]
        end
    end

    P --> Config
    P --> App Accounts
    P --> App Core
    P --> Templates Global
```

---

*Documentación generada para el proyecto `seguridad_acceso_django` — Autenticación y Permisos con Django.*
