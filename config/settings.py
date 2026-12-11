"""
Django settings for config project.
Updated for SSL Email Support & Render Stability.
"""

from pathlib import Path
import os
import dj_database_url
import environ

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# .envファイルを読み込む
env = environ.Env()
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

# ==========================================
# セキュリティ設定
# ==========================================

# ③ 直書きを消して、金庫（.env）から取り出すように変更！
SECRET_KEY = env('SECRET_KEY')

# ④ DEBUGも金庫から取り出すように変更！（万が一読み込めない時は安全のためFalseになる設定）
DEBUG = env.bool('DEBUG', default=False)

# ★今回変更：'*'（すべて許可）から、セキュリティを高めつつ新しいドメインを許可する形に変更しました
ALLOWED_HOSTS = [
    'kensetsu-app-1.onrender.com',
    'el-christo.jp',
    'www.el-christo.jp',
    'localhost',
    '127.0.0.1',
    '.ngrok-free.dev',
]


# ==========================================
# アプリケーション定義
# ==========================================

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    # ... 拡張ライブラリ ...
    'cloudinary_storage',
    'cloudinary',
    'storages',  # ← これを追記
    # ... 自作アプリ ...
    'jobs',
    'accounts',
    'pages',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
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
                # ★修正: 存在しないファイルを読み込まないよう削除しました
                # 'jobs.context_processors.pending_verification_count', 
                # ★これを一番下に追加してください
                # 「プロジェクト名」の部分は、settings.pyが入っているフォルダ名に書き換えてください
                'config.context_processors.app_detection',
                # 無料ランクの期限切れを毎アクセスでチェックして自動降格させる
                'accounts.context_processors.rank_downgrade_check',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# ==========================================
# データベース設定
# ==========================================

DATABASES = {
    'default': dj_database_url.config(
        default='sqlite:///' + str(BASE_DIR / 'db.sqlite3'),
        conn_max_age=600
    )
}


# ==========================================
# 言語・時間設定
# ==========================================

LANGUAGE_CODE = 'ja'
TIME_ZONE = 'Asia/Tokyo'
USE_I18N = True
USE_TZ = True


# ==========================================
# 静的ファイル (CSS/JS) 設定
# ==========================================

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

#STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'



# ==========================================
# 画像ファイル (Media) 設定 (Cloudinary)
# ==========================================

# 1. Cloudinaryの設定
CLOUDINARY_STORAGE = {
    'CLOUD_NAME': os.environ.get('CLOUDINARY_CLOUD_NAME'),
    'API_KEY': os.environ.get('CLOUDINARY_API_KEY'),
    'API_SECRET': os.environ.get('CLOUDINARY_API_SECRET'),
}

# 2. 画像の保存先をCloudinaryに変更
#DEFAULT_FILE_STORAGE = 'cloudinary_storage.storage.MediaCloudinaryStorage'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ==========================================
# 画像ファイル (Media) 設定 
# ==========================================

# --- AWS S3 設定 (機密データ用) ---
AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
AWS_S3_REGION_NAME = 'ap-northeast-1'

# S3のURLに署名（期限付きの鍵）を付ける設定（セキュリティ強化）
AWS_S3_SIGNATURE_VERSION = 's3v4'
AWS_S3_FILE_OVERWRITE = False
AWS_DEFAULT_ACL = None
AWS_S3_VERIFY = True



# ==========================================
# ログイン・ログアウト設定
# ==========================================

LOGIN_REDIRECT_URL = 'home'
LOGOUT_REDIRECT_URL = 'home'



# ==========================================
# 本番環境セキュリティ（Render）
# ==========================================

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

CSRF_TRUSTED_ORIGINS = [
    'https://*.onrender.com',
    'https://*.ngrok-free.dev',
    'http://localhost',
    'http://127.0.0.1',
    # ★今回追加：独自ドメインでのフォーム送信やStripe決済を許可します
    'https://el-christo.jp',
    'https://www.el-christo.jp',
]

if 'RENDER' in os.environ:
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SAMESITE = 'None'
    SESSION_COOKIE_SAMESITE = 'None'

# ==========================================
# Stripe設定
# ==========================================

STRIPE_PUBLISHABLE_KEY = env('STRIPE_PUBLISHABLE_KEY')
STRIPE_SECRET_KEY = env('STRIPE_SECRET_KEY')

STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET', '')

STRIPE_PRICE_IDS = {
    'silver': 'price_1TdqlZDFW7Advb6AsoCT0CLl',
    'gold': 'price_1TdqpbDFW7Advb6AUyb8AdhJ',
    'platinum': 'price_1TdqqDDFW7Advb6AeKqv4CRm',
}

# ==========================================
# ストレージ設定 (Django 5.0+ 対応版)
# ==========================================
STORAGES = {
    # 静的ファイル (CSS/JS) -> WhiteNoiseを使う
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
    # メディアファイル (画像) -> Cloudinaryを使う
    "default": {
        "BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage",
    },
}
# --- メール送信設定（Brevo のAPI経由） ---
# Render の無料プランはメール送信用ポート（25/465/587）への通信を止めているため、
# SMTP ではなく HTTPS の API（django-anymail + Brevo）で送る。
# 必要な環境変数（Renderに設定。値はコードに書かない）:
#   BREVO_API_KEY       Brevo の API キー
#   MAIL_FROM_ADDRESS   送信元アドレス（Brevoで認証したドメインのもの。例: noreply@el-christo.jp）
BREVO_API_KEY = os.environ.get('BREVO_API_KEY', '')
MAIL_FROM_ADDRESS = os.environ.get('MAIL_FROM_ADDRESS', 'noreply@el-christo.jp')
if BREVO_API_KEY:
    EMAIL_BACKEND = 'anymail.backends.brevo.EmailBackend'
    ANYMAIL = {'BREVO_API_KEY': BREVO_API_KEY}
else:
    # APIキーがない環境（ローカル開発など）では、送らずにログへ出すだけ
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = '建設マッチング-Elchristo-運営局 <' + MAIL_FROM_ADDRESS + '>'
SERVER_EMAIL = DEFAULT_FROM_EMAIL
EMAIL_TIMEOUT = 10

# --- ログ設定 ---
# エラーを Render の Logs（標準出力）に出す。パスワードや設定値は出さない。
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'simple': {'format': '[{levelname}] {name}: {message}', 'style': '{'},
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'simple'},
    },
    'root': {'handlers': ['console'], 'level': 'WARNING'},
    'loggers': {
        'django': {'handlers': ['console'], 'level': 'WARNING', 'propagate': False},
        'django.request': {'handlers': ['console'], 'level': 'ERROR', 'propagate': False},
        'jobs': {'handlers': ['console'], 'level': 'INFO', 'propagate': False},
        'accounts': {'handlers': ['console'], 'level': 'INFO', 'propagate': False},
    },
}
