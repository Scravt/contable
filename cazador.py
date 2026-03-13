import pandas as pd

COMP = "577103"
DIR = "archivos_base"

print("="*60)
print(f"🎯 RASTREANDO EL HUÉRFANO: {COMP}")
print("="*60)

try:
    # 1. Buscar en BD
    df_tabla = pd.read_csv(f"{DIR}/TABLA_PAGOS_EXTERNOS.csv", sep=";", dtype=str)
    df_tabla.columns = df_tabla.columns.str.strip().str.upper()
    col_comp = "COMPROBANTEPAGO" if "COMPROBANTEPAGO" in df_tabla.columns else "COMPROBANTEDEPAGO"
    
    fila_tabla = df_tabla[df_tabla[col_comp].str.contains(COMP, na=False)]
    if fila_tabla.empty:
        print("❌ No está en la TABLA_PAGOS_EXTERNOS.")
        exit()
        
    cuenta = str(fila_tabla.iloc[0].get("NROCUENTA", "")).strip()
    print(f"1️⃣ El comprobante está en la BD y pertenece a la CUENTA: {cuenta}")
    
    # 2. Buscar CUIT
    df_emp = pd.read_csv(f"{DIR}/empresas.csv", sep=";", dtype=str)
    df_emp.columns = df_emp.columns.str.strip().str.upper()
    fila_emp = df_emp[df_emp["NROCUENTA"].str.strip() == cuenta]
    if fila_emp.empty:
        print(f"2️⃣ ❌ ERROR: La cuenta {cuenta} NO EXISTE en empresas.csv")
        exit()
        
    cuit = str(fila_emp.iloc[0].get("CUIT", "")).strip().replace("-", "")
    print(f"2️⃣ La cuenta pertenece al CUIT: {cuit}")
    
    # 3. Buscar en Excel
    df_list = pd.read_csv(f"{DIR}/ListadoPagos.csv", sep=";", dtype=str, encoding="latin-1")
    df_list.columns = df_list.columns.str.strip().str.upper()
    col_doc = next((c for c in df_list.columns if "DOC" in c.upper()), "DOCUMENTO")
    
    df_list["CUIT"] = df_list["CUIT"].astype(str).str.replace("-", "").str.strip()
    filas_excel = df_list[(df_list["CUIT"] == cuit) & (df_list["PERIODO"].str.contains("1-2026|01-2026", na=False))]
    
    print(f"\n3️⃣ Buscando CUIT {cuit} y PERIODO 1-2026 en tu ListadoPagos.csv...")
    if filas_excel.empty:
        print("   🚨 ¡ATRAPADO! NO HAY NINGUNA FILA para esta empresa en ese periodo en tu Excel.")
        print("   Por eso quedó huérfano. Debes agregarle la fila de pago a la empresa.")
    else:
        print(f"   ✅ Se encontraron {len(filas_excel)} filas. Revisemos la columna Documentos:")
        for idx, r in filas_excel.iterrows():
            doc = str(r.get(col_doc, ""))
            print(f"      - Fila Excel {idx+2}: Documento = '{doc}'")
        print("\n   👉 CONCLUSIÓN: Como el concepto 125 es de la Ley, si en ninguna de esas filas dice '11.544', el código se niega a cruzarlo para no ensuciar la contabilidad.")

except Exception as e:
    print(f"Error: {e}")