"""Carga explícita e idempotente por claves naturales; no se ejecuta al iniciar."""
import os
from datetime import datetime, timedelta
from app.extensions import db
from app.models import Rol, Usuario, TipoAeronave, Aeronave, Piloto, Aeropuerto, Cliente, Vuelo
from app.services import lock_writes

def seed_demo():
    lock_writes()
    def ensure(model, keys, **values):
        obj = db.session.scalar(db.select(model).filter_by(**keys))
        if obj is None:
            obj = model(**keys,**values)
            db.session.add(obj)
            db.session.flush()
        return obj
    roles = {}
    for code,name,desc in [('admin','Administrador','Acceso total y administración de cuentas.'),
                           ('operador','Operador','Gestiona catálogos operativos y vuelos.'),
                           ('consulta','Consulta','Solo lectura de la operación.')]:
        roles[code] = ensure(Rol,dict(codigo=code),nombre=name,descripcion=desc)
    for username,name,role,env in [('admin','Administrador de demostración','admin','DEMO_ADMIN_PASSWORD'),
                                  ('operador','Operador de demostración','operador','DEMO_OPERATOR_PASSWORD'),
                                  ('consulta','Consulta de demostración','consulta','DEMO_READER_PASSWORD')]:
        if db.session.scalar(db.select(Usuario).where(Usuario.username == username)) is None:
            password = os.environ.get(env,'')
            if not 10 <= len(password) <= 128:
                raise ValueError(f'Configure {env} de 10 a 128 caracteres en .env.')
            user = Usuario(nombre=name,username=username,email=f'{username}@aerocontrol.example',rol_id=roles[role].id,activo=True)
            user.set_password(password)
            db.session.add(user)
    aircraft = []
    for i,(maker,model,capacity) in enumerate([('Gulfstream','G650',19),('Bombardier','Global 7500',19),('Dassault','Falcon 8X',14),('Cessna','Citation Longitude',12),('Embraer','Praetor 600',12)]):
        kind = ensure(TipoAeronave,dict(fabricante=maker,modelo=model),capacidad=capacity)
        aircraft.append(ensure(Aeronave,dict(matricula=f'ZP-AC{i+1}'),tipo_id=kind.id,estado='Operativa'))
    pilots=[]
    for i,name in enumerate(['Laura Benítez','Diego Acosta','Camila Duarte','Martín Rojas','Sofía Vera']):
        pilots.append(ensure(Piloto,dict(licencia=f'DEMO-PY-{i+1:03}'),nombre=name,nacionalidad='Paraguaya',email=f'piloto{i+1}@aerocontrol.example',estado='Disponible'))
    airports=[]
    for code,name,city,country in [('SGAS','Aeropuerto Internacional Silvio Pettirossi','Luque','Paraguay'),('KMIA','Miami International Airport','Miami','Estados Unidos'),('KTEB','Teterboro Airport','Teterboro','Estados Unidos'),('LEMD','Adolfo Suárez Madrid-Barajas','Madrid','España'),('LSZH','Aeropuerto de Zúrich','Zúrich','Suiza'),('SBGR','São Paulo-Guarulhos','Guarulhos','Brasil')]:
        airports.append(ensure(Aeropuerto,dict(icao=code),nombre=name,ciudad=city,pais=country))
    clients=[]
    for i,name in enumerate(['Atlas Inversiones SA','Horizonte Ejecutivo SA','Lucía Fernández']):
        clients.append(ensure(Cliente,dict(email=f'cliente{i+1}@aerocontrol.example'),nombre=name,telefono=f'+595 21 555 {100+i}',direccion='Av. Aviadores del Chaco, Asunción · Datos ficticios'))
    base = datetime(2026,11,16,12)
    for i,state in enumerate(['Programado','Programado','En curso','Finalizado','Cancelado','Finalizado']):
        departure = base + timedelta(days=i if i < 2 else -i)
        ensure(Vuelo,dict(numero=f'AC{101+i}'),aeronave_id=aircraft[i%5].id,piloto_id=pilots[i%5].id,
               cliente_id=clients[i%3].id,origen_id=airports[0].id,destino_id=airports[1 if i%2==0 else 5].id,
               salida=departure,llegada=departure+timedelta(hours=8 if i%2==0 else 2),estado=state,
               observaciones='Operación ficticia para demostración académica.',version=1)
    db.session.commit()
