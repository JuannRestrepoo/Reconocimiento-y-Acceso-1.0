import os
import cv2
import numpy as np
import datetime
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from deepface import DeepFace
from fastapi.middleware.cors import CORSMiddleware
from scipy.spatial.distance import cosine
from bson import ObjectId

# Importamos la conexión desde el archivo nuevo
import db_mongo as bd_mongo

app = FastAPI(title="SRA - Microservicio Biometría Facial")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"servicio": "Biometría Facial", "estado": "Activo"}

@app.post("/registrar-rostro")
async def registrar_rostro(nombre: str = Form(...), file: UploadFile = File(...)):
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        results = DeepFace.represent(img, model_name="Facenet", enforce_detection=True)
        embedding = results[0]["embedding"]

        documento = {
            "nombre": nombre,
            "vector": embedding,
            "modelo": "Facenet"
        }
        
        # Usamos bd_mongo.collection
        res = await bd_mongo.collection.insert_one(documento)
        
        return {
            "status": "Éxito",
            "usuario": nombre,
            "id_mongo": str(res.inserted_id)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error: {str(e)}")

@app.post("/verificar-acceso")
async def verificar_acceso(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img_nueva = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        results = DeepFace.represent(img_nueva, model_name="Facenet", enforce_detection=True)
        nuevo_vector = results[0]["embedding"]

        # Traer rostros conocidos
        cursor = bd_mongo.collection.find({})
        rostros_conocidos = await cursor.to_list(length=100)

        mejor_match = None
        distancia_minima = 1.0
        UMBRAL = 0.4 

        for usuario in rostros_conocidos:
            distancia = cosine(nuevo_vector, usuario["vector"])
            if distancia < distancia_minima:
                distancia_minima = distancia
                mejor_match = usuario

        # Lógica de decisión
        acceso_concedido = mejor_match and distancia_minima < UMBRAL
        nombre_detectado = mejor_match["nombre"] if acceso_concedido else "Desconocido"
        resultado_str = "AUTORIZADO" if acceso_concedido else "DENEGADO"

        # --- REGISTRAR LOG EN MONGODB ---
        nuevo_log = {
            "usuario": nombre_detectado,
            "resultado": resultado_str,
            "fecha": datetime.datetime.now(),
            "confianza": round(1 - distancia_minima, 4) if mejor_match else 0
        }
        await bd_mongo.logs_col.insert_one(nuevo_log)
        # --------------------------------

        return {
            "acceso": resultado_str,
            "usuario": nombre_detectado,
            "distancia": round(distancia_minima, 4),
            "mensaje": f"Bienvenido, {nombre_detectado}" if acceso_concedido else "Rostro no reconocido"
        }

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error en verificación: {str(e)}")

@app.get("/logs")
async def obtener_logs():
    try:
        # Consultamos los últimos 20 logs de acceso
        cursor = bd_mongo.logs_col.find().sort("fecha", -1).limit(20)
        logs = await cursor.to_list(length=20)
        
        for log in logs:
            log["_id"] = str(log["_id"])
            if isinstance(log["fecha"], datetime.datetime):
                log["fecha"] = log["fecha"].isoformat()
        return logs
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))