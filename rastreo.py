import pandas as pd
import glob
import os

ARCHIVOS_DIR = "archivos_base"
CUIT_PRUEBA = "33709479739"
PERIODO_EXCEL = "1-2026"

print("="*60)
print(f"🔍 RASTREO LÁSER: CUIT {CUIT_PRUEBA}")
print("="*60)

# 1. EMPRESAS
df_empresas = pd.read_csv(f"{ARCHIVOS_DIR}/empresas.csv", sep=";", dtype=str)
df_empresas.columns = df_empresas.columns.str.strip().str.upper()
if "CUIT" in df_empresas.columns: df_empresas["CUIT"] = df_empresas["CUIT"].str.strip().str.replace("-", "")

cuenta = None
filtro_emp = df_empresas[df_empresas["CUIT"] == CUIT_PRUEBA]
if not filtro_emp.empty:
    cuenta = str(filtro_emp.iloc[0].get("NROCUENTA", "")).strip()
    print(f"✅ PASO 1 (Empresas): CUIT {CUIT_PRUEBA} encontrado. NROCUENTA = {cuenta}")
else:
    print(f"❌ PASO 1 (Empresas): CUIT {CUIT_PRUEBA} NO ENCONTRADO en empresas.csv.")

# 2. TABLA PAGOS EXTERNOS
df_tabla = pd.read_csv(f"{ARCHIVOS_DIR}/TABLA_PAGOS_EXTERNOS.csv", sep=";", dtype=str)
df_tabla.columns = df_tabla.columns.str.strip().str.upper()
print(f"\n📋 Columnas detectadas en TABLA_PAGOS_EXTERNOS:\n   {list(df_tabla.columns)}")

if cuenta:
    filtro_tabla = df_tabla[df_tabla.get("NROCUENTA", df_tabla.iloc[:,0]).astype(str).str.strip() == cuenta]
    if not filtro_tabla.empty:
        print(f"✅ PASO 2 (Tabla): NROCUENTA {cuenta} encontrada en TABLA_PAGOS_EXTERNOS. ({len(filtro_tabla)} registros)")
        print("\n   Muestra de los primeros 2 registros de esta cuenta en la Tabla:")
        for idx, row in filtro_tabla.head(2).iterrows():
            print(f"   -> {row.to_dict()}")
    else:
        print(f"❌ PASO 2 (Tabla): NROCUENTA {cuenta} NO TIENE PAGOS en TABLA_PAGOS_EXTERNOS.")

# 3. BARANDILLA
print("\n📂 Muestra de cómo lee Barandilla:")
if os.path.exists(f"{ARCHIVOS_DIR}/barandilla.csv"):
    with open(f"{ARCHIVOS_DIR}/barandilla.csv", 'r', encoding='utf-8-sig', errors='replace') as f:
        lineas = f.readlines()
        print(f"   Cabecera: {lineas[0].strip()}")
        print(f"   Fila 1:   {lineas[1].strip()}")
else:
    print("   ❌ No se encontró barandilla.csv")

print("="*60)