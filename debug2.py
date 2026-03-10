import pandas as pd
df1 = pd.read_csv("archivos_base/empresas.csv", sep=";", dtype=str, encoding="utf-8-sig", nrows=5)
print("Empresas columns:", df1.columns.tolist())
df2 = pd.read_csv("archivos_base/TABLA_PAGOS_EXTERNOS.csv", sep=";", dtype=str, encoding="utf-8-sig", nrows=5)
print("Tabla columns:", df2.columns.tolist())
