import logging
from django.db import models
from django.contrib.auth.models import User
from accounts.models import PREFECTURES
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.mail import send_mail

# ★職種リストを修正しました
# ジャンルごとにコメントで区切っています
JOB_CATEGORIES = [
    # --- 多能工 ---
    ('general', '多能工・手元'),

    # --- 建築・躯体 ---
    ('carpenter', '大工（造作・建具）'),
    ('formwork', '型枠大工・鉄筋工'),
    ('plasterer', '左官・タイル'),       # 追加
    ('sheet_metal', '板金・外壁・屋根'), # 追加
    ('lgs', '軽天・ボード貼り'),         # 追加

    # --- 設備 ---
    ('electric', '電気工・通信・消防'),
    ('plumbing', '配管工・設備・水道'),
    ('hvac', '空調・ダクト'),

    # --- 内装・仕上げ ---
    ('interior', '内装（クロス・床）'),
    ('painting', '塗装・防水'),
    ('scaffold', '鳶・足場'),
    ('cleaning', '美装'),

    # --- 管理・その他 ---
    ('supervisor', '現場監督・現場代理人'), # 追加
    ('other', 'その他'),
]

class Job(models.Model):
    title = models.CharField(max_length=100, verbose_name="仕事のタイトル")
    category = models.CharField(max_length=50, choices=JOB_CATEGORIES, default='general', verbose_name='業種・職種')
    work_date = models.CharField(max_length=100, blank=True, verbose_name="勤務日・期間")
    description = models.TextField(verbose_name="作業内容の詳細")
    working_hours = models.CharField(max_length=100, blank=True, verbose_name="勤務時間帯")
    break_time = models.CharField(max_length=100, blank=True, verbose_name="休憩時間")
    qualifications = models.TextField(blank=True, verbose_name="応募資格・必要な道具など")
    notes = models.TextField(blank=True, verbose_name="備考")
    price = models.IntegerField(verbose_name="金額")
    UNIT_CHOICES = [('日', '日給'), ('時', '時給'), ('件', '1件あたり')]
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES, default='日', verbose_name="単位")
    prefecture = models.CharField(max_length=10, choices=PREFECTURES, default='徳島県', verbose_name="都道府県")
    city = models.CharField(max_length=50, blank=True, default='', verbose_name="市区町村")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deadline = models.DateTimeField(null=True, blank=True, verbose_name="募集期限")
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='jobs')
    is_closed = models.BooleanField(default=False, verbose_name="募集終了")
    headcount = models.IntegerField(default=1, verbose_name="募集人数")

    class Meta:
        verbose_name = "案件"
        verbose_name_plural = "案件"

    def __str__(self):
        return self.title

    @property
    def is_new(self):
        return self.created_at >= timezone.now() - timedelta(hours=48)

    @property
    def accepted_count(self):
        # 契約成立・業務完了になった人数をカウントする
        return self.applications.filter(status__in=['contracted', 'completed']).count()
    
    @property
    def recruitment_status(self):
        limit = getattr(self, 'headcount', 1) 
        return f"{self.accepted_count} / {limit}"

    @property
    def remaining_headcount(self):
        # 「契約成立」または「業務完了」になった人数だけを引く（交渉中はまだ引かない）
        filled_count = self.applications.filter(status__in=['contracted', 'completed']).count()
        return max(0, self.headcount - filled_count)


