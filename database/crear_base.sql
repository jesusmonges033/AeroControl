-- Ejecutar como postgres en pgAdmin sobre postgres, en dos pasos separados.
-- Reemplazar CAMBIAR_CLAVE antes de ejecutar. CREATE DATABASE requiere autocommit.
CREATE ROLE aerocontrol LOGIN PASSWORD 'CAMBIAR_CLAVE';
-- Seleccionar y ejecutar la siguiente sentencia por separado:
CREATE DATABASE aerocontrol OWNER aerocontrol ENCODING 'UTF8';
