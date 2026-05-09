import os
import cv2
import numpy as np
import datetime
import base64
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from deepface import DeepFace
from fastapi.middleware.cors import CORSMiddleware
from scipy.spatial.distance import cosine
from bson import ObjectId
from pydantic import BaseModel
import uvicorn
from ultralytics import YOLO

import db_mongo as bd_mongo

app = FastAPI(title="SRA - Microservicio Biometria Facial")
FOTOS_ROSTROS_DIR = "fotos_rostros"

if not os.path.exists(FOTOS_ROSTROS_DIR):
    os.makedirs(FOTOS_ROSTROS_DIR)

yolo_model = YOLO("yolov8n.pt")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RegistroRostroCamaraRequest(BaseModel):
    nombre: str
    image: str


class VerificarRostroCamaraRequest(BaseModel):
    image: str


def decodificar_imagen_base64(image_base64: str):
    if not image_base64 or not image_base64.strip():
        raise HTTPException(status_code=400, detail="La imagen en base64 es obligatoria")

    try:
        image_limpia = image_base64.strip()
        if "," in image_limpia:
            image_limpia = image_limpia.split(",", 1)[1]
        image_bytes = base64.b64decode(image_limpia)
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    except Exception:
        raise HTTPException(status_code=400, detail="La imagen base64 no es valida")

    if image is None:
        raise HTTPException(status_code=400, detail="No se pudo decodificar la imagen")

    return image


def guardar_foto_rostro(nombre: str, image):
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_limpio = "".join(ch if ch.isalnum() else "_" for ch in nombre.strip()) or "usuario"
    filename = f"rostro_{nombre_limpio}_{timestamp}.jpg"
    filepath = os.path.join(FOTOS_ROSTROS_DIR, filename)
    cv2.imwrite(filepath, image)
    return filepath


def detectar_persona(img):
    yolo_results = yolo_model(img)
    clases_detectadas = [yolo_model.names[int(c)] for r in yolo_results for c in r.boxes.cls]
    return "person" in clases_detectadas


def preparar_imagen_rgb(img):
    if img is None:
        raise HTTPException(status_code=400, detail={"error": "No se pudo procesar la imagen"})
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def validar_rostros_en_imagen(img):
    img_rgb = preparar_imagen_rgb(img)
    rostros = DeepFace.extract_faces(
        img_path=img_rgb,
        detector_backend="opencv",
        enforce_detection=False,
        align=True,
    )
    cantidad_rostros = len(rostros)
    print(f"[biometria] Rostros detectados: {cantidad_rostros}")
    if cantidad_rostros < 1:
        raise HTTPException(status_code=400, detail={"error": "No se detectó ningún rostro en la imagen"})
    return img_rgb, cantidad_rostros


async def verificar_rostro_en_bd(img_nueva):
    if not detectar_persona(img_nueva):
        return {
            "autorizado": False,
            "usuario": "N/A",
            "acceso": "DENEGADO",
            "mensaje": "No hay presencia humana frente a la camara",
            "distancia": 1.0,
            "confianza": 0,
        }

    img_rgb, cantidad_rostros = validar_rostros_en_imagen(img_nueva)
    results = DeepFace.represent(img_rgb, model_name="Facenet", enforce_detection=True)
    nuevo_vector = results[0]["embedding"]

    cursor = bd_mongo.collection.find({
        "$or": [
            {"activo": True},
            {"activo": {"$exists": False}}
        ]
    })
    rostros_conocidos = await cursor.to_list(length=200)

    mejor_match = None
    distancia_minima = 1.0
    umbral = 0.5

    for usuario in rostros_conocidos:
        if "vector" not in usuario:
            continue
        distancia = cosine(nuevo_vector, usuario["vector"])
        print(f"[biometria] Comparando con {usuario.get('nombre', 'N/A')}: distancia={distancia:.4f}")
        if distancia < distancia_minima:
            distancia_minima = distancia
            mejor_match = usuario

    print(f"[biometria] Rostros usados para comparar: {cantidad_rostros}")
    print(f"[biometria] Mejor distancia encontrada: {distancia_minima:.4f}")

    acceso_concedido = bool(mejor_match and distancia_minima < umbral)
    nombre_detectado = mejor_match["nombre"] if acceso_concedido else "Desconocido"
    resultado_str = "AUTORIZADO" if acceso_concedido else "DENEGADO"
    confianza = round(1 - distancia_minima, 4) if mejor_match else 0

    nuevo_log = {
        "usuario": nombre_detectado,
        "resultado": resultado_str,
        "fecha": datetime.datetime.now(),
        "confianza": confianza,
    }
    await bd_mongo.logs_col.insert_one(nuevo_log)

    return {
        "autorizado": acceso_concedido,
        "usuario": nombre_detectado if acceso_concedido else "N/A",
        "acceso": resultado_str,
        "mensaje": f"Bienvenido, {nombre_detectado}" if acceso_concedido else "Rostro no reconocido",
        "distancia": round(distancia_minima, 4),
        "confianza": confianza,
    }


