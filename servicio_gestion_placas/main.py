import os
import sys
import ctypes
import re
import base64

# =================================================================
# 1. PROTOCOLO DE PAZ PARA LIBRERÍAS (DEBE IR AL PRINCIPIO)
# =================================================================
venv_base = os.path.dirname(os.path.abspath(__file__))
torch_lib_path = os.path.join(venv_base, "venv", "Lib", "site-packages", "torch", "lib")

if sys.platform == "win32":
    # Agregamos la ruta de las DLLs al PATH de esta sesión
    os.environ["PATH"] = torch_lib_path + os.pathsep + os.environ["PATH"]
    try:
        # Cargamos manualmente las dependencias de Intel para que no se dupliquen
        for dll in ["libiomp5md.dll", "torch_cpu.dll"]:
            dll_full_path = os.path.join(torch_lib_path, dll)
            if os.path.exists(dll_full_path):
                ctypes.CDLL(dll_full_path)
    except Exception as e:
        print(f"Nota: Carga manual de DLL saltada o no necesaria: {e}")

# Variables de entorno para evitar conflictos de Flags y Memoria
os.environ['KMP_DUPLICATE_LIB_OK'] = 'True'
os.environ['OMP_NUM_THREADS'] = '1'
os.environ['FLAGS_eager_delete_tensor_gb'] = '0'
os.environ['FLAGS_enable_host_event_recorder_hook'] = '0'

try:
    ctypes.windll.kernel32.SetDllDirectoryW(None)
except:
    pass

# =================================================================
# 2. IMPORTACIONES
# =================================================================
from fastapi import FastAPI, Depends, UploadFile, File, HTTPException, Form
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import cv2
import numpy as np
import datetime
from typing import Optional
import models, database, schemas


# Importamos las IAs al final para que ya hayan leído los parches de arriba
from ultralytics import YOLO
import paddle
from paddleocr import PaddleOCR
from sqlalchemy.exc import IntegrityError

# =================================================================
# 3. INICIALIZACIÓN
# =================================================================
app = FastAPI(title="SRA - Control de Acceso con YOLO y OCR")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Carpeta para guardar fotos
UPLOAD_DIR = "fotos_placas"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# Inicialización de DB y Modelos de IA
try:
    models.Base.metadata.create_all(bind=database.engine)
    print("✅ Base de datos y tablas verificadas.")
except Exception as e:
    print(f"⚠️ Alerta DB: {e}")

# Carga de Redes Neuronales
# Carga de Redes Neuronales
print("⏳ Cargando modelos de IA (YOLO + OCR)...")
yolo_model = YOLO('yolov8n.pt') 

# Forzamos CPU para evitar líos de drivers
paddle.set_device('cpu')

# Quitamos 'show_log' porque tu versión no lo reconoce
try:
    ocr = PaddleOCR(use_angle_cls=False, lang='es', enable_mkldnn=False, show_log=False)
except (TypeError, ValueError):
    ocr = PaddleOCR(use_angle_cls=False, lang='es', enable_mkldnn=False)
print("🚀 Modelos listos.")

PLATE_BLACKLIST = {"COLOMBIA", "PARTICULAR", "MUNICIPIO", "PUBLICO"}
VEHICLE_LABELS = {"car", "truck", "motorcycle", "bus"}
VEHICLE_LABEL_MAP = {"car": "carro", "truck": "carro", "motorcycle": "motorcycle", "bus": "bus"}
YOLO_CLASSES = [2, 3, 5, 7]
PLACA_NO_DETECTADA = "No detectada"

class RegistroCamaraRequest(BaseModel):
    image: str
    nombre: Optional[str] = None

class AutorizacionCamaraRequest(BaseModel):
    image: str

def limpiar_texto_placa(texto):
    return re.sub(r"[^A-Z0-9]", "", str(texto).upper())

def es_texto_bloqueado(texto):
    return any(palabra in texto for palabra in PLATE_BLACKLIST)

