from sqlalchemy import Column, Integer, String, Boolean, DateTime
from database import Base
import datetime

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, unique=True, index=True)
    placa_vehiculo = Column(String, unique=True, index=True)
    estado = Column(Boolean, default=True)

class RegistroAcceso(Base):
    __tablename__ = "registros_acceso"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, nullable=True) # Puede ser None si el carro es desconocido
    placa_leida = Column(String)
    # Importante: pasamos .now sin los () para que se ejecute en el momento del insert
    fecha_acceso = Column(DateTime, default=datetime.datetime.now) 
    exitoso = Column(Boolean) 

    def __repr__(self):
        return f"<RegistroAcceso(placa={self.placa_leida}, exitoso={self.exitoso})>"