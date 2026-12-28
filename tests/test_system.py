from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import pytest
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models import *
from app.seed import seed_demo
from conftest import post,login

PAYLOADS={
 'aeronaves':dict(matricula='ZP-TST',tipo_id='1',estado='Operativa'),
 'tipos':dict(fabricante='Test',modelo='Jet',capacidad='8'),
 'pilotos':dict(nombre='Piloto Prueba',licencia='TEST-999',nacionalidad='Paraguaya',email='prueba@example.com',estado='Disponible'),
 'aeropuertos':dict(icao='EGLL',nombre='Heathrow',ciudad='Londres',pais='Reino Unido'),
 'clientes':dict(nombre='Cliente Prueba',email='prueba@example.com',telefono='+595 21 555 222',direccion='Asunción'),
 'usuarios':dict(nombre='Usuario Prueba',username='prueba',email='prueba@example.com',rol_id='2',activo='Activo',password='Prueba12345!')}
MODELS={'aeronaves':Aeronave,'tipos':TipoAeronave,'pilotos':Piloto,'aeropuertos':Aeropuerto,'clientes':Cliente,'usuarios':Usuario}

def flight(**changes):
    values=dict(numero='TEST900',aeronave_id='1',piloto_id='1',cliente_id='1',origen_id='1',destino_id='2',
                salida='2027-01-01T10:00',llegada='2027-01-01T18:00',estado='Programado',observaciones='Prueba')
    values.update(changes)
    return values

def flight_id(app):
    with app.app_context():
        return db.session.scalar(db.select(Vuelo.id).where(Vuelo.numero=='TEST900'))

@pytest.mark.parametrize('path',['/','/aeronaves','/vuelos','/usuarios','/pilotos/nuevo','/clientes/1','/mi-clave'])
def test_private(client,path):
    assert client.get(path).status_code == 302


def test_login_logout(client):
    assert 'incorrectos' in login(client,password='wrong').text
    assert 'Centro de operaciones' in login(client).text
    assert post(client,'/logout').status_code == 200
    assert client.get('/').status_code == 302


def test_csrf(client):
    assert client.post('/login',data={'username':'admin','password':'DemoAero2026!'}).status_code == 400

@pytest.mark.parametrize('module',list(MODELS)+['roles','vuelos'])
def test_pages(admin,module):
    for path in [f'/{module}',f'/{module}/1',f'/{module}/1/editar']:
        assert admin.get(path).status_code == 200,path
    if module!='roles':assert admin.get(f'/{module}/nuevo').status_code == 200

@pytest.mark.parametrize('module',list(MODELS))
def test_crud(app,admin,module):
    model=MODELS[module];values=PAYLOADS[module].copy()
    result=post(admin,f'/{module}/nuevo',values)
    assert 'guardado correctamente' in result.text,result.text
    with app.app_context():
        obj=db.session.scalar(db.select(model).order_by(model.id.desc()))
        oid=obj.id
        count=db.session.scalar(db.select(db.func.count()).select_from(model))
    if 'nombre' in values:values['nombre']='Nombre actualizado'
    elif 'matricula' in values:values['matricula']='ZP-NEW'
    else:values['modelo']='Jet actualizado'
    if module=='usuarios':values['password']=''
    assert 'guardado correctamente' in post(admin,f'/{module}/{oid}/editar',values).text
    assert 'eliminado correctamente' in post(admin,f'/{module}/{oid}/eliminar').text
    with app.app_context():
        assert db.session.get(model,oid) is None
        assert db.session.scalar(db.select(db.func.count()).select_from(model))==count-1


def test_roles(admin):
    assert 'guardado correctamente' in post(admin,'/roles/2/editar',dict(nombre='Operaciones',descripcion='Gestión operativa')).text
    assert admin.get('/roles/nuevo').status_code==403
    assert post(admin,'/roles/1/eliminar').status_code==403

