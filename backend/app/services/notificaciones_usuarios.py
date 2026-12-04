"""Avisos de alta: un destinatario por mensaje, después de confirmar la carga."""
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import make_msgid
from html import escape
from pathlib import Path

from app.core.config import configuracion

logger = logging.getLogger(__name__)
LOGO = Path(__file__).resolve().parents[1] / 'assets' / 'correos' / 'logo_blanco.png'


def _mensaje(usuario_smtp: str, nombre: str, correo: str) -> EmailMessage:
    mensaje = EmailMessage()
    mensaje['Subject'] = 'Tu cuenta fue creada - Dotaciones Toronto'
    mensaje['From'] = usuario_smtp
    mensaje['To'] = correo
    texto = (
        f'Hola, {nombre}:\n\n'
        'Se creó una cuenta para ti en el sistema de Dotaciones Toronto.\n\n'
        'Para crear tu contraseña y acceder:\n'
        '1. Abre el sistema usando la dirección que te facilite el administrador.\n'
        '2. En la pantalla de inicio de sesión, selecciona «¿Olvidaste tu contraseña?».\n'
        '3. Escribe este correo, solicita el código y sigue los pasos para crear tu contraseña.\n'
        '4. Inicia sesión con tu correo y tu nueva contraseña.\n\n'
        'El código de recuperación se envía en un correo aparte. Revisa también spam. '
        'No compartas el código ni tu contraseña. Si no esperabas esta cuenta, contacta al administrador.\n\n'
        'Equipo de Dotaciones Toronto\n'
    )
    mensaje.set_content(texto)
    try:
        logo = LOGO.read_bytes()
    except OSError:
        logo = None
    cid = make_msgid(domain='dotaciones-toronto.local') if logo else None
    imagen = (f'<img src="cid:{cid[1:-1]}" width="60" alt="Logo Dotaciones Toronto" '
              'style="display:block;width:60px;height:auto;border:0;">') if cid else ''
    nombre_seguro = escape(nombre, quote=True)
    html = f'''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f4f6fb;color:#16213a;font-family:Arial,Helvetica,sans-serif;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f6fb;"><tr><td align="center" style="padding:32px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;background:#ffffff;border:1px solid #e8ecf3;border-radius:12px;overflow:hidden;">
<tr><td style="padding:24px 30px;background:#16213a;border-bottom:4px solid #e2b96f;"><table role="presentation"><tr><td style="padding-right:16px;">{imagen}</td><td style="color:#ffffff;font-family:Arial,Helvetica,sans-serif;"><span style="font-size:12px;letter-spacing:2px;color:#e2b96f;font-weight:bold;">DOTACIONES</span><br><strong style="font-size:23px;">TORONTO</strong></td></tr></table></td></tr>
<tr><td style="padding:32px 30px;color:#334155;font-size:15px;line-height:24px;">
<div style="font-size:11px;letter-spacing:1.5px;color:#b45309;font-weight:bold;">BIENVENIDA</div>
<h1 style="font-size:24px;line-height:32px;color:#16213a;margin:10px 0 20px;">Tu cuenta está lista</h1>
<p>Hola, {nombre_seguro}:</p><p>Se creó una cuenta para ti en el sistema de Dotaciones Toronto.</p>
<p><strong>Para crear tu contraseña y acceder:</strong></p>
<ol style="padding-left:22px;line-height:26px;"><li>Abre el sistema usando la dirección que te facilite el administrador.</li><li>En inicio de sesión, selecciona <strong>¿Olvidaste tu contraseña?</strong></li><li>Escribe este correo, solicita el código y sigue los pasos para crear tu contraseña.</li><li>Inicia sesión con tu correo y tu nueva contraseña.</li></ol>
<p style="padding:14px 16px;background:#fff8f3;border-left:4px solid #fa813b;font-size:13px;line-height:21px;">El código de recuperación se envía en otro correo. Revisa también spam. <strong>No compartas el código ni tu contraseña.</strong></p>
<p style="font-size:13px;color:#64748b;">Si no esperabas esta cuenta, contacta al administrador.</p>
</td></tr><tr><td style="padding:20px 30px;background:#f8fafc;border-top:1px solid #e8ecf3;color:#64748b;font-size:12px;line-height:19px;">Dotaciones Toronto<br>Mensaje enviado desde nuestra plataforma.</td></tr>
</table></td></tr></table></body></html>'''
    mensaje.add_alternative(html, subtype='html')
    if logo and cid:
        mensaje.get_payload()[-1].add_related(logo, maintype='image', subtype='png', cid=cid, disposition='inline', filename='logo-dotaciones-toronto.png')
    return mensaje


def notificar(destinatarios: list[dict]) -> list[dict]:
    """Estados SMTP: aceptado no garantiza entrega; desconocido no se reintenta."""
    resultados = []
    usuario = configuracion.contacto_smtp_usuario.strip()
    clave = configuracion.contacto_smtp_password.get_secret_value().replace(' ', '').strip()

    def registrar(restantes, estado):
        resultados.extend({'fila': d['fila'], 'correo': d['correo'], 'estado': estado} for d in restantes)

    if not usuario or not clave:
        registrar(destinatarios, 'no_enviado')
        return resultados
    servidor = None
    try:
        try:
            servidor = smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=15, context=ssl.create_default_context())
            servidor.login(usuario, clave)
        except Exception as error:
            logger.warning('No se pudo iniciar SMTP para avisos de usuarios (%s)', type(error).__name__)
            registrar(destinatarios, 'no_enviado')
            return resultados
        for indice, destino in enumerate(destinatarios):
            try:
                mensaje = _mensaje(usuario, destino['nombre'], destino['correo'])
            except Exception as error:
                logger.warning('No se pudo preparar aviso de usuario (%s)', type(error).__name__)
                registrar([destino], 'no_enviado')
                continue
            try:
                rechazados = servidor.send_message(mensaje, from_addr=usuario, to_addrs=[destino['correo']])
                estado = 'rechazado' if rechazados else 'aceptado'
            except smtplib.SMTPRecipientsRefused:
                estado = 'rechazado'
            except Exception as error:
                # Puede haberse aceptado antes de perderse la conexión: no duplicar automáticamente.
                logger.warning('Resultado SMTP de aviso desconocido (%s)', type(error).__name__)
                registrar([destino], 'desconocido')
                registrar(destinatarios[indice + 1:], 'no_enviado')
                break
            registrar([destino], estado)
    finally:
        if servidor:
            try:
                servidor.quit()
            except Exception:
                try:
                    servidor.close()
                except Exception:
                    pass
    return resultados
