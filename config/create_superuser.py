import os
import django

# Djangoの設定を読み込む
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth.models import User

# パスワードはコードに書かず、環境変数 ADMIN_PASSWORD から読む
password = os.environ.get('ADMIN_PASSWORD')

# すでにadminがいるか確認して、いなければ作る
if not password:
    print("★環境変数 ADMIN_PASSWORD がないため、管理ユーザーは作成しません。")
elif not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', password)
    print("★管理ユーザー(admin)を作成しました！")
else:
    print("★管理ユーザーはすでに存在します。")