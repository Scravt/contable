import os
import glob
import pandas as pd

ARCHIVOS_DIR = "archivos_base"

print("="*60)
print("🔍 INICIANDO ANÁLISIS FORENSE DE DATOS")
print("="*60)

# 1. Banco
dict_ancho_fijo = {}
for r in glob.glob(f"{ARCHIVOS_DIR}/386MTER*"):
    with open(r, "r", encoding="latin-1", errors="replace") as f:
        for l in f:
            l = l.rstrip("\r\n")
            if not l or l.startswith("T") or len(l) < 32: continue
            comp = l[4:12].strip().lstrip('0') 
            if comp not in dict_ancho_fijo: dict_ancho_fijo[comp] = []
            dict_ancho_fijo[comp].append(l[28:32].strip().lstrip('0'))

# 2. Barandilla
dict_bar = {}
with open(f"{ARCHIVOS_DIR}/barandilla.csv", 'r', encoding='utf-8-sig', errors='replace') as f:
    for i, l in enumerate(f):
        if i == 0: continue
        p = l.strip().split(';')
        if len(p) >= 7 and p[5].strip() and p[6].strip():
            try:
                mes = str(int(p[6].strip()))
                dict_bar[p[1].strip()] = f"{mes}-{p[5].strip()}" # Formato M-YYYY
            except: pass

# 3. Tabla Externa
df_t = pd.read_csv(f"{ARCHIVOS_DIR}/TABLA_PAGOS_EXTERNOS.csv", sep=";", dtype=str)
df_t.columns = df_t.columns.str.strip().str.upper()
col_c = "COMPROBANTEPAGO" if "COMPROBANTEPAGO" in df_t.columns else "COMPROBANTEDEPAGO"

mapa_cuenta_comps = {}
for _, row in df_t.iterrows():
    c = str(row.get(col_c, "")).strip().lstrip('0')
    if not c or c == 'nan': continue
    cta = str(row.get("NROCUENTA", "")).strip()
    id_doc = str(row.get("IDBARANDILLADOCUMENTO", "")).strip()
    
    per = dict_bar.get(id_doc, "SIN BARANDILLA")
    if cta != 'nan':
        if cta not in mapa_cuenta_comps: mapa_cuenta_comps[cta] = []
        mapa_cuenta_comps[cta].append({"comp": c, "periodo": per, "iddoc": id_doc})

# 4. Listado y Empresas
df_l = pd.read_csv(f"{ARCHIVOS_DIR}/ListadoPagos.csv", sep=";", dtype=str)
df_l.columns = df_l.columns.str.strip().str.upper()
df_e = pd.read_csv(f"{ARCHIVOS_DIR}/empresas.csv", sep=";", dtype=str)
df_e.columns = df_e.columns.str.strip().str.upper()
dict_emp = df_e.dropna(subset=["CUIT"]).set_index("CUIT")["NROCUENTA"].to_dict()

# Analizar
casos_mostrados = 0

for idx, row in df_l.iterrows():
    cuit = str(row.get("CUIT", "")).strip().replace('-', '')
    per_raw = str(row.get("PERIODO", "")).strip()
    
    per_fmt = per_raw
    if "-" in per_raw:
        pts = per_raw.split("-")
        if len(pts) == 2:
            try: per_fmt = f"{int(pts[0])}-{pts[1]}"
            except: pass
            
    nrocuenta = dict_emp.get(cuit)
    if not nrocuenta: continue
    
    comps_tabla = mapa_cuenta_comps.get(nrocuenta, [])
    if not comps_tabla: continue
    
    # ¡Encontramos una fila del Excel que debería cruzar!
    print(f"\n👉 EXCEL FILA {idx+1} | CUIT: {cuit} | CUENTA: {nrocuenta} | PERIODO ESPERADO: [{per_fmt}]")
    
    hay_banco = False
    for c_info in comps_tabla:
        comp = c_info["comp"]
        per_bar = c_info["periodo"]
        en_banco = comp in dict_ancho_fijo
        conceptos = dict_ancho_fijo.get(comp, []) if en_banco else "NO EXISTE EN LOS TXT DE ENERO"
        
        if en_banco: hay_banco = True
        print(f"   - Comprobante en Tabla: [{comp}] -> ID Barandilla: [{c_info['iddoc']}] -> Periodo Asignado: [{per_bar}]")
        print(f"     ¿Está en Banco?: {en_banco} | Conceptos: {conceptos}")
        
    if not hay_banco:
        print("   ❌ FALLO: La empresa tiene pagos registrados en la BD, pero ninguno de esos números de comprobante existe en los archivos .102 del banco que subiste.")
        
    casos_mostrados += 1
    if casos_mostrados >= 3: break

print("\n" + "="*60)