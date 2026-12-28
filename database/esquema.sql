-- Generado desde app.models. Ejecutar solo sobre una base vacía.

BEGIN;


CREATE TABLE aeropuertos (
	id SERIAL NOT NULL, 
	icao VARCHAR(4) NOT NULL, 
	nombre VARCHAR(150) NOT NULL, 
	ciudad VARCHAR(80) NOT NULL, 
	pais VARCHAR(80) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT icao_formato CHECK (icao ~ '^[A-Z]{4}$'), 
	UNIQUE (icao)
)

;


CREATE TABLE clientes (
	id SERIAL NOT NULL, 
	nombre VARCHAR(120) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	telefono VARCHAR(30) NOT NULL, 
	direccion VARCHAR(200) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (email)
)

;


CREATE TABLE pilotos (
	id SERIAL NOT NULL, 
	nombre VARCHAR(100) NOT NULL, 
	licencia VARCHAR(30) NOT NULL, 
	nacionalidad VARCHAR(60) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	estado VARCHAR(20) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT piloto_estado CHECK (estado IN ('Disponible','No disponible')), 
	UNIQUE (licencia), 
	UNIQUE (email)
)

;


CREATE TABLE roles (
	id SERIAL NOT NULL, 
	codigo VARCHAR(16) NOT NULL, 
	nombre VARCHAR(50) NOT NULL, 
	descripcion VARCHAR(200) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT rol_codigo CHECK (codigo IN ('admin','operador','consulta')), 
	UNIQUE (codigo), 
	UNIQUE (nombre)
)

;


CREATE TABLE tipos_aeronave (
	id SERIAL NOT NULL, 
	fabricante VARCHAR(60) NOT NULL, 
	modelo VARCHAR(60) NOT NULL, 
	capacidad INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT tipo_unico UNIQUE (fabricante, modelo), 
	CONSTRAINT capacidad_valida CHECK (capacidad BETWEEN 1 AND 100)
)

;


CREATE TABLE aeronaves (
	id SERIAL NOT NULL, 
	matricula VARCHAR(15) NOT NULL, 
	tipo_id INTEGER NOT NULL, 
	estado VARCHAR(20) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT aeronave_estado CHECK (estado IN ('Operativa','Mantenimiento','Inactiva')), 
	UNIQUE (matricula), 
	FOREIGN KEY(tipo_id) REFERENCES tipos_aeronave (id) ON DELETE RESTRICT
)

;


CREATE TABLE usuarios (
	id SERIAL NOT NULL, 
	nombre VARCHAR(100) NOT NULL, 
	username VARCHAR(40) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	password_hash VARCHAR(256) NOT NULL, 
	rol_id INTEGER NOT NULL, 
	activo BOOLEAN NOT NULL, 
	auth_version INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (username), 
	UNIQUE (email), 
	FOREIGN KEY(rol_id) REFERENCES roles (id) ON DELETE RESTRICT
)

;


CREATE TABLE vuelos (
	id SERIAL NOT NULL, 
	numero VARCHAR(20) NOT NULL, 
	aeronave_id INTEGER NOT NULL, 
	piloto_id INTEGER NOT NULL, 
	cliente_id INTEGER NOT NULL, 
	origen_id INTEGER NOT NULL, 
	destino_id INTEGER NOT NULL, 
	salida TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	llegada TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	estado VARCHAR(20) NOT NULL, 
	observaciones VARCHAR(1000) NOT NULL, 
	version INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ruta_distinta CHECK (origen_id <> destino_id), 
	CONSTRAINT horario_valido CHECK (llegada > salida), 
	CONSTRAINT vuelo_estado CHECK (estado IN ('Programado','En curso','Finalizado','Cancelado')), 
	UNIQUE (numero), 
	FOREIGN KEY(aeronave_id) REFERENCES aeronaves (id) ON DELETE RESTRICT, 
	FOREIGN KEY(piloto_id) REFERENCES pilotos (id) ON DELETE RESTRICT, 
	FOREIGN KEY(cliente_id) REFERENCES clientes (id) ON DELETE RESTRICT, 
	FOREIGN KEY(origen_id) REFERENCES aeropuertos (id) ON DELETE RESTRICT, 
	FOREIGN KEY(destino_id) REFERENCES aeropuertos (id) ON DELETE RESTRICT
)

;

CREATE INDEX ix_vuelos_aeronave_id ON vuelos (aeronave_id);

CREATE INDEX ix_vuelos_piloto_id ON vuelos (piloto_id);

CREATE INDEX ix_vuelos_salida ON vuelos (salida);

COMMIT;
