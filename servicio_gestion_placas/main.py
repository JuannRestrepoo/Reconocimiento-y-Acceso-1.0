import os

# 1. CONFIGURACIÓN DE MOTOR (DEBE IR PRIMERO)
os.environ['FLAGS_use_onednn'] = '0'
os.environ['FLAGS_use_mkldnn'] = '0'
os.environ['PADDLE_WITH_MKLDNN'] = 'OFF'
os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'

import paddle
from paddleocr import PaddleOCR
from fastapi import FastAPI, Depends, UploadFile, File, HTTPException, Form
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
import cv2
import numpy as np
import models, database

# Inicialización de la App
app = FastAPI(title="SRA - Control de Acceso")

# Configuración de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Crear tablas en la DB
try:
    models.Base.metadata.create_all(bind=database.engine)
    print("✅ Base de datos conectada exitosamente.")
except Exception as e:
    print(f"⚠️ Alerta DB: {e}")

# Configurar Paddle para usar CPU
paddle.set_device('cpu')

# Inicialización de PaddleOCR - CORREGIDO
ocr = PaddleOCR(
    use_angle_cls=True, 
    lang='es',
    enable_mkldnn=False
)

# --- ENDPOINT 1: REGISTRO ---
@app.post("/registrar-usuario-ia")
async def registrar_usuario_ia(
    nombre: str = Form(...), 
    file: UploadFile = File(...), 
    db: Session = Depends(database.get_db)
):
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            raise HTTPException(status_code=400, detail="Error al decodificar la imagen")

        result = ocr.ocr(image)
        print(f"DEBUG - RESULTADO BRUTO: {result}")

        if not result or result[0] is None or len(result[0]) == 0:
            raise HTTPException(status_code=400, detail="La IA no detectó ningún texto.")

        placa_final = None

        for bloque in result[0]:
            texto_raw = str(bloque[1][0]).upper()
            texto_limpio = "".join(filter(str.isalnum, texto_raw))
            
            # Lógica para Colombia: 5 a 7 caracteres con letras y números
            if 5 <= len(texto_limpio) <= 7:
                tiene_letras = any(c.isalpha() for c in texto_limpio)
                tiene_numeros = any(c.isdigit() for c in texto_limpio)
                if tiene_letras and tiene_numeros:
                    placa_final = texto_limpio
                    break 

        if not placa_final:
            for bloque in result[0]:
                candidato_b = "".join(filter(str.isalnum, str(bloque[1][0]))).upper()
                if len(candidato_b) >= 3:
                    placa_final = candidato_b
                    break

        if not placa_final:
            raise HTTPException(status_code=400, detail="No se encontró placa válida.")

        nuevo_usuario = models.Usuario(
            nombre=nombre,
            placa_vehiculo=placa_final,
            estado=True
        )
        
        db.add(nuevo_usuario)
        db.commit()
        db.refresh(nuevo_usuario)

        return {"estado": "Registro Exitoso", "placa": placa_final}

    except Exception as e:
        db.rollback()
        if isinstance(e, HTTPException): raise e
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

# --- ENDPOINT 2: DETECCIÓN ---
@app.post("/detectar-y-autorizar")
async def procesar_acceso_diario(
    file: UploadFile = File(...), 
    db: Session = Depends(database.get_db)
):
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            raise HTTPException(status_code=400, detail="Error al procesar la imagen")

        result = ocr.ocr(image)
        
        if not result or not result[0] or len(result[0]) == 0:
            raise HTTPException(status_code=404, detail="No se visualiza ninguna placa.")

        # Usamos la misma lógica de limpieza que en el registro para que coincidan
        placa_detectada = "".join(filter(str.isalnum, str(result[0][0][1][0]))).upper()
        
        sujeto = db.query(models.Usuario).filter(models.Usuario.placa_vehiculo == placa_detectada).first()

        es_exitoso = True if (sujeto and sujeto.estado) else False
        id_u = sujeto.id if sujeto else None

        nuevo_log = models.RegistroAcceso(
            usuario_id=id_u,
            placa_leida=placa_detectada,
            exitoso=es_exitoso
        )
        
        db.add(nuevo_log)
        db.commit()

        return {
            "status": "Procesado",
            "acceso": "AUTORIZADO" if es_exitoso else "DENEGADO", 
            "placa": placa_detectada,
            "usuario": sujeto.nombre if sujeto else "Desconocido"
        }

    except Exception as e:
        db.rollback()
        if isinstance(e, HTTPException): raise e
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")

@app.get("/logs")
def obtener_logs(db: Session = Depends(database.get_db)):
    return db.query(models.RegistroAcceso).order_by(models.RegistroAcceso.fecha_acceso.desc()).limit(20).all()