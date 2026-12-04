"""Correo informativo posterior al registro público, con límites básicos de abuso."""
from collections import OrderedDict, deque
from email.message import EmailMessage
import logging
import smtplib
import ssl
from threading import Lock
from time import monotonic

from app.core.config import configuracion
from app.services.diseno_correos import registro_exitoso

logger = logging.getLogger(__name__)
# Protección por proceso, sin confiar en X-Forwarded-For de los clientes.
# En producción con múltiples workers se debe complementar con proxy/WAF.
_MAX_AVISOS = 10
_VENTANA_SEGUNDOS = 600
_MAX_IPS = 10000
_intentos: OrderedDict[str, deque[float]] = OrderedDict()
_cerrojo = Lock()


def _permitir(ip: str) -> bool:
    ahora = monotonic()
    with _cerrojo:
        if ip not in _intentos and len(_intentos) >= _MAX_IPS:
            _intentos.popitem(last=False)
        historial = _intentos.setdefault(ip, deque())
        _intentos.move_to_end(ip)
        while historial and ahora - historial[0] >= _VENTANA_SEGUNDOS:
            historial.popleft()
        if len(historial) >= _MAX_AVISOS:
            return False
        historial.append(ahora)
        return True


def enviar(nombre: str, correo: str, ip: str) -> str:
    """Aceptado es recepción SMTP, no prueba de entrega. No reintenta automáticamente."""
    usuario = configuracion.contacto_smtp_usuario.strip()
    clave = configuracion.contacto_smtp_password.get_secret_value().replace(' ', '').strip()
    if not usuario or not clave or not _permitir(ip):
        return 'no_enviado'
    try:
        mensaje = EmailMessage()
        mensaje['Subject'] = 'Registro exitoso - Dotaciones Toronto'
        mensaje['From'] = usuario
        mensaje['To'] = correo
        registro_exitoso(mensaje, nombre)
    except Exception as error:
        logger.warning('No se pudo preparar correo de registro (%s)', type(error).__name__)
        return 'no_enviado'
    servidor = None
    try:
        try:
            servidor = smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=15, context=ssl.create_default_context())
            servidor.login(usuario, clave)
        except Exception as error:
            logger.warning('No se pudo iniciar SMTP para correo de registro (%s)', type(error).__name__)
            return 'no_enviado'
        try:
            rechazados = servidor.send_message(mensaje, from_addr=usuario, to_addrs=[correo])
            return 'no_enviado' if rechazados else 'aceptado'
        except (smtplib.SMTPRecipientsRefused, smtplib.SMTPDataError) as error:
            logger.warning('Correo de registro rechazado por SMTP (%s)', type(error).__name__)
            return 'no_enviado'
        except Exception as error:
            # Ante una desconexión no sabemos si Gmail llegó a aceptarlo.
            logger.warning('Resultado desconocido del correo de registro (%s)', type(error).__name__)
            return 'desconocido'
    finally:
        if servidor is not None:
            try:
                servidor.quit()
            except Exception:
                try:
                    servidor.close()
                except Exception:
                    pass
