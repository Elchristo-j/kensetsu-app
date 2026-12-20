from django import template
from django.utils import timezone

register = template.Library()

@register.filter
def custom_timesince(value):
    """
    作成日時からの経過時間をカスタム表示するフィルタ
    - 24時間以内: 「〇〇時間前」
    - 24〜48時間: 「1日と〇〇時間前」
    - 48時間以降: 「〇〇日前」
    """
    if not value:
        return ""

    now = timezone.now()
    diff = now - value

    # 経過秒数
    seconds = diff.total_seconds()
    
    # 24時間（86400秒）未満
    if seconds < 86400:
        hours = int(seconds // 3600)
        # 1時間未満の場合
        if hours == 0:
            minutes = int(seconds // 60)
            return f"{minutes}分前"
        return f"{hours}時間前"

    # 48時間（172800秒）未満
    elif seconds < 172800:
        hours = int((seconds - 86400) // 3600)
        return f"1日と{hours}時間前"

    # それ以降
    else:
        return f"{diff.days}日前"

# --- お知らせ本文のURLをリンクにする（日本語向け） ---
import re

from django.utils.html import escape
from django.utils.safestring import mark_safe

# URLとして扱うのは半角英数字と記号だけ。日本語の文字や全角かっこ「（）」「。」が来たらそこでURLが終わる。
_URL_RE = re.compile(r"https?://[A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]+")
# URLの末尾に付いた半角の句読点やかっこはURLに含めない
_TRAILING = ".,;:!?'\")]"


@register.filter(needs_autoescape=True)
def urlize_ja(value, autoescape=True):
    """
    本文中の http:// / https:// で始まるURLをリンクにする。
    Django標準の urlize は空白で区切られたURLしか拾えないため、
    「（https://example.com/）」のように日本語や全角かっこに挟まれたURLにも対応する。
    URL以外の部分はエスケープするので、本文のHTMLがそのまま効くことはない。
    """
    if value is None:
        return ""
    text = str(value)
    parts = []
    pos = 0
    for m in _URL_RE.finditer(text):
        url = m.group(0)
        end = m.end()
        while url and url[-1] in _TRAILING:
            # 閉じかっこは、URLの中に開きかっこがある場合だけ残す
            if url[-1] == ")" and url.count("(") >= url.count(")"):
                break
            if url[-1] == "]" and url.count("[") >= url.count("]"):
                break
            url = url[:-1]
            end -= 1
        if len(url) <= len("https://"):
            continue
        parts.append(escape(text[pos:m.start()]))
        safe_url = escape(url)
        parts.append(
            f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer nofollow">{safe_url}</a>'
        )
        pos = end
    parts.append(escape(text[pos:]))
    return mark_safe("".join(parts))
