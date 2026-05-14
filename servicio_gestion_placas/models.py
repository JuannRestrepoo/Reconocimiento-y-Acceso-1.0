import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Usuario(Base):
    __tablename__ = "usuarios"

    # Sincronizado con SERIAL PRIMARY KEY
    id_usuario = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    
    # Campos críticos para la identidad y seguridad
    documento = Column(String(20),nullable=False, index=True)
    correo = Column(String(100), nullable=False)
    
    # Datos del vehículo para el sistema LPR
    placa_vehiculo = Column(String(10), unique=True, nullable=False, index=True)
    tipo_vehiculo = Column(String(20)) # 'Automóvil', 'Moto', etc.
    
    # Rutas de archivos y auditoría
    photo_path = Column(String) # Foto de referencia para Computer Vision
    estado = Column(String(20), default="activo") # 'activo', 'inactivo'
    fecha_creacion = Column(DateTime, default=datetime.datetime.now)

    # Relación: Un usuario puede tener muchos registros de acceso
    registros = relationship("RegistroAcceso", back_populates="usuario", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Usuario(nombre={self.nombre}, placa={self.placa_vehiculo})>"


class RegistroAcceso(Base):
    __tablename__ = "registros_acceso"

    id_registro = Column(Integer, primary_key=True, index=True)
    
    # Llave foránea vinculada a usuarios.id_usuario
    # Usamos SET NULL para mantener el registro de acceso aunque el usuario sea borrado
    id_usuario_asociado = Column(Integer, ForeignKey("usuarios.id_usuario", ondelete="SET NULL"), nullable=True) 
    
    placa_leida = Column(String(10), nullable=False)
    
    # Evidencia fotográfica del momento del ingreso
    photo_path = Column(String) 
    
    fecha_acceso = Column(DateTime, default=datetime.datetime.now) 
    exitoso = Column(Boolean, default=True) 

    # Relación inversa
    usuario = relationship("Usuario", back_populates="registros")

    def __repr__(self):
        return f"<RegistroAcceso(placa={self.placa_leida}, exitoso={self.exitoso})>"