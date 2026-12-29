"""
Servicio de emails con Resend
API: https://resend.com/docs/api-reference/emails/send-email
"""
import html
import os
import requests
from flask import current_app

RESEND_API_URL = "https://api.resend.com/emails"

# Paleta del portafolio (PALETA-UI.md)
CANVAS = "#ecebe5"
SURFACE = "#fffefa"
RAIL = "#20251f"
GRAPHITE = "#4d554a"
INK_SOFT = "#4d554a"
INK_MUTED = "#636a5f"
LINE = "#d1d0ca"
DANGER = "#a6362c"
WARNING = "#8a5a12"
WARNING_SOFT = "#f2e7d2"

DEFAULT_PORTFOLIO_URL = "https://carlosjsanchez.vercel.app"


def send_verification_email(email: str, name: str, code: str) -> bool:
    """
    Envía email de verificación usando Resend API.

    El fallo 403 de Resend no es del envío en sí: ocurre cuando
    `RESEND_SENDER_EMAIL` usa `onboarding@resend.dev` (modo test) y el
    destinatario no es el dueño de la cuenta. Para destinatarios reales hay que
    verificar un dominio en Resend y usar un remitente de ese dominio.
    """
    try:
        api_key = os.getenv("RESEND_API_KEY")
        if not api_key:
            current_app.logger.error("RESEND_API_KEY no configurada")
            raise Exception("Configuración de email incompleta")

        sender_email = os.getenv("RESEND_SENDER_EMAIL", "onboarding@resend.dev")
        sender_name = os.getenv("RESEND_SENDER_NAME", "Carlos Sánchez")
        portfolio_url = os.getenv("PORTFOLIO_URL", DEFAULT_PORTFOLIO_URL).rstrip("/")

        # Escapar valores inyectados en el HTML.
        safe_name = html.escape(name or "visitante")
        safe_code = html.escape(code)
        safe_url = html.escape(portfolio_url)

        html_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    body {{
      margin: 0;
      padding: 24px;
      background: {CANVAS};
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      line-height: 1.6;
      color: {RAIL};
    }}
    .container {{
      max-width: 560px;
      margin: 0 auto;
      background: {SURFACE};
      border: 1px solid {LINE};
      border-radius: 14px;
      overflow: hidden;
    }}
    .header {{
      background: {RAIL};
      padding: 32px 32px 28px;
      color: {CANVAS};
    }}
    .kicker {{
      margin: 0 0 8px;
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.18em;
      text-transform: uppercase;
      color: {INK_MUTED};
    }}
    .brand {{
      margin: 0;
      font-family: Poppins, Inter, -apple-system, BlinkMacSystemFont, sans-serif;
      font-size: 24px;
      font-weight: 600;
      letter-spacing: -0.02em;
      color: {CANVAS};
    }}
    .role {{
      margin: 4px 0 0;
      font-size: 14px;
      color: #b9c0b2;
    }}
    .content {{
      padding: 32px;
    }}
    .greeting {{
      margin: 0 0 12px;
      font-family: Poppins, Inter, -apple-system, BlinkMacSystemFont, sans-serif;
      font-size: 20px;
      font-weight: 600;
      letter-spacing: -0.01em;
      color: {RAIL};
    }}
    .message {{
      margin: 0 0 24px;
      font-size: 15px;
      color: {INK_SOFT};
    }}
    .code-panel {{
      background: {RAIL};
      border-radius: 10px;
      padding: 24px 20px;
      text-align: center;
      margin: 0 0 20px;
    }}
    .code-label {{
      margin: 0 0 10px;
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.16em;
      text-transform: uppercase;
      color: #b9c0b2;
    }}
    .code {{
      display: block;
      font-family: Poppins, Inter, -apple-system, BlinkMacSystemFont, sans-serif;
      font-size: 40px;
      font-weight: 700;
      letter-spacing: 10px;
      color: {CANVAS};
    }}
    .expiration {{
      background: {WARNING_SOFT};
      border-left: 3px solid {WARNING};
      border-radius: 6px;
      padding: 14px 16px;
      margin: 0 0 24px;
    }}
    .expiration p {{
      margin: 0;
      font-size: 14px;
      color: #5c3d0b;
    }}
    .benefits {{
      border-top: 1px solid {LINE};
      padding-top: 20px;
      margin: 0 0 24px;
    }}
    .benefits h2 {{
      margin: 0 0 12px;
      font-size: 15px;
      font-weight: 600;
      color: {RAIL};
    }}
    .benefits ul {{
      list-style: none;
      margin: 0;
      padding: 0;
    }}
    .benefits li {{
      position: relative;
      padding: 6px 0 6px 18px;
      font-size: 14px;
      color: {INK_SOFT};
    }}
    .benefits li::before {{
      content: "";
      position: absolute;
      left: 0;
      top: 13px;
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: {GRAPHITE};
    }}
    .button {{
      display: inline-block;
      background: {GRAPHITE};
      color: {CANVAS};
      text-decoration: none;
      padding: 13px 28px;
      border-radius: 10px;
      font-weight: 600;
      font-size: 15px;
    }}
    .footer {{
      padding: 20px 32px;
      border-top: 1px solid {LINE};
      text-align: center;
    }}
    .footer p {{
      margin: 4px 0;
      font-size: 12px;
      color: {INK_MUTED};
    }}
    @media (max-width: 480px) {{
      body {{ padding: 12px; }}
      .header, .content, .footer {{ padding-left: 20px; padding-right: 20px; }}
      .code {{ font-size: 32px; letter-spacing: 6px; }}
    }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <p class="kicker">Portafolio · 2026</p>
      <h1 class="brand">Carlos Sánchez</h1>
      <p class="role">Desarrollador Full Stack</p>
    </div>

    <div class="content">
      <p class="greeting">Hola {safe_name}</p>
      <p class="message">Gracias por tu interés en contactarme. Usa este código para verificar tu email:</p>

      <div class="code-panel">
        <p class="code-label">Código de verificación</p>
        <span class="code">{safe_code}</span>
      </div>

      <div class="expiration">
        <p><strong>Este código expira en 10 minutos.</strong></p>
      </div>

      <div class="benefits">
        <h2>Con tu email verificado verás:</h2>
        <ul>
          <li>Mi número de teléfono directo</li>
          <li>WhatsApp para contacto rápido</li>
          <li>Horarios de disponibilidad</li>
          <li>Descarga del CV completo</li>
        </ul>
      </div>

      <div style="text-align: center;">
        <a href="{safe_url}/contact" class="button">Volver al portafolio</a>
      </div>
    </div>

    <div class="footer">
      <p>Si no solicitaste este código, puedes ignorar este email.</p>
      <p>© 2026 Carlos Sánchez · Desarrollador Full Stack</p>
    </div>
  </div>
</body>
</html>"""

        text_content = f"""Hola {name or "visitante"},

Gracias por tu interés en contactarme. Usa este código para verificar tu email:

{code}

Este código expira en 10 minutos.

Con tu email verificado verás:
- Mi número de teléfono directo
- WhatsApp para contacto rápido
- Horarios de disponibilidad
- Descarga del CV completo

Si no solicitaste este código, puedes ignorar este email.

Carlos Sánchez
Desarrollador Full Stack
{portfolio_url}/contact"""

        payload = {
            "from": f"{sender_name} <{sender_email}>",
            "to": [email],
            "subject": "Código de verificación · Carlos Sánchez",
            "html": html_content,
            "text": text_content,
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        current_app.logger.info("Enviando email vía Resend a %s", email)

        response = requests.post(
            RESEND_API_URL,
            json=payload,
            headers=headers,
            timeout=30,
        )

        if response.status_code in (200, 201):
            result = response.json()
            current_app.logger.info(
                "Email enviado vía Resend a %s: %s",
                email,
                result.get("id", "sin ID"),
            )
            return True

        if response.status_code == 403:
            error_msg = (
                "Resend 403: remitente no verificado o modo test. "
                "Verifica un dominio en Resend y configura RESEND_SENDER_EMAIL "
                "con una dirección de ese dominio."
            )
        else:
            error_msg = f"Resend API error {response.status_code}: {response.text}"

        current_app.logger.error("Error enviando email a %s: %s", email, error_msg)
        raise Exception(error_msg)

    except requests.exceptions.Timeout:
        error_msg = "Timeout conectando con Resend API"
        current_app.logger.error("Timeout enviando email a %s", email)
        raise Exception(error_msg)

    except requests.exceptions.ConnectionError:
        error_msg = "Error de conexión con Resend API"
        current_app.logger.error("Error de conexión enviando email a %s", email)
        raise Exception(error_msg)

    except Exception as exc:
        current_app.logger.error("Error enviando email a %s: %s", email, exc)
        raise
