from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

# --- ESQUEMAS PARA USUARIOS ---
class UsuarioBase(BaseModel):
    nombre: str
    documento: str
    correo: str
    placa_vehiculo: str
    tipo_vehiculo: str
    photo_path: Optional[str] = None
    estado: str = "activo"

class UsuarioCreate(UsuarioBase):
    pass

class Usuario(UsuarioBase):
    id_usuario: int
    fecha_creacion: datetime

    class Config:
        from_attributes = True

# --- ESQUEMAS PARA ACCESOS ---
class RegistroAccesoBase(BaseModel):
    placa_leida: str
    photo_path: Optional[str] = None
    exitoso: bool = True

class RegistroAcceso(RegistroAccesoBase):
    id_registro: int
    id_usuario_asociado: Optional[int]
    fecha_acceso: datetime

    class Config:
        from_attributes = True

# --- ESQUEMAS PARA REQUESTS ESPECÍFICOS ---
class RegistroCamaraRequest(BaseModel):
    nombre: str
    documento: str
    correo: str
    image: str  # Base64 string

class AutorizacionCamaraRequest(BaseModel):
    image: str  # Base64 string