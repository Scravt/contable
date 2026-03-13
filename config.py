import os

BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
ARCHIVOS_DIR = os.path.join(BASE_DIR, "archivos_base")

ARCHIVO_LISTADO    = os.path.join(ARCHIVOS_DIR, "ListadoPagos.csv")
ARCHIVO_EMPRESAS   = os.path.join(ARCHIVOS_DIR, "empresas.csv")
ARCHIVO_TABLA      = os.path.join(ARCHIVOS_DIR, "TABLA_PAGOS_EXTERNOS.csv")
ARCHIVO_SALIDA     = os.path.join(BASE_DIR, "ListadoPagos_Enriquecido.csv")
