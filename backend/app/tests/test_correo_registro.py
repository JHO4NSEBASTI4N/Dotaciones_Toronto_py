"""Registro público y envío de aviso: SMTP es simulado."""
import smtplib
from email import policy
from email.parser import BytesParser
import pytest
from pydantic import SecretStr
from sqlalchemy import select
from app.core.config import configuracion
from app.models.usuario import Usuario
from app.services import correo_registro

DATOS={'nombre':'Ana Pérez', 'correo':'ana@example.com', 'password':'ClaveSegura1!'}

@pytest.fixture(autouse=True)
def reiniciar_limite():
    with correo_registro._cerrojo: correo_registro._intentos.clear()
    yield
    with correo_registro._cerrojo: correo_registro._intentos.clear()

@pytest.fixture
def smtp(monkeypatch):
    estado={'enviados':[], 'error_inicio':False, 'error_envio':None, 'logins':[]}
    class Servidor:
        def __init__(self, host, port, timeout, context):
            assert (host,port,timeout)==('smtp.gmail.com',465,15)
        def login(self, usuario, clave):
            estado['logins'].append((usuario,clave))
            if estado['error_inicio']: raise smtplib.SMTPAuthenticationError(535,b'privado')
        def send_message(self, mensaje, from_addr, to_addrs):
            if estado['error_envio']: raise estado['error_envio']
            estado['enviados'].append((mensaje,from_addr,to_addrs)); return {}
        def quit(self): pass
        def close(self): pass
    monkeypatch.setattr(configuracion,'contacto_smtp_usuario','empresa@gmail.com')
    monkeypatch.setattr(configuracion,'contacto_smtp_password',SecretStr('abcd efgh'))
    monkeypatch.setattr(correo_registro.smtplib,'SMTP_SSL',Servidor)
    return estado


def test_registro_creado_envia_aviso_individual_con_logo(cliente,sesion,smtp):
    r=cliente.post('/api/v1/auth/registro',json=DATOS)
    assert r.status_code==201 and r.json()['notificacion_registro']=='aceptado'
    assert 'password' not in r.json()
    assert sesion.scalar(select(Usuario).where(Usuario.correo==DATOS['correo'])) is not None
    mensaje, remitente, destinatarios = smtp['enviados'][0]
    assert remitente=='empresa@gmail.com' and destinatarios==[DATOS['correo']]
    mensaje=BytesParser(policy=policy.default).parsebytes(mensaje.as_bytes())
    plano=mensaje.get_body(preferencelist=('plain',)).get_content()
    html=mensaje.get_body(preferencelist=('html',)).get_content()
    assert 'registro' in plano and 'Ana Pérez' in plano and 'exitosamente' in plano
    assert DATOS['password'] not in plano and DATOS['password'] not in html
    assert any(p.get_content_type()=='image/png' for p in mensaje.walk())
    assert 'Tu cuenta fue creada' in html and 'localhost' not in html


def test_duplicado_y_datos_invalidos_no_envian(cliente,smtp):
    assert cliente.post('/api/v1/auth/registro',json=DATOS).status_code==201
    assert cliente.post('/api/v1/auth/registro',json=DATOS).status_code==409
    assert cliente.post('/api/v1/auth/registro',json={**DATOS,'correo':'mal'}).status_code==422
    assert len(smtp['enviados'])==1


def test_sin_smtp_cuenta_guardada(cliente,sesion,monkeypatch):
    monkeypatch.setattr(configuracion,'contacto_smtp_password',SecretStr(''))
    r=cliente.post('/api/v1/auth/registro',json=DATOS)
    assert r.status_code==201 and r.json()['notificacion_registro']=='no_enviado'
    assert sesion.scalar(select(Usuario).where(Usuario.correo==DATOS['correo'])) is not None


def test_fallo_inicio_smtp_no_rompe_registro(cliente,smtp):
    smtp['error_inicio']=True
    r=cliente.post('/api/v1/auth/registro',json=DATOS)
    assert r.status_code==201 and r.json()['notificacion_registro']=='no_enviado' and 'privado' not in r.text


def test_error_en_envio_resultado_desconocido(cliente,smtp):
    smtp['error_envio']=TimeoutError('timeout')
    r=cliente.post('/api/v1/auth/registro',json=DATOS)
    assert r.status_code==201 and r.json()['notificacion_registro']=='desconocido'


def test_rechazo_smtp_no_enviado(cliente,smtp):
    smtp['error_envio']=smtplib.SMTPRecipientsRefused({'ana@example.com':(550,b'no')})
    r=cliente.post('/api/v1/auth/registro',json=DATOS)
    assert r.status_code==201 and r.json()['notificacion_registro']=='no_enviado'


def test_limite_sin_impedir_registro(cliente,smtp,monkeypatch):
    monkeypatch.setattr(correo_registro,'_MAX_AVISOS',0)
    r=cliente.post('/api/v1/auth/registro',json=DATOS)
    assert r.status_code==201 and r.json()['notificacion_registro']=='no_enviado' and not smtp['enviados']


def test_fallo_imprevisto_no_dice_que_fallo_el_registro(cliente,monkeypatch):
    def fallar(*args): raise RuntimeError('detalle secreto')
    monkeypatch.setattr(correo_registro,'enviar',fallar)
    r=cliente.post('/api/v1/auth/registro',json=DATOS)
    assert r.status_code==201 and r.json()['notificacion_registro']=='desconocido' and 'detalle secreto' not in r.text
