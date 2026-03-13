#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de cruce contable: MATCH EXACTO + REPARTO POR CONCEPTO + REPORTE HUÉRFANOS.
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
ARCHIVO_BARANDILLA = os.path.join(ARCHIVOS_DIR, "barandilla.csv")
ARCHIVO_SALIDA     = os.path.join(BASE_DIR, "ListadoPagos_Enriquecido.csv")
ARCHIVO_HUERFANOS  = os.path.join(BASE_DIR, "Pagos_Huerfanos_Reporte.csv")

if not os.path.exists(ARCHIVO_BARANDILLA):
    ARCHIVO_BARANDILLA = os.path.join(BASE_DIR, "barandilla.csv")

# ─────────────────────────────────────────────────────────────
# PASO 1: Parsear Archivos del Banco
# ─────────────────────────────────────────────────────────────
print("=" * 60)
print("PASO 1: Parseando archivos de texto del banco...")

dict_ancho_fijo = {}
archivos_bancarios = glob.glob(os.path.join(ARCHIVOS_DIR, "386MTER*"))

if not archivos_bancarios:
    print("  ⚠️ No se encontraron archivos 386MTER...")
else:
    for ruta_archivo in archivos_bancarios:
        with open(ruta_archivo, "r", encoding="latin-1", errors="replace") as f:
            for linea_raw in f:
                linea = linea_raw.rstrip("\r\n")
                if not linea or linea.startswith("T") or len(linea) < 32:
                    continue

                comprobante = linea[4:12].strip().lstrip('0') 
                importe_raw = linea[12:20].strip()
                concepto    = linea[28:32].strip().lstrip('0') 
                fecha_banco = linea[20:28].strip()

                try: importe = int(importe_raw) / 100.0
                except ValueError: importe = 0.0

                if comprobante:
                    if comprobante not in dict_ancho_fijo:
                        dict_ancho_fijo[comprobante] = []
                    
                    # Trackeamos si el CONCEPTO se usó, no el comprobante entero
                    dict_ancho_fijo[comprobante].append({
                        "concepto": concepto,
                        "importe": importe,
                        "fecha": fecha_banco,
                        "usado": False 
                    })

print(f"  → Total de comprobantes únicos del banco: {len(dict_ancho_fijo)}")

# ─────────────────────────────────────────────────────────────
# PASO 1.5: Extraer Periodos desde Barandilla
# ─────────────────────────────────────────────────────────────
print("\nPASO 1.5: Construyendo strings de periodo desde Barandilla...")
dict_barandilla = {}

if os.path.exists(ARCHIVO_BARANDILLA):
    with open(ARCHIVO_BARANDILLA, 'r', encoding='utf-8-sig', errors='replace') as f:
        for i, line in enumerate(f):
            if i == 0: continue
            parts = line.strip().split(';')
            if len(parts) >= 7:
                id_doc = parts[0].strip()
                ano = parts[5].strip()
                mes_raw = parts[6].strip()
                
                if id_doc and ano and mes_raw:
                    try:
                        mes = str(int(mes_raw)) # Quita ceros a la izquierda
                        periodo_str = f"{mes}-{ano}" # Armamos "1-2026"
                        dict_barandilla[id_doc] = periodo_str
                    except:
                        pass
    print(f"  → Periodos extraídos (Mapeo Exacto): {len(dict_barandilla)} IDs.")
else:
    print("  ⚠️ Archivo barandilla.csv no encontrado.")

# ─────────────────────────────────────────────────────────────
# PASO 2: Cargar CSVs y mapear el Periodo al Comprobante
# ─────────────────────────────────────────────────────────────
print("\nPASO 2: Cargando CSVs y vinculando periodos a la tabla externa...")

df_listado = pd.read_csv(ARCHIVO_LISTADO, dtype=str, encoding="latin-1", sep=";", engine="python")
df_listado.columns = df_listado.columns.str.strip().str.upper() # ¡LÍNEA VITAL RESTAURADA!
if "CUIT" in df_listado.columns: df_listado["CUIT"] = df_listado["CUIT"].str.strip().str.replace('-', '')

