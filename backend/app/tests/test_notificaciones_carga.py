"""Pruebas de avisos de alta con SMTP simulado; no hay envíos reales."""
import smtplib
from email import policy
from email.parser import BytesParser
from pydantic import SecretStr
from sqlalchemy import select
from app.core.config import configuracion
from app.models.usuario import Usuario
from app.services import notificaciones_usuarios as avisos
from app.tests.test_carga_masiva import acceso, xlsx, enviar

FILAS = [['Ana Prueba', 'ana@ejemplo.com', None, None, None, 2], ['Luis Prueba', 'luis@ejemplo.com', None, None, None, 2]]

def configurar(monkeypatch):
    monkeypatch.setattr(configuracion, 'contacto_smtp_usuario', 'empresa@gmail.com')
    monkeypatch.setattr(configuracion, 'contacto_smtp_password', SecretStr('abcd efgh'))
    estado = {'enviados': [], 'fallo': None, 'rechazo': None, 'login': []}
    class SMTP:
        def __init__(self, host, puerto, timeout, context): assert (host, puerto, timeout) == ('smtp.gmail.com', 465, 15)
        def login(self, usuario, clave): estado['login'].append((usuario, clave))
        def send_message(self, mensaje, from_addr, to_addrs):
            assert from_addr == 'empresa@gmail.com' and len(to_addrs) == 1
            if to_addrs[0] == estado['fallo']: raise TimeoutError('timeout')
            if to_addrs[0] == estado['rechazo']: raise smtplib.SMTPRecipientsRefused({to_addrs[0]: (550, b'no')})
            estado['enviados'].append((mensaje, to_addrs)); return {}
        def quit(self): pass
        def close(self): pass
    monkeypatch.setattr(avisos.smtplib, 'SMTP_SSL', SMTP)
    return estado

def test_validacion_no_notifica_y_confirmacion_envia_individual(cliente, sesion, monkeypatch):
    smtp = configurar(monkeypatch); h = acceso(cliente, sesion); archivo = xlsx(cliente, h, 'usuarios', FILAS)
    r = enviar(cliente, h, 'usuarios', archivo)
    assert r.json()['guardados'] == 0 and smtp['enviados'] == [] and not smtp['login']
    r = enviar(cliente, h, 'usuarios', archivo, True)
    assert r.status_code == 200 and r.json()['guardados'] == 2
    assert [n['estado'] for n in r.json()['notificaciones']] == ['aceptado', 'aceptado']
    assert [x[1] for x in smtp['enviados']] == [['ana@ejemplo.com'], ['luis@ejemplo.com']]
    for msg, destinatarios in smtp['enviados']:
        assert not msg.get('Cc') and not msg.get('Bcc')
        msg = BytesParser(policy=policy.default).parsebytes(msg.as_bytes())
        texto = msg.get_body(preferencelist=('plain',)).get_content()
        html = msg.get_body(preferencelist=('html',)).get_content()
        assert 'Olvidaste tu contraseña' in texto and 'código' in texto
        assert 'localhost' not in texto and 'http://' not in texto and 'https://' not in texto
        assert 'Tu cuenta está lista' in html
        assert any(p.get_content_type() == 'image/png' for p in msg.walk())
        assert sesion.scalar(select(Usuario).where(Usuario.correo == destinatarios[0])) is not None

def test_error_validacion_no_envia_ni_crea(cliente, sesion, monkeypatch):
    smtp = configurar(monkeypatch); h = acceso(cliente, sesion)
    filas = [FILAS[0], ['Otra', 'ana@ejemplo.com', None, None, None, 2]]
    r = enviar(cliente, h, 'usuarios', xlsx(cliente, h, 'usuarios', filas), True).json()
    assert r['guardados'] == 0 and r['errores'] and not smtp['enviados']
    assert sesion.scalar(select(Usuario).where(Usuario.correo == 'ana@ejemplo.com')) is None

def test_sin_smtp_usuarios_creados_y_no_enviados(cliente, sesion, monkeypatch):
    monkeypatch.setattr(configuracion, 'contacto_smtp_password', SecretStr('')); h = acceso(cliente, sesion)
    r = enviar(cliente, h, 'usuarios', xlsx(cliente, h, 'usuarios', FILAS), True).json()
    assert r['guardados'] == 2 and [n['estado'] for n in r['notificaciones']] == ['no_enviado'] * 2
    assert sesion.scalar(select(Usuario).where(Usuario.correo == 'ana@ejemplo.com')) is not None

def test_rechazo_no_impide_los_demas(cliente, sesion, monkeypatch):
    smtp = configurar(monkeypatch); smtp['rechazo'] = 'ana@ejemplo.com'; h = acceso(cliente, sesion)
    r = enviar(cliente, h, 'usuarios', xlsx(cliente, h, 'usuarios', FILAS), True).json()
    assert r['guardados'] == 2 and [n['estado'] for n in r['notificaciones']] == ['rechazado', 'aceptado']
    assert [x[1] for x in smtp['enviados']] == [['luis@ejemplo.com']]

def test_desconexion_es_incierta_y_no_reintenta(cliente, sesion, monkeypatch):
    smtp = configurar(monkeypatch); smtp['fallo'] = 'ana@ejemplo.com'; h = acceso(cliente, sesion)
    r = enviar(cliente, h, 'usuarios', xlsx(cliente, h, 'usuarios', FILAS), True).json()
    assert r['guardados'] == 2 and [n['estado'] for n in r['notificaciones']] == ['desconocido', 'no_enviado']
    assert smtp['enviados'] == []

def test_nombre_html_escapado():
    msg = avisos._mensaje('empresa@gmail.com', '<script>alert(1)</script>', 'a@ejemplo.com')
    html = msg.get_body(preferencelist=('html',)).get_content()
    assert '<script>' not in html and '&lt;script&gt;' in html

def test_sin_logo_se_puede_enviar(monkeypatch, tmp_path):
    monkeypatch.setattr(avisos, 'LOGO', tmp_path / 'ausente.png')
    msg = avisos._mensaje('empresa@gmail.com', 'Ana', 'a@ejemplo.com')
    assert 'TORONTO' in msg.get_body(preferencelist=('html',)).get_content()

def test_fallo_inicio_smtp_mantiene_usuarios(cliente, sesion, monkeypatch):
    configurar(monkeypatch)
    def fallar(*args, **kwargs): raise smtplib.SMTPAuthenticationError(535, b'credencial privada')
    monkeypatch.setattr(avisos.smtplib, 'SMTP_SSL', fallar)
    h = acceso(cliente, sesion)
    r = enviar(cliente, h, 'usuarios', xlsx(cliente, h, 'usuarios', FILAS), True)
    assert r.status_code == 200 and r.json()['guardados'] == 2
    assert [n['estado'] for n in r.json()['notificaciones']] == ['no_enviado', 'no_enviado']
    assert 'credencial privada' not in r.text


def test_resultado_desconocido_no_borra_exitos_previos(cliente, sesion, monkeypatch):
    smtp = configurar(monkeypatch); smtp['fallo'] = 'luis@ejemplo.com'; h = acceso(cliente, sesion)
    r = enviar(cliente, h, 'usuarios', xlsx(cliente, h, 'usuarios', FILAS), True).json()
    assert r['guardados'] == 2 and [n['estado'] for n in r['notificaciones']] == ['aceptado', 'desconocido']
    assert [x[1] for x in smtp['enviados']] == [['ana@ejemplo.com']]
