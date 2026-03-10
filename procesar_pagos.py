#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de cruce de datos contables masivo con FILTRADO POR FECHA, PERIODO Y DOCUMENTO.
"""

import os
import glob
import pandas as pd

# ─────────────────────────────────────────────────────────────
# Rutas
# ─────────────────────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
ARCHIVOS_DIR = os.path.join(BASE_DIR, "archivos_base")

ARCHIVO_LISTADO    = os.path.join(ARCHIVOS_DIR, "ListadoPagos.csv")
ARCHIVO_EMPRESAS   = os.path.join(ARCHIVOS_DIR, "empresas.csv")
ARCHIVO_TABLA      = os.path.join(ARCHIVOS_DIR, "TABLA_PAGOS_EXTERNOS.csv")
ARCHIVO_SALIDA     = os.path.join(BASE_DIR, "ListadoPagos_Enriquecido.csv")

# ─────────────────────────────────────────────────────────────
# PASO 1: Parsear TODOS los archivos de ancho fijo
# ─────────────────────────────────────────────────────────────
print("=" * 60)
print("PASO 1: Buscando y parseando archivos de texto del banco...")

# Ahora guardamos una LISTA de pagos por cada comprobante para no mezclar conceptos
dict_ancho_fijo = {}
encoding_fijo = "latin-1"

archivos_bancarios = glob.glob(os.path.join(ARCHIVOS_DIR, "386MTER*"))

if not archivos_bancarios:
    print("  ⚠️ No se encontraron archivos 386MTER... en la carpeta archivos_base.")
else:
    for ruta_archivo in archivos_bancarios:
        nombre_archivo = os.path.basename(ruta_archivo)
        print(f"  📄 Leyendo: {nombre_archivo}...")
        
        with open(ruta_archivo, "r", encoding=encoding_fijo, errors="replace") as f:
            for linea_raw in f:
                linea = linea_raw.rstrip("\r\n")
                
                if not linea or linea.startswith("T") or len(linea) < 32:
                    continue

                comprobante      = linea[4:12].strip().lstrip('0') 
                importe_raw      = linea[12:20].strip()
                fecha_txt        = linea[20:28].strip() 
                concepto         = linea[28:32].strip().lstrip('0') 

                try:
                    importe = int(importe_raw) / 100.0
                except ValueError:
                    importe = 0.0

                if comprobante:
                    if comprobante not in dict_ancho_fijo:
                        dict_ancho_fijo[comprobante] = []
                    
                    # Guardamos el detalle exacto de CADA concepto pagado
                    dict_ancho_fijo[comprobante].append({
                        "concepto": concepto,
                        "importe": importe,
                        "fecha": fecha_txt
                    })

print(f"  → Total de comprobantes únicos procesados: {len(dict_ancho_fijo)}")


# ─────────────────────────────────────────────────────────────
# PASO 2: Cargar CSVs
# ─────────────────────────────────────────────────────────────
print("\nPASO 2: Cargando CSVs...")

df_listado = pd.read_csv(ARCHIVO_LISTADO, dtype=str, encoding="latin-1", sep=";", engine="python")
df_listado.columns = df_listado.columns.str.strip().str.upper()
if "CUIT" in df_listado.columns:
    df_listado["CUIT"] = df_listado["CUIT"].str.strip().str.replace('-', '')

df_empresas = pd.read_csv(ARCHIVO_EMPRESAS, dtype=str, encoding="utf-8-sig", sep=";", engine="python")
df_empresas.columns = df_empresas.columns.str.strip().str.upper()
if "CUIT" in df_empresas.columns:
    df_empresas["CUIT"] = df_empresas["CUIT"].str.strip().str.replace('-', '')
if "NROCUENTA" in df_empresas.columns:
    df_empresas["NROCUENTA"] = df_empresas["NROCUENTA"].str.strip()

df_tabla = pd.read_csv(ARCHIVO_TABLA, dtype=str, encoding="utf-8-sig", sep=";", engine="python")
df_tabla.columns = df_tabla.columns.str.strip().str.upper()
col_comprobante = "COMPROBANTEPAGO" if "COMPROBANTEPAGO" in df_tabla.columns else "COMPROBANTEDEPAGO"

if "NROCUENTA" in df_tabla.columns:
    df_tabla["NROCUENTA"] = df_tabla["NROCUENTA"].str.strip()
if col_comprobante in df_tabla.columns:
    df_tabla[col_comprobante] = df_tabla[col_comprobante].str.strip().str.lstrip('0')


# ─────────────────────────────────────────────────────────────
# PASO 3: Construir diccionarios de búsqueda en memoria
# ─────────────────────────────────────────────────────────────
print("PASO 3: Construyendo diccionarios de búsqueda...")

dict_empresas = (
    df_empresas.dropna(subset=["CUIT", "NROCUENTA"])
    .drop_duplicates(subset=["CUIT"], keep="first")
    .set_index("CUIT")["NROCUENTA"].to_dict()
)

dict_comprobantes = (
    df_tabla.dropna(subset=["NROCUENTA", col_comprobante])
    .groupby("NROCUENTA")[col_comprobante].apply(list).to_dict()
)


# ─────────────────────────────────────────────────────────────
# PASO 4: Función de enriquecimiento con Filtro Doc y Fecha
# ─────────────────────────────────────────────────────────────
print("PASO 4: Cruzando datos con validación temporal y de documento...")

def enriquecer(row):
    cuit = str(row.get("CUIT", "")).strip() if pd.notna(row.get("CUIT")) else ""
    fecha_pago_raw = str(row.get("FECHA DE PAGO", "")).strip().split(" ")[0] if pd.notna(row.get("FECHA DE PAGO")) else ""
    periodo_raw = str(row.get("PERIODO", "")).strip() if pd.notna(row.get("PERIODO")) else ""
    
    # Extraemos el Documento de la fila para hacer el match inteligente
    documento = str(row.get("DOCUMENTO", "")).strip().upper() if pd.notna(row.get("DOCUMENTO")) else ""

    # Damos vuelta la fecha y periodo para comparar
    fecha_listado_fmt = ""
    if "/" in fecha_pago_raw:
        partes = fecha_pago_raw.split("/")
        if len(partes) == 3: fecha_listado_fmt = f"{partes[2]}{partes[1].zfill(2)}{partes[0].zfill(2)}"
    elif "-" in fecha_pago_raw:
        partes = fecha_pago_raw.split("-")
        if len(partes) == 3: fecha_listado_fmt = f"{partes[2]}{partes[1].zfill(2)}{partes[0].zfill(2)}"

    periodo_fmt = ""
    if "-" in periodo_raw:
        p_parts = periodo_raw.split("-")
        if len(p_parts) == 2: periodo_fmt = f"{p_parts[1]}{p_parts[0].zfill(2)}"
    elif "/" in periodo_raw:
        p_parts = periodo_raw.split("/")
        if len(p_parts) == 2: periodo_fmt = f"{p_parts[1]}{p_parts[0].zfill(2)}"

    if not cuit: return pd.Series({"Monto_127_128": None, "Monto_Otros_Conceptos": None})
    nrocuenta = dict_empresas.get(cuit)
    if not nrocuenta: return pd.Series({"Monto_127_128": None, "Monto_Otros_Conceptos": None})
    lista_comprobantes = dict_comprobantes.get(nrocuenta, [])
    if not lista_comprobantes: return pd.Series({"Monto_127_128": None, "Monto_Otros_Conceptos": None})

    suma_127 = 0.0
    suma_otros = 0.0

    # Analizamos todos los pagos de la empresa
    for comp in lista_comprobantes:
        pagos_banco = dict_ancho_fijo.get(comp.strip(), [])
        
        for pago in pagos_banco:
            fecha_banco = pago["fecha"]
            concepto = pago["concepto"]
            importe = pago["importe"]
            
            # 1. Match Temporal
            es_match_temporal = False
            if fecha_listado_fmt and fecha_banco == fecha_listado_fmt:
                es_match_temporal = True
            elif periodo_fmt and fecha_banco.startswith(periodo_fmt):
                es_match_temporal = True

            # 2. Match por Documento (Reparto Inteligente)
            if es_match_temporal:
                es_match_doc = False
                
                # Reglas de negocio que me pediste:
                if concepto == "127" and "11.544" in documento:
                    es_match_doc = True
                elif concepto == "128" and "DIGITAL" in documento:
                    es_match_doc = True
                elif concepto == "125" and "11.544" in documento:
                    es_match_doc = True
                elif concepto not in ["127", "128", "125"]:
                    # Los demás conceptos (multas, intereses, etc) pasan a la fila siempre y cuando 
                    # el match de fecha sea exitoso (puedes agregar más reglas si lo necesitas luego)
                    es_match_doc = True

                # Si todo cuadra, repartimos la plata a su caja
                if es_match_doc:
                    if concepto in ["127", "128"]:
                        suma_127 += importe
                    else:
                        suma_otros += importe

    m127 = suma_127 if suma_127 > 0 else None
    m_otros = suma_otros if suma_otros > 0 else None

    return pd.Series({
        "Monto_127_128": m127,
        "Monto_Otros_Conceptos": m_otros,
    })

nuevas_cols = df_listado.apply(enriquecer, axis=1)
df_resultado = pd.concat([df_listado, nuevas_cols], axis=1)


# ─────────────────────────────────────────────────────────────
# PASO 5: Exportar resultado
# ─────────────────────────────────────────────────────────────
print("PASO 5: Exportando resultado...")
df_resultado.to_csv(ARCHIVO_SALIDA, index=False, encoding="utf-8-sig", sep=";")

total = len(df_resultado)
con_127 = df_resultado["Monto_127_128"].notna().sum()
con_otros = df_resultado["Monto_Otros_Conceptos"].notna().sum()

print()
print("=" * 60)
print("✅  PROCESO COMPLETADO")
print("=" * 60)
print(f"  Archivo de salida     : {ARCHIVO_SALIDA}")
print(f"  Total de filas        : {total:,}")
print(f"  Filas con 127/128     : {con_127:,}")
print(f"  Filas con otros pagos : {con_otros:,}")
print("=" * 60)