from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database import Base
import datetime

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, index=True)
    placa_vehiculo = Column(String, unique=True, index=True)
    tipo_vehiculo = Column(String) # Nuevo: para guardar 'car', 'motorcycle', etc.
    photo_path = Column(String)    # Nuevo: ruta de la foto de registro
    estado = Column(String, default="activo") # Cambiado a String para ser más descriptivo

    # Relación: Un usuario puede tener muchos registros de acceso
    registros = relationship("RegistroAcceso", back_populates="usuario", cascade="all, delete-orphan")

class RegistroAcceso(Base):
    __tablename__ = "registros_acceso"

    id = Column(Integer, primary_key=True, index=True)
    # Llave foránea vinculada a usuarios.id
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=True) 
    placa_leida = Column(String)
    photo_path = Column(String)    # Nuevo: ruta de la foto capturada en el acceso
    fecha_acceso = Column(DateTime, default=datetime.datetime.now) 
    exitoso = Column(Boolean) 

    # Relación inversa
    usuario = relationship("Usuario", back_populates="registros")

    def __repr__(self):
        return f"<RegistroAcceso(placa={self.placa_leida}, exitoso={self.exitoso})>"