import os
import textwrap

BASE_DIR = r"c:\bookstore-microservice"

SERVICES = [
    "staff-service", "manager-service", "customer-service", "catalog-service",
    "book-service", "cart-service", "order-service", "ship-service",
    "pay-service", "comment-rate-service", "recommender-ai-service", "api-gateway"
]

def create_project_structure():
    if not os.path.exists(BASE_DIR):
        os.makedirs(BASE_DIR)
        
    for service in SERVICES:
        srv_path = os.path.join(BASE_DIR, service)
        os.makedirs(srv_path, exist_ok=True)
        
        # Write requirements.txt
        reqs = "django>=4.2\ndjangorestframework>=3.14\nrequests>=2.31\n"
        with open(os.path.join(srv_path, "requirements.txt"), "w", encoding="utf-8") as f:
            f.write(reqs)
            
        # Write Dockerfile
        dockerfile = textwrap.dedent("""\
        FROM python:3.11-slim
        WORKDIR /app
        COPY requirements.txt .
        RUN pip install -r requirements.txt
        COPY . .
        RUN python manage.py migrate --run-syncdb
        CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
        """)
        with open(os.path.join(srv_path, "Dockerfile"), "w", encoding="utf-8") as f:
            f.write(dockerfile)

        # Basic Django skeleton
        core_dir = os.path.join(srv_path, "core")
        api_dir = os.path.join(srv_path, "api")
        os.makedirs(core_dir, exist_ok=True)
        os.makedirs(api_dir, exist_ok=True)

    for d in [core_dir, api_dir]:
        with open(os.path.join(d, "__init__.py"), "w", encoding="utf-8") as f:
            f.write("")

    manage_py = textwrap.dedent("""\
    import os
    import sys
    
    def main():
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
        try:
            from django.core.management import execute_from_command_line
        except ImportError as exc:
            raise ImportError("Couldn't import Django.") from exc
        execute_from_command_line(sys.argv)
    
    if __name__ == '__main__':
        main()
    """)
    with open(os.path.join(srv_path, "manage.py"), "w", encoding="utf-8") as f:
        f.write(manage_py)

    settings_py = textwrap.dedent("""\
    import os
    from pathlib import Path
    BASE_DIR = Path(__file__).resolve().parent.parent
    SECRET_KEY = 'insecure-dev-key'
    DEBUG = True
    ALLOWED_HOSTS = ['*']
    INSTALLED_APPS = [
        'django.contrib.admin',
        'django.contrib.auth',
        'django.contrib.contenttypes',
        'django.contrib.sessions',
        'django.contrib.messages',
        'django.contrib.staticfiles',
        'rest_framework',
        'api',
    ]
    MIDDLEWARE = [
        'django.middleware.security.SecurityMiddleware',
        'django.contrib.sessions.middleware.SessionMiddleware',
        'django.middleware.common.CommonMiddleware',
        'django.contrib.auth.middleware.AuthenticationMiddleware',
        'django.contrib.messages.middleware.MessageMiddleware',
    ]
    ROOT_URLCONF = 'core.urls'
    TEMPLATES = [
        {
            'BACKEND': 'django.template.backends.django.DjangoTemplates',
            'DIRS': [os.path.join(BASE_DIR, 'templates')] if 'api-gateway' in str(BASE_DIR) else [],
            'APP_DIRS': True,
            'OPTIONS': {
                'context_processors': [
                    'django.template.context_processors.debug',
                    'django.template.context_processors.request',
                    'django.contrib.auth.context_processors.auth',
                    'django.contrib.messages.context_processors.messages',
                ],
            },
        },
    ]
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
    STATIC_URL = 'static/'
    DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
    """)
    with open(os.path.join(core_dir, "settings.py"), "w", encoding="utf-8") as f:
        f.write(settings_py)

        core_urls_py = textwrap.dedent("""\
        from django.urls import path, include
        urlpatterns = [
            path('', include('api.urls')),
        ]
        """)
        with open(os.path.join(core_dir, "urls.py"), "w", encoding="utf-8") as f:
            f.write(core_urls_py)

        api_apps_py = textwrap.dedent("""\
        from django.apps import AppConfig
        class ApiConfig(AppConfig):
            default_auto_field = 'django.db.models.BigAutoField'
            name = 'api'
        """)
        with open(os.path.join(api_dir, "apps.py"), "w", encoding="utf-8") as f:
            f.write(api_apps_py)

if __name__ == '__main__':
    create_project_structure()
    print("Base structure generated.")