@app.get("/")
def home():
    return {"servicio": "Biometria Facial", "estado": "Activo"}


@app.post("/registrar-rostro")
async def registrar_rostro(nombre: str = Form(...), file: UploadFile = File(...)):
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if not detectar_persona(img):
            raise HTTPException(status_code=400, detail="No se detecto ninguna persona en la imagen")

        img_rgb, _ = validar_rostros_en_imagen(img)
        results = DeepFace.represent(img_rgb, model_name="Facenet", enforce_detection=True)
        embedding = results[0]["embedding"]

        documento = {
            "nombre": nombre,
            "vector": embedding,
            "modelo": "Facenet",
            "fecha_registro": datetime.datetime.now(),
            "activo": True,
        }

        res = await bd_mongo.collection.insert_one(documento)

        return {
            "status": "Exito",
            "usuario": nombre,
            "id_mongo": str(res.inserted_id),
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error: {str(e)}")


@app.post("/registrar-rostro-camara")
async def registrar_rostro_camara(payload: RegistroRostroCamaraRequest):
    try:
        if not payload.nombre or not payload.nombre.strip():
            raise HTTPException(status_code=400, detail="El nombre es obligatorio")

        img = decodificar_imagen_base64(payload.image)

        if not detectar_persona(img):
            raise HTTPException(status_code=400, detail="No se detecto ninguna persona en la imagen")

        img_rgb, _ = validar_rostros_en_imagen(img)
        results = DeepFace.represent(img_rgb, model_name="Facenet", enforce_detection=True)
        embedding = results[0]["embedding"]
        path_foto = guardar_foto_rostro(payload.nombre, img)

        documento = {
            "nombre": payload.nombre.strip(),
            "vector": embedding,
            "modelo": "Facenet",
            "path_foto": path_foto,
            "fecha_registro": datetime.datetime.now(),
            "activo": True,
        }

        res = await bd_mongo.collection.insert_one(documento)

        return {
            "status": "Exito",
            "usuario": payload.nombre.strip(),
            "id_mongo": str(res.inserted_id),
            "path_foto": path_foto,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error: {str(e)}")


@app.post("/verificar-acceso")
async def verificar_acceso(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img_nueva = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        resultado = await verificar_rostro_en_bd(img_nueva)
        return {
            "acceso": resultado["acceso"],
            "usuario": resultado["usuario"] if resultado["autorizado"] else "Desconocido",
            "distancia": resultado["distancia"],
            "mensaje": "Bienvenido, " + resultado["usuario"] if resultado["autorizado"] else resultado["mensaje"],
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error en verificacion: {str(e)}")


@app.post("/verificar-rostro-camara")
async def verificar_rostro_camara(payload: VerificarRostroCamaraRequest):
    try:
        img_nueva = decodificar_imagen_base64(payload.image)
        resultado = await verificar_rostro_en_bd(img_nueva)
        return {
            "autorizado": resultado["autorizado"],
            "usuario": resultado["usuario"],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error en verificacion: {str(e)}")


@app.get("/logs")
async def obtener_logs():
    try:
        cursor = bd_mongo.logs_col.find().sort("fecha", -1).limit(20)
        logs = await cursor.to_list(length=20)

        for log in logs:
            log["_id"] = str(log["_id"])
            if isinstance(log["fecha"], datetime.datetime):
                log["fecha"] = log["fecha"].isoformat()
        return logs
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=False)
