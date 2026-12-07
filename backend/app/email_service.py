from __future__ import annotations

import asyncio
import logging
import smtplib
import ssl
from email.message import EmailMessage

from .config import get_settings


logger = logging.getLogger("ozon_manager.email")
settings = get_settings()


class EmailDeliveryError(RuntimeError):
    pass


def _mask_email(email: str) -> str:
    local, separator, domain = email.partition("@")
    if not separator:
        return "***"
    visible = local[:2] if len(local) > 2 else local[:1]
    return f"{visible}***@{domain}"


def _send_smtp(email: str, code: str, ttl_minutes: int) -> None:
    if not settings.smtp_host or not settings.smtp_from_email:
        raise EmailDeliveryError("SMTP 邮件服务尚未配置")

    message = EmailMessage()
    message["Subject"] = "Ozon管家登录验证码"
    message["From"] = (
        f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
    )
    message["To"] = email
    message.set_content(
        "\n".join(
            [
                "你正在登录或注册 Ozon管家工作台。",
                "",
                f"验证码：{code}",
                f"有效期：{ttl_minutes} 分钟",
                "",
                "如果这不是你的操作，请忽略本邮件。",
            ]
        )
    )
    message.add_alternative(
        f"""
        <html>
          <body style="margin:0;background:#07111e;color:#eef7ff;font-family:Arial,'PingFang SC',sans-serif">
            <div style="max-width:560px;margin:0 auto;padding:36px 24px">
              <p style="color:#63d7ff;font-size:12px;letter-spacing:.16em">OZON KEEPER WORKBENCH</p>
              <h1 style="margin:12px 0;font-size:28px">登录验证码</h1>
              <p style="color:#a9bfd8;line-height:1.8">你正在登录或注册 Ozon管家工作台，请在页面中输入以下验证码。</p>
              <div style="margin:24px 0;padding:20px;border:1px solid #2e78d8;border-radius:14px;background:#0c2242;color:#7de2ff;font-size:34px;font-weight:800;letter-spacing:.2em;text-align:center">{code}</div>
              <p style="color:#7389a5;font-size:13px">验证码 {ttl_minutes} 分钟内有效。如果这不是你的操作，请忽略本邮件。</p>
            </div>
          </body>
        </html>
        """,
        subtype="html",
    )

    context = ssl.create_default_context()
    if settings.smtp_use_ssl:
        server: smtplib.SMTP = smtplib.SMTP_SSL(
            settings.smtp_host,
            settings.smtp_port,
            timeout=20,
            context=context,
        )
    else:
        server = smtplib.SMTP(
            settings.smtp_host,
            settings.smtp_port,
            timeout=20,
        )
    try:
        server.ehlo()
        if not settings.smtp_use_ssl and settings.smtp_starttls:
            server.starttls(context=context)
            server.ehlo()
        if settings.smtp_username:
            server.login(settings.smtp_username, settings.smtp_password)
        server.send_message(message)
    finally:
        try:
            server.quit()
        except smtplib.SMTPException:
            server.close()


async def send_verification_email(email: str, code: str) -> str:
    mode = settings.email_delivery_mode.strip().lower()
    ttl_minutes = max(1, settings.email_code_ttl_seconds // 60)
    if mode == "console":
        logger.warning(
            "Workbench verification code for %s: %s",
            _mask_email(email),
            code,
        )
        return "console"
    if mode != "smtp":
        raise EmailDeliveryError("不支持的邮件发送模式")

    try:
        await asyncio.to_thread(_send_smtp, email, code, ttl_minutes)
    except (OSError, smtplib.SMTPException, EmailDeliveryError) as exc:
        logger.exception("Verification email delivery failed for %s", _mask_email(email))
        raise EmailDeliveryError("验证码邮件发送失败，请稍后重试") from exc
    return "smtp"