@pytest.mark.parametrize('role,password',[('operador','DemoOpera2026!'),('consulta','DemoConsulta2026!')])
def test_permissions(client,role,password):
    login(client,role,password)
    assert client.get('/vuelos').status_code==200
    assert client.get('/usuarios').status_code==403
    assert post(client,'/usuarios/nuevo',PAYLOADS['usuarios']).status_code==403
    assert client.get('/aeronaves/nuevo').status_code==(200 if role=='operador' else 403)
    if role=='consulta':assert post(client,'/aeronaves/1/eliminar').status_code==403


def test_unique_reference_and_delete(admin):
    assert 'duplicado' in post(admin,'/aeronaves/nuevo',dict(matricula='ZP-AC1',tipo_id='1',estado='Operativa')).text
    assert 'no existe' in post(admin,'/aeronaves/nuevo',dict(matricula='ZP-NEW',tipo_id='99999',estado='Operativa')).text
    assert 'tiene relaciones' in post(admin,'/aeronaves/1/eliminar').text
    assert 'tiene relaciones' in post(admin,'/pilotos/1/eliminar').text
    assert 'tiene relaciones' in post(admin,'/clientes/1/eliminar').text
    assert 'tiene relaciones' in post(admin,'/aeropuertos/1/eliminar').text


def test_admin_guard(admin):
    assert 'propia cuenta' in post(admin,'/usuarios/1/eliminar').text
    data=dict(nombre='Admin',username='admin',email='admin@aerocontrol.example',rol_id='2',activo='Activo',password='')
    assert 'administrador activo' in post(admin,'/usuarios/1/editar',data).text


def test_password_and_inactive(app,admin):
    assert 'actualizada' in post(admin,'/mi-clave',dict(actual='DemoAero2026!',nueva='NuevaClave123!',confirmacion='NuevaClave123!')).text
    post(admin,'/logout')
    assert 'incorrectos' in login(admin,password='DemoAero2026!').text
    assert 'Centro de operaciones' in login(admin,password='NuevaClave123!').text
    with app.app_context():
        u=db.session.get(Usuario,1);u.activo=False;db.session.commit()
    assert admin.get('/').status_code==302

@pytest.mark.parametrize('change,message',[
 ({'origen_id':'1','destino_id':'1'},'diferentes'),
 ({'llegada':'2027-01-01T09:00'},'posterior'),
 ({'piloto_id':'99999'},'no existe'),
 ({'salida':'not-a-date'},'inválida'),
 ({'estado':'Finalizado'},'comenzar'),
 ({'estado':'INVALID'},'inválida'),
 ({'numero':''},'Complete')])
def test_flight_invalid(admin,change,message):
    assert message in post(admin,'/vuelos/nuevo',flight(**change)).text


def test_flight_workflow(app,admin):
    assert 'guardado correctamente' in post(admin,'/vuelos/nuevo',flight()).text
    oid=flight_id(app)
    assert oid
    assert 'Transición inválida' in post(admin,f'/vuelos/{oid}/editar',flight(estado='Finalizado',version='1')).text
    assert 'guardado correctamente' in post(admin,f'/vuelos/{oid}/editar',flight(estado='En curso',version='1')).text
    assert 'solo permite' in post(admin,f'/vuelos/{oid}/editar',flight(estado='En curso',aeronave_id='2',version='2')).text
    assert 'guardado correctamente' in post(admin,f'/vuelos/{oid}/editar',flight(estado='Finalizado',version='2')).text
    assert 'historial' in post(admin,f'/vuelos/{oid}/editar',flight(estado='Programado',version='3')).text
    assert post(admin,f'/vuelos/{oid}/eliminar').status_code==403


def test_cancel_and_version(app,admin):
    post(admin,'/vuelos/nuevo',flight())
    oid=flight_id(app)
    assert 'otra sesión' in post(admin,f'/vuelos/{oid}/editar',flight(version='0')).text
    assert 'guardado correctamente' in post(admin,f'/vuelos/{oid}/editar',flight(estado='Cancelado',version='1')).text
    assert 'guardado correctamente' in post(admin,'/vuelos/nuevo',flight(numero='TEST901')).text

