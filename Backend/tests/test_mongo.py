import os
import pymongo
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")

try:
    cliente = pymongo.MongoClient(MONGO_URI)

    db = cliente["edificio_iot"]

    coleccion_eventos = db["events"]

    evento_prueba = {
        "tipo": "INICIO_SISTEMA",
        "descripcion": "Prueba de conexión",
        "estado_global": "NORMAL",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    resultado = coleccion_eventos.insert_one(evento_prueba)
    
    print("¡Conexión exitosa a la base de datos!")
    print(f"Dato guardado correctamente con el ID: {resultado.inserted_id}")
    
except Exception as e:
    print("Hubo un error al conectar con MongoDB Atlas:")
    print(e)