df_empresas = pd.read_csv(ARCHIVO_EMPRESAS, dtype=str, encoding="utf-8-sig", sep=";", engine="python")
df_empresas.columns = df_empresas.columns.str.strip().str.upper() # ¡LÍNEA VITAL RESTAURADA!
if "CUIT" in df_empresas.columns: df_empresas["CUIT"] = df_empresas["CUIT"].str.strip().str.replace('-', '')
if "NROCUENTA" in df_empresas.columns: df_empresas["NROCUENTA"] = df_empresas["NROCUENTA"].str.strip()

df_tabla = pd.read_csv(ARCHIVO_TABLA, dtype=str, encoding="utf-8-sig", sep=";", engine="python")
df_tabla.columns = df_tabla.columns.str.strip().str.upper() # ¡LÍNEA VITAL RESTAURADA!
if "NROCUENTA" in df_tabla.columns: df_tabla["NROCUENTA"] = df_tabla["NROCUENTA"].str.strip()

col_comprobante = "COMPROBANTEPAGO" if "COMPROBANTEPAGO" in df_tabla.columns else "COMPROBANTEDEPAGO"
columnas_ids = [c for c in df_tabla.columns if "IDBARANDILLA" in c]

dict_comp_periodo = {}
for idx, row in df_tabla.iterrows():
    comp = str(row.get(col_comprobante, "")).strip().lstrip('0')
    if not comp or comp == 'nan': continue
    
    periodo_asignado = ""
    for col in columnas_ids:
        valor_id = str(row.get(col, "")).strip()
        if valor_id in dict_barandilla:
            periodo_asignado = dict_barandilla[valor_id]
            break
            
    if periodo_asignado:
        dict_comp_periodo[comp] = periodo_asignado

# ─────────────────────────────────────────────────────────────
# PASO 3: Construir diccionario de estado
# ─────────────────────────────────────────────────────────────
print("PASO 3: Agrupando pagos por cuenta...")

dict_empresas = (
    df_empresas.dropna(subset=["CUIT", "NROCUENTA"])
    .drop_duplicates(subset=["CUIT"], keep="first")
    .set_index("CUIT")["NROCUENTA"].to_dict()
)

dict_comprobantes_agrupados = (
    df_tabla.dropna(subset=["NROCUENTA", col_comprobante])
    .groupby("NROCUENTA")[col_comprobante].apply(list).to_dict()
)

dict_estado_comprobantes = {}
for nrocuenta, lista_comps in dict_comprobantes_agrupados.items():
    dict_estado_comprobantes[nrocuenta] = {}
    for comp in lista_comps:
        comp_str = str(comp).strip().lstrip('0')
        pagos_banco = dict_ancho_fijo.get(comp_str, [])
        if pagos_banco:
            periodo_banco = dict_comp_periodo.get(comp_str, "")
            dict_estado_comprobantes[nrocuenta][comp_str] = {
                "pagos": pagos_banco, 
                "periodo_real": periodo_banco
            }

# ─────────────────────────────────────────────────────────────
# PASO 4: Enriquecimiento con REGLAS ESTRICTAS DE DOCUMENTO
# ─────────────────────────────────────────────────────────────
print("PASO 4: Cruzando ListadoPagos vs Barandilla (Asignación por Concepto)...")

df_listado["Monto_127_128"] = None
df_listado["Monto_Otros_Conceptos"] = None