@pytest.mark.parametrize('change',[dict(aeronave_id='1',piloto_id='2'),dict(aeronave_id='2',piloto_id='1')])
def test_conflict(admin,change):
    post(admin,'/vuelos/nuevo',flight())
    assert 'Conflicto' in post(admin,'/vuelos/nuevo',flight(numero='TEST901',**change)).text
    assert 'guardado correctamente' in post(admin,'/vuelos/nuevo',flight(numero='TEST902',salida='2027-01-01T18:00',llegada='2027-01-01T20:00',**change)).text


def test_resource_availability(admin):
    assert 'vuelos activos' in post(admin,'/aeronaves/1/editar',dict(matricula='ZP-AC1',tipo_id='1',estado='Mantenimiento')).text
    assert 'guardado correctamente' in post(admin,'/aeronaves/5/editar',dict(matricula='ZP-AC5',tipo_id='5',estado='Mantenimiento')).text
    assert 'no está operativa' in post(admin,'/vuelos/nuevo',flight(aeronave_id='5')).text
    values=dict(nombre='Piloto 5',licencia='DEMO-PY-005',nacionalidad='Paraguaya',email='piloto5@aerocontrol.example',estado='No disponible')
    assert 'guardado correctamente' in post(admin,'/pilotos/5/editar',values).text
    assert 'no está disponible' in post(admin,'/vuelos/nuevo',flight(piloto_id='5')).text


def test_database_constraints(app):
    with app.app_context():
        v=db.session.get(Vuelo,1)
        v.destino_id=v.origen_id
        with pytest.raises(IntegrityError):db.session.commit()
        db.session.rollback()
        v=db.session.get(Vuelo,1);v.piloto_id=99999
        with pytest.raises(IntegrityError):db.session.commit()
        db.session.rollback()
        a=db.session.get(Aeropuerto,1);a.icao='1234'
        with pytest.raises(IntegrityError):db.session.commit()
        db.session.rollback()


def test_search_dashboard_and_hash(app,admin):
    assert 'ZP-AC1' in admin.get('/aeronaves?q=G650').text
    assert 'ZP-AC1' not in admin.get('/aeronaves?q=Global').text
    assert 'SGAS' in admin.get('/aeropuertos?q=SGAS').text
    assert 'No se encontraron' in admin.get('/clientes?q=zzzz').text
    assert admin.get('/clientes?q=%25').status_code==200
    assert 'AC101' in admin.get('/vuelos?estado=Programado').text
    page=admin.get('/').text
    assert 'stat-value">6<' in page
    assert 'password_hash' not in admin.get('/usuarios').text
    with app.app_context():
        user=db.session.get(Usuario,1)
        assert user.password_hash!='DemoAero2026!'
        assert user.check_password('DemoAero2026!')
        assert len(db.metadata.tables)==8


def test_seed_idempotent(app):
    with app.app_context():
        before={t.name:db.session.scalar(db.select(db.func.count()).select_from(t)) for t in db.metadata.sorted_tables}
        hash_before=db.session.get(Usuario,1).password_hash
        seed_demo()
        after={t.name:db.session.scalar(db.select(db.func.count()).select_from(t)) for t in db.metadata.sorted_tables}
        assert before==after
        assert db.session.get(Usuario,1).password_hash==hash_before

@pytest.mark.parametrize('module,change,message',[
 ('aeropuertos',dict(icao='123'),'cuatro letras'),
 ('pilotos',dict(email='invalid'),'Correo'),
 ('tipos',dict(capacidad='0'),'entre 1 y 100'),
 ('usuarios',dict(password='123'),'10 y 128'),
 ('clientes',dict(nombre='x'*121),'máximo'),
 ('aeronaves',dict(estado='Unknown'),'inválida')])
def test_form_validation(admin,module,change,message):
    data=PAYLOADS[module].copy();data.update(change)
    assert message in post(admin,f'/{module}/nuevo',data).text


def test_simultaneous_booking(app):
    def book(number):
        with app.test_client() as client:
            login(client)
            return post(client,'/vuelos/nuevo',flight(numero=number)).text
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(book,['RACE901','RACE902']))
    assert sum('guardado correctamente' in r for r in results)==1
    assert sum('Conflicto' in r for r in results)==1
