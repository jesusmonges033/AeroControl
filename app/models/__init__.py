"""Ocho tablas normalizadas. Las relaciones nunca borran historial en cascada."""
from app.extensions import db
from werkzeug.security import generate_password_hash, check_password_hash

class LabelMixin:
    def __str__(self):
        return self.nombre

class Rol(LabelMixin, db.Model):
    __tablename__ = 'roles'
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(16), unique=True, nullable=False)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    descripcion = db.Column(db.String(200), nullable=False)
    __table_args__ = (db.CheckConstraint("codigo IN ('admin','operador','consulta')", name='rol_codigo'),)

class Usuario(LabelMixin, db.Model):
    __tablename__ = 'usuarios'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(40), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    rol_id = db.Column(db.Integer, db.ForeignKey('roles.id', ondelete='RESTRICT'), nullable=False)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    auth_version = db.Column(db.Integer, nullable=False, default=1)
    rol = db.relationship(Rol)
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class TipoAeronave(db.Model):
    __tablename__ = 'tipos_aeronave'
    id = db.Column(db.Integer, primary_key=True)
    fabricante = db.Column(db.String(60), nullable=False)
    modelo = db.Column(db.String(60), nullable=False)
    capacidad = db.Column(db.Integer, nullable=False)
    __table_args__ = (db.UniqueConstraint('fabricante','modelo', name='tipo_unico'),
                      db.CheckConstraint('capacidad BETWEEN 1 AND 100', name='capacidad_valida'))
    def __str__(self):
        return f'{self.fabricante} {self.modelo}'

class Aeronave(db.Model):
    __tablename__ = 'aeronaves'
    id = db.Column(db.Integer, primary_key=True)
    matricula = db.Column(db.String(15), unique=True, nullable=False)
    tipo_id = db.Column(db.Integer, db.ForeignKey('tipos_aeronave.id', ondelete='RESTRICT'), nullable=False)
    estado = db.Column(db.String(20), nullable=False, default='Operativa')
    tipo = db.relationship(TipoAeronave)
    __table_args__ = (db.CheckConstraint("estado IN ('Operativa','Mantenimiento','Inactiva')", name='aeronave_estado'),)
    def __str__(self):
        return f'{self.matricula} · {self.tipo}'

class Piloto(LabelMixin, db.Model):
    __tablename__ = 'pilotos'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    licencia = db.Column(db.String(30), unique=True, nullable=False)
    nacionalidad = db.Column(db.String(60), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    estado = db.Column(db.String(20), nullable=False, default='Disponible')
    __table_args__ = (db.CheckConstraint("estado IN ('Disponible','No disponible')", name='piloto_estado'),)

class Aeropuerto(db.Model):
    __tablename__ = 'aeropuertos'
    id = db.Column(db.Integer, primary_key=True)
    icao = db.Column(db.String(4), unique=True, nullable=False)
    nombre = db.Column(db.String(150), nullable=False)
    ciudad = db.Column(db.String(80), nullable=False)
    pais = db.Column(db.String(80), nullable=False)
    __table_args__ = (db.CheckConstraint("icao ~ '^[A-Z]{4}$'", name='icao_formato'),)
    def __str__(self):
        return f'{self.icao} · {self.ciudad}'

class Cliente(LabelMixin, db.Model):
    __tablename__ = 'clientes'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    telefono = db.Column(db.String(30), nullable=False)
    direccion = db.Column(db.String(200), nullable=False)

class Vuelo(db.Model):
    __tablename__ = 'vuelos'
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(20), unique=True, nullable=False)
    aeronave_id = db.Column(db.Integer, db.ForeignKey('aeronaves.id', ondelete='RESTRICT'), nullable=False, index=True)
    piloto_id = db.Column(db.Integer, db.ForeignKey('pilotos.id', ondelete='RESTRICT'), nullable=False, index=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey('clientes.id', ondelete='RESTRICT'), nullable=False)
    origen_id = db.Column(db.Integer, db.ForeignKey('aeropuertos.id', ondelete='RESTRICT'), nullable=False)
    destino_id = db.Column(db.Integer, db.ForeignKey('aeropuertos.id', ondelete='RESTRICT'), nullable=False)
    salida = db.Column(db.DateTime, nullable=False, index=True)
    llegada = db.Column(db.DateTime, nullable=False)
    estado = db.Column(db.String(20), nullable=False, default='Programado')
    observaciones = db.Column(db.String(1000), nullable=False, default='')
    version = db.Column(db.Integer, nullable=False, default=1)
    aeronave = db.relationship(Aeronave)
    piloto = db.relationship(Piloto)
    cliente = db.relationship(Cliente)
    origen = db.relationship(Aeropuerto, foreign_keys=[origen_id])
    destino = db.relationship(Aeropuerto, foreign_keys=[destino_id])
    __table_args__ = (db.CheckConstraint('origen_id <> destino_id', name='ruta_distinta'),
                      db.CheckConstraint('llegada > salida', name='horario_valido'),
                      db.CheckConstraint("estado IN ('Programado','En curso','Finalizado','Cancelado')", name='vuelo_estado'))
    def __str__(self):
        return self.numero
