from motor.motor_asyncio import AsyncIOMotorClient
import os

# Si DATABASE_URL está en el entorno (Docker), la usa. Si no, usa localhost (Local).
##MONGO_URL = os.getenv("MONGO_URL", "mongodb://db_rostros:27017/")

# Por esto (para que funcione en tu PC):
MONGO_URL = "mongodb://localhost:27017"

client = AsyncIOMotorClient(MONGO_URL)
db = client.reconocimiento_db

# Colecciones
collection = db.rostros
logs_col = db.logs_acceso