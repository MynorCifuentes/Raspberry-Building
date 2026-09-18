import os
from datetime import datetime
from pathlib import Path

import pymongo
from dotenv import load_dotenv
from config import COLECCIONES

# .env vive en Backend/ (aunque se ejecute desde otra carpeta)
load_dotenv(Path(__file__).resolve().parent / ".env")
load_dotenv()


class MongoDBHandler:
    def __init__(self):
        mongo_uri = os.getenv("MONGO_URI")
        if not mongo_uri:
            raise ValueError("MONGO_URI no encontrada en .env")
        self.cliente = pymongo.MongoClient(mongo_uri)
        self.db = self.cliente["edificio_iot"]
        print("[MONGO] Conectado a MongoDB Atlas")

    def _timestamp(self):
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # lecturas
    def guardar_lectura_sensor(self, temperatura, humedad, gas, distancia, luz):
        doc = {
            "temperatura": temperatura,
            "humedad": humedad,
            "gas": gas,
            "distancia": distancia,
            "luz": luz,
            "timestamp": self._timestamp(),
        }
        self.db[COLECCIONES["lecturas"]].insert_one(doc)
        print(f"[MONGO] Lectura guardada: T:{temperatura} H:{humedad} G:{gas} D:{distancia} L:{luz}")

    # eventos
    def guardar_evento(self, tipo, descripcion, detalles=None):
        doc = {
            "tipo": tipo,
            "descripcion": descripcion,
            "timestamp": self._timestamp(),
        }
        if detalles:
            doc.update(detalles)
        self.db[COLECCIONES["eventos"]].insert_one(doc)
        print(f"[MONGO] Evento guardado: {tipo} - {descripcion}")

    def guardar_evento_puerta(self, distancia=None, estado_global="NORMAL", origen="sensor_ultrasonico"):
        detalles = {
            "estado_global": estado_global,
            "origen": origen,
        }
        if distancia is not None:
            detalles["distancia"] = distancia
        descripcion = (
            f"Apertura automatica de puerta por sensor de proximidad ({distancia} cm)"
            if distancia is not None
            else "Apertura automatica de puerta por sensor de proximidad"
        )
        self.guardar_evento("PUERTA_ABIERTA", descripcion, detalles)


    # Comandos
    def guardar_comando(self, comando, origen="dashboard"):
        doc = {
            "comando": comando,
            "origen": origen,
            "timestamp": self._timestamp(),
        }
        self.db[COLECCIONES["comandos"]].insert_one(doc)
        print(f"[MONGO] Comando guardado: {comando} (origen: {origen})")

    # arm64 
    def guardar_resultado_arm64(self, maximo, minimo, promedio, cantidad):
        doc = {
            "maximo": maximo,
            "minimo": minimo,
            "promedio": promedio,
            "cantidad": cantidad,
            "timestamp": self._timestamp(),
        }
        self.db[COLECCIONES["arm64"]].insert_one(doc)
        print(f"[MONGO] Resultado ARM64 guardado: MAX={maximo} MIN={minimo} AVG={promedio} C={cantidad}")

    # estado del sistema
    def actualizar_estado_sistema(self, estado_global, estado_puerta, estado_luces, modo_luz, estado_ventilador, estado_alarma):
        doc = {
            "estado_global": estado_global,
            "puerta": estado_puerta,
            "luces": estado_luces,
            "modo_iluminacion": modo_luz,
            "ventilador": estado_ventilador,
            "alarma": estado_alarma,
            "timestamp": self._timestamp(),
        }
        coleccion = self.db[COLECCIONES["estado_sistema"]]
        coleccion.delete_many({})
        coleccion.insert_one(doc)
        print(f"[MONGO] Estado del sistema actualizado: {estado_global}")

    def cerrar(self):
        self.cliente.close()