class Application(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    applicant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    applied_at = models.DateTimeField(auto_now_add=True)
    
    STATUS_CHOICES = (
        ('pending', '審査中'),
        ('accepted', '交渉中（チャットへ）'), 
        ('contracted', '契約成立'),
        ('completed', '業務完了'),
        ('canceled', '辞退'),
        ('rejected', '見送り（また今度お願いします）'),
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    class Meta:
        verbose_name = "応募"
        verbose_name_plural = "応募"

    def __str__(self):
        return f"{self.applicant.username} -> {self.job.title}"


class Message(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        verbose_name = "チャット"
        verbose_name_plural = "チャット"


class Review(models.Model):
    REVIEW_TYPE_CHOICES = (
        ('employer_to_worker', '発注者からワーカーへ'),
        ('worker_to_employer', 'ワーカーから発注者へ'),
    )

    job = models.ForeignKey('Job', on_delete=models.CASCADE, related_name='reviews', verbose_name='対象案件')
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='given_reviews', verbose_name='評価者')
    reviewee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_reviews', verbose_name='被評価者')
    review_type = models.CharField('評価タイプ', max_length=20, choices=REVIEW_TYPE_CHOICES)
    
    ability = models.IntegerField('能力', validators=[MinValueValidator(0), MaxValueValidator(10)], null=True, blank=True)
    cooperation = models.IntegerField('協調性', validators=[MinValueValidator(0), MaxValueValidator(10)], null=True, blank=True)
    diligence = models.IntegerField('勤勉性', validators=[MinValueValidator(0), MaxValueValidator(10)], null=True, blank=True)
    humanity = models.IntegerField('人間性', validators=[MinValueValidator(0), MaxValueValidator(10)], null=True, blank=True)
    utility_amount = models.IntegerField('有用性(金額)', null=True, blank=True)
    utility_score = models.IntegerField('有用性スコア', validators=[MinValueValidator(0), MaxValueValidator(10)], null=True, blank=True)

    working_hours = models.IntegerField('作業時間', validators=[MinValueValidator(0), MaxValueValidator(10)], null=True, blank=True)
    reward = models.IntegerField('報酬', validators=[MinValueValidator(0), MaxValueValidator(10)], null=True, blank=True)
    job_content = models.IntegerField('仕事内容', validators=[MinValueValidator(0), MaxValueValidator(10)], null=True, blank=True)
    preparation = models.IntegerField('段取り', validators=[MinValueValidator(0), MaxValueValidator(10)], null=True, blank=True)
    credibility = models.IntegerField('信用性', validators=[MinValueValidator(0), MaxValueValidator(10)], null=True, blank=True)

    comment = models.TextField('コメント', blank=True)
    created_at = models.DateTimeField('評価日時', auto_now_add=True)

    class Meta:
        verbose_name = "評価"
        verbose_name_plural = "評価"

    def save(self, *args, **kwargs):
        if self.review_type == 'employer_to_worker' and self.utility_amount is not None:
            self.utility_score = self.calculate_utility_score(self.utility_amount)
        super().save(*args, **kwargs)

    @staticmethod
    def calculate_utility_score(amount):
        if amount <= 3499: return 0
        if amount <= 6499: return 1
        if amount <= 9499: return 2
        if amount <= 12499: return 3
        if amount <= 15499: return 4
        if amount <= 18499: return 5
        if amount <= 21499: return 6
        if amount <= 24499: return 7
        if amount <= 27499: return 8
        if amount <= 30499: return 9
        return 10

    def __str__(self):
        return f"{self.reviewer} -> {self.reviewee} ({self.job})"
    
class Contact(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField("お名前", max_length=100)
    email = models.EmailField("メールアドレス")
    subject = models.CharField("件名", max_length=200)
    message = models.TextField("お問い合わせ内容")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "お問い合わせ"
        verbose_name_plural = "お問い合わせ"

    def __str__(self):
        return self.subject

# --- お知らせ（通知）モデル（整理完了） ---
class Notification(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', verbose_name='受信者')
    title = models.CharField(max_length=100, verbose_name='タイトル', default='お知らせ')
    message = models.TextField(verbose_name='メッセージ', default='')
    link = models.CharField(max_length=255, blank=True, null=True, verbose_name='リンク先URL（任意）')
    is_read = models.BooleanField(default=False, verbose_name='既読フラグ')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='作成日時')

    class Meta:
        ordering = ['-created_at']
        verbose_name = "通知"
        verbose_name_plural = "通知"

    def __str__(self):
        return f"{self.recipient.username}宛: {self.title}"
    
 # --- ここから追加：全ユーザーへの一斉お知らせ（拡声器） ---
class Broadcast(models.Model):
    title = models.CharField(max_length=100, verbose_name='タイトル')
    message = models.TextField(verbose_name='メッセージ')
    link = models.CharField(max_length=255, blank=True, null=True, verbose_name='リンク先URL（任意）')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='作成日時')

    class Meta:
        verbose_name = '全ユーザーへの一斉お知らせ'
        verbose_name_plural = '全ユーザーへの一斉お知らせ'

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        # 新しくお知らせが作成された時だけ、全員に通知とメールを飛ばす
        if is_new:
            # メールアドレスが登録されている全ユーザーを取得
            users = User.objects.exclude(email='')
            
            # 1. サイト内のベルマーク通知（Notification）を全員分一斉に作成
            notifications = [
                Notification(recipient=user, title=self.title, message=self.message, link=self.link)
                for user in users
            ]
            Notification.objects.bulk_create(notifications)

            # 2. 全員にメールを一斉送信
            messages = []
            from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'info@elchristo.com')
            for user in users:
                mail_body = f"{user.username} 様\n\nエルクリスト運営局からのお知らせです。\n\n【{self.title}】\n{self.message}\n\n"
                if self.link:
                    mail_body += f"詳細はこちら: {self.link}\n\n"
                mail_body += "------------------------\nエルクリスト運営局"
                
                messages.append((self.title, mail_body, from_email, [user.email]))
            
            # 1人の失敗で他の人への送信や保存処理を止めない。失敗の理由は Render の Logs に出す
            logger = logging.getLogger('jobs.broadcast')
            sent = 0
            for subject, body, sender, recipients in messages:
                try:
                    sent += send_mail(subject, body, sender, recipients)
                except Exception:
                    logger.exception('一斉お知らせメールの送信に失敗しました（宛先ユーザーへの1通）')
            if messages:
                logger.info('一斉お知らせメール: %s / %s 通を送信', sent, len(messages))

    def __str__(self):
        return self.title

# jobs/models.py の一番下などに追記

class News(models.Model):
    CATEGORY_CHOICES = (
        ('info', 'お知らせ'),
        ('update', 'アップデート'),
        ('maintenance', 'メンテナンス'),
        ('campaign', 'キャンペーン'),
    )
    
    title = models.CharField('タイトル', max_length=100)
    content = models.TextField('本文')
    category = models.CharField('カテゴリー', max_length=20, choices=CATEGORY_CHOICES, default='info')
    is_published = models.BooleanField('公開する', default=True)
    created_at = models.DateTimeField('作成日時', auto_now_add=True)
    updated_at = models.DateTimeField('更新日時', auto_now=True)

    class Meta:
        verbose_name = 'お知らせ'
        verbose_name_plural = 'お知らせ一覧'
        ordering = ['-created_at'] # 新しい順に並べる

    def __str__(self):
        return self.title

    # ▼▼ ここから下を jobs/models.py の一番下に追記 ▼▼

class UraProfile(models.Model):
    """裏案件（ワーカーアピール）用のプロフィール"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='ura_profile')
    is_published = models.BooleanField(default=False, verbose_name='裏案件を公開する（ON/OFF）')
    
    # 職種や経歴
    main_occupation = models.CharField(max_length=50, verbose_name='職種（メイン）', help_text='例: 電気工')
    sub_occupations = models.CharField(max_length=100, blank=True, null=True, verbose_name='職種（サブ2種まで）', help_text='例: 空調・手元')
    base_location = models.CharField(max_length=50, verbose_name='主な活動拠点', help_text='例: 徳島県徳島市')
    experience_years = models.CharField(max_length=20, verbose_name='経験年数', help_text='例: 25年')
    
    # 詳細な希望
    good_at = models.TextField(blank=True, null=True, verbose_name='得意な工事（現場）', help_text='例: 木造建築物')
    bad_at = models.TextField(blank=True, null=True, verbose_name='不得手な工事（現場）', help_text='例: 汚水、浄化槽')
    desired_daily_wage = models.CharField(max_length=50, verbose_name='希望する日当額', help_text='例: 20,000円+交通費')
    self_introduction = models.TextField(blank=True, null=True, verbose_name='自己紹介')
    
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}の裏プロフィール"


class WorkerAvailability(models.Model):
    """ワーカーのカレンダー（空き状況）"""
    STATUS_CHOICES = (
        ('available', '◎ 空き'),
        ('negotiable', '△ 要相談'),
        ('unavailable', '× 不可'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='availabilities')
    date = models.DateField(verbose_name='日付')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available', verbose_name='ステータス')

    class Meta:
        unique_together = ('user', 'date') # 同じ日に2つ以上の予定を作れないようにする

    def __str__(self):
        return f"{self.user.username} - {self.date} ({self.get_status_display()})"


class Scout(models.Model):
    """スカウト送信履歴"""
    STATUS_CHOICES = (
        ('pending', '返答待ち'),
        ('accepted', '承諾（チャットへ）'),
        ('declined', '辞退'),
    )
    employer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scouts_sent', verbose_name='スカウトした人（雇い主）')
    worker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scouts_received', verbose_name='スカウトされた人（ワーカー）')
    target_job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='scouts', verbose_name='誘いたい表案件')
    message = models.TextField(verbose_name='スカウトメッセージ')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "スカウト"
        verbose_name_plural = "スカウト"

    def __str__(self):
        return f"{self.employer.username} から {self.worker.username} へのスカウト"

 # ▼▼▼ ここから下を追加：Eポイントの履歴（通帳）モデル ▼▼▼

class EPointHistory(models.Model):
    """
    Eポイントの獲得・消費履歴（通帳）
    後から不正がないか、どのような行動でポイントを得たかを確認するための重要テーブル
    """
    ACTION_CHOICES = (
        ('job_posted', '案件投稿'),         # 1pt
        ('job_contracted', '案件契約成立'), # 1pt
        ('job_completed', '業務完了報告'),  # 3pt
        ('scout_accepted', 'スカウト承諾'), # 2pt
        ('review_given', '評価を送信'),     # 1pt
        ('review_received', '評価を受信'),  # 1pt
        ('other', 'その他（調整など）'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='epoint_histories', verbose_name='ユーザー')
    action_type = models.CharField(max_length=50, choices=ACTION_CHOICES, verbose_name='アクション種別')
    points = models.IntegerField(verbose_name='増減ポイント', help_text='獲得はプラス、消費はマイナス')
    description = models.CharField(max_length=255, verbose_name='詳細', help_text='例: 案件「〇〇」の契約成立')
    
    # どの案件や評価に紐づくポイントか（後で追跡できるようにしておく）
    related_job = models.ForeignKey(Job, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    related_application = models.ForeignKey(Application, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='発生日時')

    class Meta:
        verbose_name = 'Eポイント履歴'
        verbose_name_plural = 'Eポイント履歴一覧'
        ordering = ['-created_at']

    def __str__(self):
        sign = "+" if self.points > 0 else ""
        return f"{self.user.username} | {self.get_action_type_display()} ({sign}{self.points}pt)"

    def save(self, *args, **kwargs):
        """
        履歴が保存された瞬間、ユーザーの Profile の e_points にも自動で足し算・引き算を行う
        """
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        if is_new:
            # プロフィールを取得してポイントを合算
            profile = self.user.profile
            profile.e_points += self.points
            profile.save()

# ▲▲▲ 追加ここまで ▲▲▲

class BlockedEmail(models.Model):
    email = models.EmailField(unique=True, verbose_name="ブロックするメールアドレス")
    reason = models.CharField(max_length=255, blank=True, verbose_name="理由")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email

    class Meta:
        verbose_name = "ブロックメールアドレス"
        verbose_name_plural = "ブロックメールアドレス"