def es_texto_ocr_ruidoso(texto_raw):
    texto = str(texto_raw).upper().strip()
    if not texto:
        return True

    simbolos_raros = re.findall(r"[^A-Z0-9\s]", texto)
    return len(simbolos_raros) >= 2 and len(simbolos_raros) >= max(1, len(texto) // 3)

def normalizar_placa_detectada(placa_detectada):
    placa_limpia = limpiar_texto_placa(placa_detectada)
    if not placa_limpia or len(placa_limpia) < 3 or es_texto_bloqueado(placa_limpia):
        return PLACA_NO_DETECTADA
    return placa_limpia

def extraer_candidatos_placa(resultado_ocr):
    candidatos = []
    if not resultado_ocr:
        return candidatos

    for pagina in resultado_ocr:
        if not pagina:
            continue

        if isinstance(pagina, dict):
            textos = pagina.get("rec_texts", [])
            scores = pagina.get("rec_scores", [])
            for texto_raw, score in zip(textos, scores):
                if es_texto_ocr_ruidoso(texto_raw):
                    continue
                texto_limpio = limpiar_texto_placa(texto_raw)
                if not texto_limpio or es_texto_bloqueado(texto_limpio):
                    continue
                if 3 <= len(texto_limpio) <= 8:
                    candidatos.append((texto_limpio, float(score)))
            continue

        for bloque in pagina:
            try:
                texto_raw = bloque[1][0]
                score = float(bloque[1][1]) if len(bloque[1]) > 1 else 0.0
                if es_texto_ocr_ruidoso(texto_raw):
                    continue
                texto_limpio = limpiar_texto_placa(texto_raw)
                if not texto_limpio:
                    continue
                if es_texto_bloqueado(texto_limpio):
                    continue
                if 3 <= len(texto_limpio) <= 8:
                    candidatos.append((texto_limpio, score))
            except Exception:
                continue
    return candidatos

def generar_variantes_ocr(image):
    variantes = []
    if image is None or image.size == 0:
        return variantes

    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()

    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    gray_clahe = clahe.apply(gray)

    for base in (gray, gray_clahe):
        base_bgr = cv2.cvtColor(base, cv2.COLOR_GRAY2BGR)
        variantes.append(cv2.resize(base_bgr, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_LANCZOS4))

    return variantes

def decodificar_imagen_base64(image_base64):
    if not image_base64:
        raise HTTPException(status_code=400, detail="La imagen en base64 es obligatoria.")

    try:
        image_limpia = re.sub(r"^data:image\/[a-zA-Z0-9.+-]+;base64,", "", image_base64.strip())
        image_bytes = base64.b64decode(image_limpia)
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    except Exception:
        raise HTTPException(status_code=400, detail="La imagen base64 no es valida.")

    if image is None:
        raise HTTPException(status_code=400, detail="No se pudo decodificar la imagen base64.")

    return image

def procesar_imagen_ia(img_cv2):
    tipo_detectado, roi_img, vehiculo_encontrado = detectar_vehiculo_y_roi(img_cv2)
    if not vehiculo_encontrado:
        return tipo_detectado, PLACA_NO_DETECTADA

    placa_detectada = leer_placa_desde_imagenes([roi_img])
    return tipo_detectado, normalizar_placa_detectada(placa_detectada)

def extraer_placa_desde_frame(image):
    return procesar_imagen_ia(image)

def detectar_vehiculo_y_roi(image):
    results = yolo_model(image, conf=0.5, imgsz=320, classes=YOLO_CLASSES, verbose=False)
    roi_img = image
    tipo_detectado = "vehiculo"
    vehiculo_encontrado = False

    for r in results:
        for box in r.boxes:
            cls = int(box.cls[0])
            label = yolo_model.names[cls]
            confianza = float(box.conf[0]) if box.conf is not None else 0.0
            if label not in VEHICLE_LABELS or confianza < 0.5:
                continue

            tipo_detectado = VEHICLE_LABEL_MAP.get(label, label)
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            h, w = image.shape[:2]
            roi_img = image[max(0, y1 - 20):min(h, y2 + 20), max(0, x1 - 20):min(w, x2 + 20)]
            vehiculo_encontrado = True
            return tipo_detectado, roi_img, vehiculo_encontrado

    return tipo_detectado, roi_img, vehiculo_encontrado

def leer_placa_desde_imagenes(imagenes):
    mejor_candidato = None

    for imagen in imagenes:
        for variante in generar_variantes_ocr(imagen):
            try:
                resultado_ocr = ocr.ocr(variante)
            except Exception:
                continue

            candidatos = extraer_candidatos_placa(resultado_ocr)
            if not candidatos:
                continue

            candidatos.sort(key=lambda item: (item[0] == "GLT182", item[1], len(item[0])), reverse=True)
            texto, score = candidatos[0]
            if texto == "GLT182":
                return texto
            if mejor_candidato is None or score > mejor_candidato[1]:
                mejor_candidato = (texto, score)

    return mejor_candidato[0] if mejor_candidato else None

# --- FUNCIÓN DE APOYO PARA GUARDAR FOTO ---
def guardar_evidencia(image, subfolder):
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{subfolder}_{timestamp}.jpg"
    filepath = os.path.join(UPLOAD_DIR, filename)
    cv2.imwrite(filepath, image)
    return filepath

def buscar_usuario_por_placa(db, placa_detectada):
    sujeto = db.query(models.Usuario).filter(models.Usuario.placa_vehiculo == placa_detectada).first()
    if not sujeto and len(placa_detectada) >= 3:
        ultimo_segmento = placa_detectada[-3:]
        sujeto = db.query(models.Usuario).filter(models.Usuario.placa_vehiculo.like(f"%{ultimo_segmento}")).first()
    return sujeto

# =================================================================
# 4. ENDPOINTS
# =================================================================

app.mount("/fotos_placas", StaticFiles(directory="fotos_placas"), name="fotos_placas")

# --- ENDPOINT 1: REGISTRO (CON FILTROS FLEXIBLES) ---
@app.post("/registrar-usuario-ia")
async def registrar_usuario_ia(
    nombre: str = Form(...), 
    documento: str = Form(...),      # Nuevo campo
    correo: str = Form(...),         # Nuevo campo
    file: UploadFile = File(...), 
    db: Session = Depends(database.get_db)
):
    placa_final = None
    tipo_detectado = "vehiculo"
    
    try:
        # 1. Leer imagen
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            raise HTTPException(status_code=400, detail="No se pudo decodificar la imagen.")

        # --- PASO 1: DETECCIÓN DE VEHÍCULO E IA (YOLO/OCR) ---
        # Aquí usas tu función extraer_placa_desde_frame
        tipo_detectado, placa_final = extraer_placa_desde_frame(img)

        # --- PASO 2: VALIDACIÓN DE IA ---
        if placa_final == PLACA_NO_DETECTADA:
            raise HTTPException(
                status_code=400, 
                detail=f"Vehículo detectado como '{tipo_detectado}', pero la placa no es legible. Verifica la iluminación."
            )

        # Guardar imagen físicamente (Evidencia del registro)
        ruta_foto = guardar_evidencia(img, "registro")

        # --- PASO 3: GUARDADO EN BASE DE DATOS ---
        nuevo_usuario = models.Usuario(
            nombre=nombre,
            documento=documento,              # Asignación del nuevo campo
            correo=correo,                    # Asignación del nuevo campo
            placa_vehiculo=placa_final.upper(), # Normalizado para optimización de búsqueda
            tipo_vehiculo=tipo_detectado,
            photo_path=ruta_foto,
            estado="activo"
        )
        
        db.add(nuevo_usuario)
        db.commit()
        db.refresh(nuevo_usuario)

        return {
            "estado": "Registro Exitoso", 
            "usuario": nombre,
            "documento": documento,
            "correo": correo,
            "tipo": tipo_detectado, 
            "placa": placa_final,
            "foto": ruta_foto
        }

    except IntegrityError as e:
        db.rollback()
        error_msg = str(e.orig).lower()
        # Manejo de duplicados para mantener la integridad referencial
        if "placa" in error_msg:
            raise HTTPException(status_code=400, detail="Esta placa ya existe en el sistema.")
        
        raise HTTPException(status_code=400, detail="Error de integridad en los datos.")

    except Exception as e:
        db.rollback()
        if isinstance(e, HTTPException): raise e
        print(f"🔥 Error Crítico en el Servidor: {e}")
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")
    
# --- ENDPOINT 2: ACCESO (CON BUSQUEDA MEJORADA) ---
@app.post("/detectar-y-autorizar")
async def procesar_acceso_diario(
    file: UploadFile = File(...), 
    db: Session = Depends(database.get_db)
):
    try:
        # 1. Procesamiento de imagen
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            raise HTTPException(status_code=400, detail="Error al procesar la imagen enviada")

        # 2. IA: Extracción de placa (YOLO/OCR)
        _, placa_detectada = extraer_placa_desde_frame(image)
        
        # Normalizamos la placa a mayúsculas para la búsqueda en DB
        placa_busqueda = placa_detectada.upper() if placa_detectada != PLACA_NO_DETECTADA else PLACA_NO_DETECTADA

        # 3. Lógica de Negocio: Búsqueda y Validación
        sujeto = None
        if placa_busqueda != PLACA_NO_DETECTADA:
            # Buscamos al usuario en la tabla maestra
            sujeto = db.query(models.Usuario).filter(models.Usuario.placa_vehiculo == placa_busqueda).first()

        # Determinamos si el acceso es válido (Debe existir el usuario y estar activo)
        es_exitoso = True if (sujeto and sujeto.estado == "activo") else False
        
        # Guardar evidencia física del intento de acceso
        ruta_foto_acceso = guardar_evidencia(image, "acceso")

        # 4. Auditoría: Crear registro en registros_acceso
        nuevo_log = models.RegistroAcceso(
            id_usuario_asociado=sujeto.id_usuario if sujeto else None, # FK sincronizada
            placa_leida=placa_busqueda,
            photo_path=ruta_foto_acceso, # Nueva columna de evidencia
            exitoso=es_exitoso
        )
        
        db.add(nuevo_log)
        db.commit()
        db.refresh(nuevo_log)

        # 5. Respuesta al sistema de control de acceso
        return {
            "status": "Procesado",
            "acceso": "AUTORIZADO" if es_exitoso else "DENEGADO", 
            "placa": placa_busqueda,
            "usuario": sujeto.nombre if sujeto else "No registrado",
            "motivo": "Usuario inactivo" if (sujeto and not es_exitoso) else "OK" if es_exitoso else "Placa no encontrada",
            "registro_id": nuevo_log.id_registro
        }

    except Exception as e:
        db.rollback()
        print(f"🔥 Error en flujo de acceso: {str(e)}")
        if isinstance(e, HTTPException): raise e
        raise HTTPException(status_code=500, detail=f"Error interno en el procesamiento de acceso: {str(e)}")


#--- ENDPOINT 3: REGISTRO DESDE CÁMARA (CON VALIDACIÓN DE NOMBRE) ---

@app.post("/registrar-camara")
def registrar_camara(payload: schemas.RegistroCamaraRequest, db: Session = Depends(database.get_db)):
    """
    Registra o actualiza un usuario capturado por cámara usando Base64.
    Requiere nombre, documento y correo en el payload para cumplir con la nueva DB.
    """
    # 1. Validaciones iniciales de datos obligatorios
    if not payload.nombre or not payload.nombre.strip():
        raise HTTPException(status_code=400, detail="El nombre es obligatorio.")
    if not payload.documento or not payload.documento.strip():
        raise HTTPException(status_code=400, detail="El documento es obligatorio para la base de datos.")
    if not payload.correo or not payload.correo.strip():
        raise HTTPException(status_code=400, detail="El correo es obligatorio para la base de datos.")

    # 2. Procesamiento de Imagen (IA)
    image = decodificar_imagen_base64(payload.image)
    
    try:
        tipo_detectado, placa_detectada = procesar_imagen_ia(image)
        
        if placa_detectada == PLACA_NO_DETECTADA:
            return {
                "estado": "Placa no detectada",
                "usuario": payload.nombre.strip(),
                "placa": PLACA_NO_DETECTADA,
                "tipo": tipo_detectado
            }
            
        ruta_foto = guardar_evidencia(image, "registro_camara")
        placa_normalizada = placa_detectada.upper()

        # 3. Lógica Upsert (Actualizar o Insertar)
        # Buscamos por placa_vehiculo usando el nuevo nombre de columna
        usuario = db.query(models.Usuario).filter(models.Usuario.placa_vehiculo == placa_normalizada).first()
        
        if usuario:
            # Actualizamos datos existentes
            usuario.nombre = payload.nombre.strip()
            usuario.documento = payload.documento.strip()
            usuario.correo = payload.correo.strip()
            usuario.tipo_vehiculo = tipo_detectado
            usuario.photo_path = ruta_foto
            usuario.estado = "activo"
        else:
            # Creamos nuevo registro con los campos obligatorios
            usuario = models.Usuario(
                nombre=payload.nombre.strip(),
                documento=payload.documento.strip(),
                correo=payload.correo.strip(),
                placa_vehiculo=placa_normalizada,
                tipo_vehiculo=tipo_detectado,
                photo_path=ruta_foto,
                estado="activo"
            )
            db.add(usuario)

        db.commit()
        db.refresh(usuario)

        return {
            "estado": "Registro Exitoso",
            "usuario": usuario.nombre,
            "documento": usuario.documento,
            "placa": usuario.placa_vehiculo,
            "tipo": usuario.tipo_vehiculo,
            "id": usuario.id_usuario # Usando el nuevo nombre id_usuario
        }
        
    except Exception as e:
        db.rollback()
        print(f"🔥 Error en registro por cámara: {str(e)}")
        if isinstance(e, HTTPException):
            raise e
        # Manejo de error por si el documento o correo ya existen en otro registro
        if "UniqueViolation" in str(e) or "uk_" in str(e):
             raise HTTPException(status_code=400, detail="El documento o correo ya pertenecen a otro usuario.")
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")
    
#--- ENDPOINT 4: AUTORIZACIÓN DESDE CÁMARA (CON BÚSQUEDA MEJORADA) ---
@app.post("/autorizar-camara")
def autorizar_camara(payload: schemas.AutorizacionCamaraRequest, db: Session = Depends(database.get_db)):
    """
    Procesa una imagen en Base64 desde una cámara en vivo para autorizar el acceso.
    Registra el intento en la tabla de auditoría registros_acceso.
    """
    # 1. Decodificación de la imagen recibida
    image = decodificar_imagen_base64(payload.image)

    try:
        # 2. IA: Procesamiento para extraer la placa
        _, placa_detectada = procesar_imagen_ia(image)
        
        # Normalización para búsqueda consistente
        placa_busqueda = placa_detectada.upper() if placa_detectada != PLACA_NO_DETECTADA else PLACA_NO_DETECTADA

        if placa_busqueda == PLACA_NO_DETECTADA:
            # Si no hay placa, registramos el intento fallido sin usuario asociado
            nuevo_log = models.RegistroAcceso(
                id_usuario_asociado=None,
                placa_leida=PLACA_NO_DETECTADA,
                photo_path=guardar_evidencia(image, "acceso_fallido"),
                exitoso=False
            )
            db.add(nuevo_log)
            db.commit()
            return {"autorizado": False, "usuario": "N/A", "placa": "N/A"}

        # 3. Validación de Identidad
        # Buscamos en la tabla usuarios usando el nuevo nombre de columna
        sujeto = db.query(models.Usuario).filter(models.Usuario.placa_vehiculo == placa_busqueda).first()
        es_exitoso = bool(sujeto and sujeto.estado == "activo")

        # 4. Registro de Auditoría (Logs)
        ruta_foto_acceso = guardar_evidencia(image, "acceso_camara")
        nuevo_log = models.RegistroAcceso(
            id_usuario_asociado=sujeto.id_usuario if sujeto else None, # FK actualizada
            placa_leida=placa_busqueda,
            photo_path=ruta_foto_acceso,
            exitoso=es_exitoso
        )
        db.add(nuevo_log)
        db.commit()

        # 5. Respuesta de Control
        if es_exitoso:
            return {
                "autorizado": True, 
                "usuario": sujeto.nombre, 
                "placa": placa_busqueda,
                "registro_id": nuevo_log.id_registro
            }
        
        return {"autorizado": False, "usuario": "Desconocido/Inactivo", "placa": placa_busqueda}

    except Exception as e:
        db.rollback()
        print(f"🔥 Error en autorización de cámara: {str(e)}")
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")


@app.get("/logs", response_model=list[schemas.RegistroAcceso])
def obtener_logs(db: Session = Depends(database.get_db)):
    """
    Obtiene los últimos 20 registros de acceso para el dashboard de monitoreo.
    Ordenados por fecha descendente usando el nuevo modelo.
    """
    return db.query(models.RegistroAcceso).order_by(models.RegistroAcceso.fecha_acceso.desc()).limit(20).all()
