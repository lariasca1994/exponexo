import html
import logging

import httpx

from app.config import get_settings


logger = logging.getLogger("exponexo.email")

# In-memory mailbox for local development & automated tests when Brevo is not configured
_dev_outbox: list[dict[str, str]] = []


def get_last_dev_code(email: str, purpose: str | None = None) -> str | None:
    normalized = email.strip().lower()
    for item in reversed(_dev_outbox):
        if item["email"] == normalized and (purpose is None or item["purpose"] == purpose):
            return item["code"]
    return None


def clear_dev_outbox() -> None:
    _dev_outbox.clear()


def correo_codigo(name: str, code: str, purpose: str, minutes: int, portal_url: str) -> str:
    """Correo del código con los colores del portal (portal/src/estilos/tokens.css)."""
    logo = html.escape(f"{portal_url.rstrip('/')}/apple-touch-icon.png")
    mono = "ui-monospace,'SFMono-Regular',Menlo,Consolas,'Liberation Mono',monospace"
    return (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light">'
        "<title>Código de verificación · Plataforma de ferias y eventos</title></head>"
        '<body style="margin:0;padding:0;background:#f8fafc;-webkit-text-size-adjust:100%;">'
        f'<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">Tu código vence en {minutes} minutos.</div>'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f8fafc;padding:32px 12px;"><tr><td align="center">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:580px;background:#ffffff;'
        "border:1px solid #e2e8f0;border-radius:16px;overflow:hidden;font-family:Inter,system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;color:#0f172a;"
        'box-shadow:0 1px 2px rgba(15,23,42,.04),0 8px 24px rgba(15,23,42,.06);">'
        '<tr><td style="height:4px;line-height:4px;font-size:0;background:#0284c7;">&nbsp;</td></tr>'
        '<tr><td style="background:#e0f2fe;padding:20px 32px;">'
        f'<img src="{logo}" width="36" height="36" alt="" style="vertical-align:middle;border:0;border-radius:8px;margin-right:12px;">'
        '<span style="vertical-align:middle;font-size:17px;font-weight:700;letter-spacing:-0.01em;color:#0f172a;">Plataforma de ferias y eventos</span>'
        '<span style="vertical-align:middle;font-size:13px;color:#475569;"> · Recinto Ferial</span></td></tr>'
        '<tr><td style="padding:30px 32px 14px;font-size:15px;line-height:1.6;color:#334155;">'
        '<h1 style="margin:0 0 12px;font-size:22px;line-height:1.3;font-weight:700;color:#0f172a;">Tu código de verificación</h1>'
        f'<p style="margin:0 0 12px;">Hola {html.escape(name)},</p>'
        f'<p style="margin:0 0 16px;">Tu código para <strong style="color:#0f172a;">{html.escape(purpose)}</strong> es:</p>'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:6px 0 18px;"><tr>'
        '<td align="center" style="padding:22px 16px;background:#f0f9ff;border:1px solid #bae6fd;border-radius:12px;">'
        f'<div style="font-family:{mono};font-size:34px;line-height:1.1;font-weight:700;letter-spacing:10px;padding-left:10px;color:#0369a1;">{html.escape(code)}</div>'
        f'<div style="margin-top:10px;font-size:12px;color:#64748b;">Vence en {minutes} minutos &middot; sirve una sola vez</div></td></tr></table>'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:4px 0 6px;"><tr>'
        '<td style="padding:12px 14px;background:#fff8eb;border-left:3px solid #d97706;border-radius:6px;font-size:13px;line-height:1.55;color:#0f172a;">'
        "&#128274; Si no lo pediste, ignora este correo. Nunca te pediremos este código por teléfono, chat ni otro correo.</td></tr></table>"
        "</td></tr>"
        '<tr><td style="padding:18px 32px 24px;border-top:1px solid #e2e8f0;font-size:12px;line-height:1.6;color:#64748b;">'
        "Correo automático de la Plataforma de ferias y eventos. No respondas a este mensaje."
        "</td></tr></table></td></tr></table></body></html>"
    )


def send_verification_email(email: str, name: str, code: str, purpose: str) -> None:
    settings = get_settings()
    _dev_outbox.append(
        {
            "email": email.strip().lower(),
            "name": name,
            "code": code,
            "purpose": purpose,
        }
    )
    if not settings.brevo_api_key:
        logger.info("Modo local sin BREVO_API_KEY: código enviado a %s (%s)", email, purpose)
        return

    try:
        httpx.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={
                "api-key": settings.brevo_api_key,
                "accept": "application/json",
                "content-type": "application/json",
            },
            json={
                "sender": {
                    "name": settings.brevo_sender_name,
                    "email": settings.brevo_sender_email,
                },
                "to": [{"email": email, "name": name}],
                "subject": f"Plataforma de ferias y eventos · Código de verificación ({purpose})",
                "htmlContent": correo_codigo(
                    name, code, purpose, settings.mfa_email_code_minutes, settings.portal_url
                ),
            },
            timeout=10.0,
        )
    except Exception as exc:
        logger.warning("No se pudo enviar correo por Brevo: %s", exc)
