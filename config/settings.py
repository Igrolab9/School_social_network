import os
from pathlib import Path
from decouple import config
from csp.constants import NONCE

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY', default='change-me-in-production')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third-party
    'csp',
    # Local apps
    'accounts.apps.AccountsConfig',
    'communities.apps.CommunitiesConfig',
    'messaging.apps.MessagingConfig',
    'content_moderation.apps.ContentModerationConfig',
    'pet_system.apps.PetSystemConfig',
    'news_feed.apps.NewsFeedConfig',
    'achievements',  # Добавь эту строку
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'csp.middleware.CSPMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                # Даёт шаблонам {{ CSP_NONCE }} для безопасных inline-скриптов
                'csp.context_processors.nonce',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ------------------------------------------------------------------
# Вложения в личных сообщениях
# ------------------------------------------------------------------
# Приватное хранилище ВНЕ MEDIA_ROOT: файлы из папки private_media
# НЕ раздаются веб-сервером напрямую. Скачать вложение можно только
# через специальную view, которая проверяет права доступа.
PRIVATE_MEDIA_ROOT = BASE_DIR / 'private_media'

# Лимиты размера (в байтах). 10 МБ — с запасом для фото со смартфона,
# но меньше общего лимита запроса DATA_UPLOAD_MAX_MEMORY_SIZE (15 МБ).
MESSAGE_ATTACHMENT_MAX_IMAGE_SIZE = 10 * 1024 * 1024
MESSAGE_ATTACHMENT_MAX_FILE_SIZE = 10 * 1024 * 1024

# Белые списки расширений (политика платформы: видео и аудио ЗАПРЕЩЕНЫ).
# SVG запрещён намеренно: внутри SVG можно спрятать JavaScript (XSS).
MESSAGE_ALLOWED_IMAGE_EXTENSIONS = ('jpg', 'jpeg', 'png', 'gif', 'webp')
MESSAGE_ALLOWED_FILE_EXTENSIONS = (
    'pdf', 'txt', 'csv', 'rtf',
    'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
    'odt', 'ods', 'odp', 'zip',
)

# Защита от «пиксельных бомб»: картинка 40 000×40 000 весит килобайты,
# но при открытии съедает гигабайты памяти. Ограничиваем число пикселей.
MESSAGE_ATTACHMENT_MAX_PIXELS = 40_000_000  # 40 мегапикселей

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

AUTH_USER_MODEL = 'accounts.CustomUser'

# Security settings
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True

# File upload limits (15MB for photos from smartphones)
DATA_UPLOAD_MAX_MEMORY_SIZE = 15 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 15 * 1024 * 1024

# CSP settings (django-csp 4.0+ format)
# NONCE в script-src разрешает только те inline-скрипты,
# у которых есть атрибут nonce="{{ CSP_NONCE }}" (защита от XSS).
CONTENT_SECURITY_POLICY = {
    'DIRECTIVES': {
        'default-src': ("'self'",),
        'script-src': ("'self'", NONCE),
        'style-src': ("'self'", "'unsafe-inline'"),
        'img-src': ("'self'", "data:"),
    }
}

# Настройки перенаправления для авторизации
LOGIN_URL = 'login'  # Имя URL из config/urls.py (path('login/', ...))
LOGIN_REDIRECT_URL = 'my_profile'  # Куда идти после входа
LOGOUT_REDIRECT_URL = 'home'  # Куда идти после выхода