for idx, row in df_listado.iterrows():
    cuit = str(row.get("CUIT", "")).strip()
    doc_norm = str(row.get("DOCUMENTO", "")).upper().replace(".", "").replace(" ", "")
    
    periodo_excel_raw = str(row.get("PERIODO", "")).strip() 
    periodo_excel_fmt = periodo_excel_raw
    if "-" in periodo_excel_raw:
        p_parts = periodo_excel_raw.split("-")
        if len(p_parts) == 2:
            try: periodo_excel_fmt = f"{str(int(p_parts[0]))}-{p_parts[1]}" 
            except: pass

    if not cuit or not periodo_excel_fmt: continue
    nrocuenta = dict_empresas.get(cuit)
    if not nrocuenta: continue
    
    comprobantes_empresa = dict_estado_comprobantes.get(nrocuenta, {})
    if not comprobantes_empresa: continue

    # 1. Buscar TODOS los comprobantes de la empresa que coincidan en Periodo
    comps_candidatos = []
    for comp_id, comp_data in comprobantes_empresa.items():
        if comp_data["periodo_real"] == periodo_excel_fmt:
            comps_candidatos.append((comp_id, comp_data))

    if not comps_candidatos: continue
    
    # 2. REPARTO ESTRICTO SEGÚN REGLAS DE NEGOCIO
    suma_127_128 = 0.0
    suma_otros = 0.0

    es_ley = "11544" in doc_norm
    es_digital = "DIGITAL" in doc_norm

    for comp_id, comp_elegido in comps_candidatos:
        for pago in comp_elegido["pagos"]:
            if pago["usado"]: continue # Si ya se gastó este concepto, lo salta
            
            concepto = pago["concepto"]
            importe = pago["importe"]
            
            # REGLAS:
            if concepto == "127" and es_ley:
                suma_127_128 += importe
                pago["usado"] = True
                
            elif concepto == "125" and es_ley:
                suma_otros += importe
                pago["usado"] = True
                
            elif concepto == "128" and es_digital:
                suma_127_128 += importe
                pago["usado"] = True
                
            elif concepto not in ["127", "125", "128"]:
                # Cualquier otro concepto (multas, etc) se inyecta en la fila que estemos leyendo
                suma_otros += importe
                pago["usado"] = True

    if suma_127_128 > 0: df_listado.at[idx, "Monto_127_128"] = suma_127_128
    if suma_otros > 0: df_listado.at[idx, "Monto_Otros_Conceptos"] = suma_otros


# ─────────────────────────────────────────────────────────────
# PASO 5: Generar el REPORTE DE HUÉRFANOS (Para Depurar)
# ─────────────────────────────────────────────────────────────
print("PASO 5: Recolectando pagos bancarios huérfanos...")

lista_huerfanos = []

for comp_id, pagos in dict_ancho_fijo.items():
    for pago in pagos:
        # Si un billete específico adentro del comprobante quedó SIN USAR
        if not pago["usado"]:
            periodo_asignado = dict_comp_periodo.get(comp_id, "SIN PERIODO EN BARANDILLA")
            
            motivo = ""
            if comp_id not in dict_comp_periodo:
                motivo = "No cruzó con TABLA_PAGOS_EXTERNOS o Barandilla."
            else:
                motivo = "Periodo no encontrado en ListadoPagos.csv o faltó la fila del documento correspondiente."
                
            lista_huerfanos.append({
                "COMPROBANTE": comp_id,
                "FECHA_BANCO": pago["fecha"],
                "CONCEPTO_HUERFANO": pago["concepto"],
                "IMPORTE": pago["importe"],
                "PERIODO_ASIGNADO": periodo_asignado,
                "MOTIVO": motivo
            })

df_huerfanos = pd.DataFrame(lista_huerfanos)
if not df_huerfanos.empty:
    df_huerfanos.to_csv(ARCHIVO_HUERFANOS, index=False, encoding="utf-8-sig", sep=";")


# ─────────────────────────────────────────────────────────────
# PASO 6: Exportar resultado principal
# ─────────────────────────────────────────────────────────────
print("PASO 6: Exportando resultado enriquecido...")
df_listado.to_csv(ARCHIVO_SALIDA, index=False, encoding="utf-8-sig", sep=";")

total = len(df_listado)
con_127 = df_listado["Monto_127_128"].notna().sum()
con_otros = df_listado["Monto_Otros_Conceptos"].notna().sum()

print()
print("=" * 60)
print("✅  PROCESO COMPLETADO")
print("=" * 60)
print(f"  Archivo Principal     : {ARCHIVO_SALIDA}")
print(f"  Filas procesadas      : {total:,}")
print(f"  Filas con 127/128     : {con_127:,}")
print(f"  Filas con otros pagos : {con_otros:,}")
print("-" * 60)
print(f"  Archivo de Depuración : {ARCHIVO_HUERFANOS}")
print(f"  Pagos no asociados    : {len(lista_huerfanos):,} conceptos.")
print("=" * 60)