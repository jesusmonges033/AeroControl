"""Validación de negocio dentro de la misma transacción que guarda los datos."""
import re
from datetime import datetime
from werkzeug.security import generate_password_hash
from sqlalchemy import or_, text
from app.extensions import db
from app.models import Rol, Usuario, Aeronave, Piloto, Vuelo

ACTIVE = ('Programado', 'En curso')
TRANSITIONS = {'Programado': {'Programado','En curso','Cancelado'},
               'En curso': {'En curso','Finalizado','Cancelado'},
               'Finalizado': {'Finalizado'}, 'Cancelado': {'Cancelado'}}

def lock_writes():
    # Todas las escrituras web toman el mismo bloqueo transaccional de PostgreSQL.
    # Evita carreras entre dos altas, cambios de estado y edición de recursos.
    db.session.execute(text('SELECT pg_advisory_xact_lock(20261116)'))

def parse_fields(spec, data, existing=None):
    values = {}
    for f in spec['fields']:
        key = f['name']
        value = data.get(key, '').strip()
        if key == 'password':
            if value and not 10 <= len(value) <= 128:
                raise ValueError('La contraseña debe tener entre 10 y 128 caracteres.')
            if not existing and not value:
                raise ValueError('Ingrese una contraseña para la cuenta nueva.')
            if value:
                values['password_hash'] = generate_password_hash(value)
            continue
        if not value and f['required']:
            raise ValueError(f"Complete el campo {f['label']}.")
        if f['kind'] == 'fk':
            try:
                value = int(value)
            except ValueError:
                raise ValueError(f"Seleccione un valor válido en {f['label']}.") from None
            if db.session.get(f['options'], value) is None:
                raise ValueError(f"La referencia de {f['label']} no existe.")
        elif key == 'activo':
            if value not in ('Activo','Inactivo'):
                raise ValueError('Estado de usuario inválido.')
            value = value == 'Activo'
        elif f['kind'] == 'select':
            if value not in f['options']:
                raise ValueError(f"Opción inválida en {f['label']}.")
        elif f['kind'] == 'number':
            try:
                value = int(value)
            except ValueError:
                raise ValueError('La capacidad debe ser un número entero.') from None
            if not 1 <= value <= 100:
                raise ValueError('La capacidad debe estar entre 1 y 100 pasajeros.')
        elif f['kind'] == 'datetime-local':
            try:
                value = datetime.strptime(value, '%Y-%m-%dT%H:%M')
            except ValueError:
                raise ValueError('Fecha u hora inválida. Utilice horarios UTC.') from None
        else:
            col = spec['model'].__table__.columns[key]
            if len(value) > col.type.length:
                raise ValueError(f"{f['label']}: máximo {col.type.length} caracteres.")
            if f['kind'] == 'email':
                value = value.lower()
                if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',value):
                    raise ValueError('Correo electrónico inválido.')
            if key in ('icao','matricula','numero','licencia'):
                value = value.upper()
            if key == 'icao' and not re.fullmatch('[A-Z]{4}',value):
                raise ValueError('ICAO debe contener exactamente cuatro letras.')
            if key == 'username':
                value = value.lower()
                if not re.fullmatch(r'[a-z0-9_.-]{3,40}',value):
                    raise ValueError('Usuario: 3 a 40 letras minúsculas, números, punto, guion o guion bajo.')
            if key in ('matricula','numero') and not re.fullmatch(r'[A-Z0-9-]+',value):
                raise ValueError('Matrícula y vuelo admiten letras, números y guiones.')
        values[key] = value
    return values

def validate_flight(values, existing=None):
    if values['origen_id'] == values['destino_id']:
        raise ValueError('Origen y destino deben ser diferentes.')
    if values['llegada'] <= values['salida']:
        raise ValueError('La llegada debe ser posterior a la salida.')
    state = values['estado']
    if not existing and state != 'Programado':
        raise ValueError('Un vuelo nuevo debe comenzar en Programado.')
    if existing:
        if existing.estado in ('Finalizado','Cancelado'):
            raise ValueError('El vuelo está cerrado; su historial no se puede modificar.')
        if state not in TRANSITIONS[existing.estado]:
            raise ValueError('Transición inválida. Use Programado → En curso → Finalizado, o Cancelado.')
        if existing.estado == 'En curso':
            immutable = ('numero','aeronave_id','piloto_id','cliente_id','origen_id','destino_id','salida','llegada')
            if any(getattr(existing,k) != values[k] for k in immutable):
                raise ValueError('Un vuelo en curso solo permite cambiar estado y observaciones.')
    if state in ACTIVE:
        if db.session.get(Aeronave, values['aeronave_id']).estado != 'Operativa':
            raise ValueError('La aeronave no está operativa.')
        if db.session.get(Piloto, values['piloto_id']).estado != 'Disponible':
            raise ValueError('El piloto no está disponible.')
        query = db.select(Vuelo).where(
            Vuelo.estado.in_(ACTIVE), Vuelo.salida < values['llegada'], Vuelo.llegada > values['salida'],
            or_(Vuelo.aeronave_id == values['aeronave_id'], Vuelo.piloto_id == values['piloto_id']))
        if existing:
            query = query.where(Vuelo.id != existing.id)
        conflict = db.session.scalar(query)
        if conflict:
            raise ValueError(f'Conflicto de aeronave o piloto con el vuelo {conflict.numero}.')

def validate_resource(model, values, existing):
    if not existing:
        return
    if model in (Aeronave,Piloto):
        available = 'Operativa' if model is Aeronave else 'Disponible'
        if values['estado'] != available:
            fk = Vuelo.aeronave_id if model is Aeronave else Vuelo.piloto_id
            if db.session.scalar(db.select(Vuelo.id).where(fk == existing.id, Vuelo.estado.in_(ACTIVE)).limit(1)):
                raise ValueError('Tiene vuelos activos: reasígnelos o cancélelos antes de cambiar la disponibilidad.')
    if model is Usuario and existing.rol.codigo == 'admin' and existing.activo:
        new_role = db.session.get(Rol, values['rol_id'])
        if new_role.codigo != 'admin' or not values['activo']:
            count = db.session.scalar(db.select(db.func.count()).select_from(Usuario).join(Rol).where(Rol.codigo == 'admin',Usuario.activo.is_(True)))
            if count <= 1:
                raise ValueError('Debe conservar al menos un administrador activo.')
