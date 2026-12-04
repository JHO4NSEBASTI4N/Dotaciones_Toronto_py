"""Plantillas HTML para los correos, con texto alternativo y logo incorporado."""
from email.message import EmailMessage
from email.utils import make_msgid
from html import escape
from pathlib import Path

LOGO = Path(__file__).resolve().parents[1] / 'assets' / 'correos' / 'logo_blanco.png'


def _texto(valor: str) -> str:
    """Los textos del usuario nunca se interpretan como HTML."""
    return escape(str(valor), quote=True).replace('\r\n', '\n').replace('\r', '\n').replace('\n', '<br>')


def _montar(mensaje: EmailMessage, texto: str, etiqueta: str, titulo: str, cuerpo: str) -> None:
    # El texto original se conserva para lectores sin HTML y para la bandeja IMAP.
    mensaje.set_content(texto)
    try:
        logo = LOGO.read_bytes()
    except OSError:
        logo = None  # Un archivo ausente no debe impedir el envío del correo.
    cid = make_msgid(domain='dotaciones-toronto.local') if logo else None
    imagen = (f'<img src="cid:{cid[1:-1]}" width="62" alt="Logo Dotaciones Toronto" '
              'style="display:block;width:62px;height:auto;border:0;">') if cid else ''
    html = f'''<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background-color:#f4f6fb;font-family:Arial,Helvetica,sans-serif;color:#16213a;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#f4f6fb;"><tr><td align="center" style="padding:32px 12px;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width:600px;background-color:#ffffff;border:1px solid #e8ecf3;border-radius:12px;overflow:hidden;">
<tr><td style="background-color:#16213a;padding:24px 30px;border-bottom:4px solid #e2b96f;">
<table role="presentation" cellspacing="0" cellpadding="0" border="0"><tr>
<td valign="middle" style="padding-right:16px;">{imagen}</td>
<td valign="middle" style="font-family:Arial,Helvetica,sans-serif;color:#ffffff;"><div style="font-size:12px;letter-spacing:2px;color:#e2b96f;font-weight:bold;">DOTACIONES</div><div style="font-size:23px;line-height:30px;font-weight:bold;">TORONTO</div></td>
</tr></table></td></tr>
<tr><td style="padding:32px 30px 30px;">
<div style="font-size:11px;letter-spacing:1.5px;font-weight:bold;color:#b45309;text-transform:uppercase;">{escape(etiqueta)}</div>
<h1 style="font-size:24px;line-height:32px;margin:10px 0 20px;color:#16213a;">{escape(titulo)}</h1>
{cuerpo}
</td></tr>
<tr><td style="padding:20px 30px;background-color:#f8fafc;border-top:1px solid #e8ecf3;color:#64748b;font-size:12px;line-height:19px;">Dotaciones Toronto<br>Mensaje enviado desde nuestra plataforma.</td></tr>
</table></td></tr></table></body></html>'''
    mensaje.add_alternative(html, subtype='html')
    if logo and cid:
        mensaje.get_payload()[-1].add_related(logo, maintype='image', subtype='png', cid=cid, disposition='inline', filename='logo-dotaciones-toronto.png')


def contacto(mensaje: EmailMessage, nombre: str, correo: str, texto: str) -> None:
    plano = f'Nombre: {nombre}\nCorreo: {correo}\n\nMensaje:\n{texto}\n'
    cuerpo = f'''<p style="margin:0 0 20px;font-size:15px;line-height:24px;color:#4a5568;">Recibiste una nueva consulta desde el formulario de contacto.</p>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="border:1px solid #e8ecf3;background-color:#f8fafc;border-radius:8px;"><tr><td style="padding:18px 20px;font-size:14px;line-height:23px;overflow-wrap:anywhere;">
<span style="color:#64748b;">Nombre</span><br><strong style="color:#16213a;">{_texto(nombre)}</strong><br><br>
<span style="color:#64748b;">Correo</span><br><strong style="color:#16213a;">{_texto(correo)}</strong></td></tr></table>
<p style="margin:24px 0 8px;font-size:13px;font-weight:bold;color:#16213a;">MENSAJE</p>
<div style="padding:18px 20px;border-left:4px solid #fa813b;background-color:#fff8f3;color:#334155;font-size:15px;line-height:24px;overflow-wrap:anywhere;">{_texto(texto)}</div>
<p style="margin:22px 0 0;font-size:13px;line-height:21px;color:#64748b;">Responde a este correo para contactar al remitente.</p>'''
    _montar(mensaje, plano, 'Formulario de contacto', 'Nueva consulta', cuerpo)


