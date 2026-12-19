import html
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

logger = logging.getLogger("exponexo.eventos.avisos.telegram")


ICONOS = {
    "cuenta.creada": "👋",
    "cuenta.contrasena_cambiada": "🔐",
    "cuenta.contrasena_restablecida": "🔐",
    "reserva.creada": "🗓️",
    "reserva.vencida": "⌛",
    "reserva.pagada": "✅",
    "pago.aprobado": "🧾",
    "pago.rechazado": "⚠️",
    "pago.reembolsado": "💸",
    "entrada.activada": "🎟️",
    "cita.aceptada": "🤝",
    "ticket.creado": "🎫",
    "ticket.sla_vencido": "🚨",
    "dispositivo.caido": "📡",
}
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


def _fecha_colombia() -> str:
    ahora = datetime.now(timezone(timedelta(hours=-5)))
    hora = ahora.strftime("%I:%M").lstrip("0")
    return f"{ahora.day} {MESES[ahora.month - 1]} {ahora.year}, {hora} {'a. m.' if ahora.hour < 12 else 'p. m.'}"


def telegram_text(title: str, message: str, link: str, event_type: str = "") -> str:
    """Mismo aviso que el correo, con formato de Telegram: marca, ícono del tipo de aviso, título y fecha.

    El enlace va como botón (ver ``boton_portal``); si no es https (modo local) queda como enlace de texto.
    """
    partes = [
        "🏛️ <b>Plataforma de ferias y eventos</b> · <i>Avisos</i>",
        "",
        f"{ICONOS.get(event_type, '🔔')} <b>{html.escape(title)}</b>",
        "",
        html.escape(message),
        "",
        f"<i>{_fecha_colombia()} · hora de Colombia</i>",
    ]
    if not link.startswith("https://"):
        partes.append(f'<a href="{html.escape(link, quote=True)}">Abrir en el portal</a>')
    return "\n".join(partes)


def boton_portal(link: str) -> dict[str, Any] | None:
    """Botón «Abrir en el portal» bajo el mensaje. Telegram solo acepta enlaces https en los botones."""
    if not link.startswith("https://"):
        return None
    return {"inline_keyboard": [[{"text": "Abrir en el portal ↗", "url": link}]]}


def send_telegram_message(
    chat_id: str,
    text: str,
    http_client: httpx.Client | None = None,
    reply_markup: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Envía el aviso al chat que la persona vinculó desde su perfil."""
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not bot_token or not chat_id:
        logger.info("Modo local sin TELEGRAM_BOT_TOKEN o sin chat vinculado: aviso simulado")
        return {"modo": "simulado", "texto": text}

    own_client = http_client is None
    client = http_client or httpx.Client(timeout=10.0)
    try:
        response = client.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
                "link_preview_options": {"is_disabled": True},
                **({"reply_markup": reply_markup} if reply_markup else {}),
            },
        )
        response.raise_for_status()
        return response.json()
    finally:
        if own_client:
            client.close()
