from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

# Cambiamos 'localhost:5433' por 'db_placas:5432'
# db_placas es el nombre del servicio en el docker-compose.yml
##SQLALCHEMY_DATABASE_URL = os.getenv(
    ##"DATABASE_URL", 
    ##"postgresql://postgres:admin123@db_placas:5432/reconocimiento_db"
##)

# Para trabajar local (venv) apuntando al contenedor de Docker:
SQLALCHEMY_DATABASE_URL = "postgresql://postgres:admin123@localhost:5433/reconocimiento_db"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()