def respuesta(mensaje: EmailMessage, texto: str) -> None:
    cuerpo = f'''<div style="font-size:15px;line-height:25px;color:#334155;overflow-wrap:anywhere;">{_texto(texto)}</div>
<div style="margin-top:28px;padding-top:18px;border-top:1px solid #e8ecf3;font-size:13px;color:#64748b;">Equipo de Dotaciones Toronto</div>'''
    _montar(mensaje, texto, 'Atención al cliente', 'Tenemos una respuesta para ti', cuerpo)


def recuperacion(mensaje: EmailMessage, codigo: str) -> None:
    plano = f'Tu código de recuperación es: {codigo}\n\nCaduca en 10 minutos y solo se puede usar una vez. Si no solicitaste el cambio, ignora este correo. No compartas este código.\n'
    cuerpo = f'''<p style="margin:0 0 20px;font-size:15px;line-height:24px;color:#4a5568;">Usa este código para continuar con la recuperación de tu contraseña:</p>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0"><tr><td align="center" style="padding:22px;background-color:#f4f6fb;border:1px solid #e8ecf3;border-radius:8px;">
<span style="font-size:30px;line-height:38px;letter-spacing:6px;font-weight:bold;color:#16213a;">{_texto(codigo)}</span></td></tr></table>
<p style="margin:20px 0 0;font-size:14px;line-height:23px;color:#334155;">Caduca en <strong>10 minutos</strong> y solo se puede usar una vez.</p>
<p style="margin:16px 0 0;padding:14px 16px;border-left:4px solid #fa813b;background-color:#fff8f3;font-size:13px;line-height:21px;color:#4a5568;">Si no solicitaste el cambio, ignora este correo. <strong>No compartas este código.</strong></p>'''
    _montar(mensaje, plano, 'Seguridad de tu cuenta', 'Recupera tu contraseña', cuerpo)


def registro_exitoso(mensaje: EmailMessage, nombre: str) -> None:
    """Aviso informativo: no contiene contraseña, enlace ni código de acceso."""
    plano = (
        f'Hola, {nombre}:\n\n'
        'Tu registro en Dotaciones Toronto se realizó exitosamente.\n'
        'Ya puedes iniciar sesión con el correo y la contraseña que elegiste.\n\n'
        'Si no realizaste este registro, comunícate con el administrador. '
        'Nunca compartas tu contraseña ni tus códigos de seguridad.\n\n'
        'Equipo de Dotaciones Toronto\n'
    )
    cuerpo = f'''<p style="margin:0 0 16px;font-size:15px;line-height:24px;color:#334155;">Hola, <strong>{_texto(nombre)}</strong>:</p>
<p style="margin:0 0 18px;font-size:15px;line-height:24px;color:#4a5568;">Tu registro en <strong>Dotaciones Toronto</strong> se realizó exitosamente.</p>
<div style="padding:18px 20px;border-left:4px solid #e2b96f;background-color:#f4f6fb;color:#16213a;font-size:15px;line-height:24px;">Ya puedes iniciar sesión con el correo y la contraseña que elegiste.</div>
<p style="margin:22px 0 0;font-size:13px;line-height:21px;color:#64748b;">Si no realizaste este registro, comunícate con el administrador. Nunca compartas tu contraseña ni tus códigos de seguridad.</p>'''
    _montar(mensaje, plano, 'Bienvenida', 'Tu cuenta fue creada', cuerpo)
