import os
import glob
import pandas as pd

def parsear_archivos_banco(archivos_dir):
    print("=" * 60)
    print("PASO 1: Buscando y parseando archivos de texto del banco...")
    
    dict_ancho_fijo = {}
    encoding_fijo = "latin-1"
    
    archivos_bancarios = glob.glob(os.path.join(archivos_dir, "386MTER*"))
    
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
                        
                        dict_ancho_fijo[comprobante].append({
                            "concepto": concepto,
                            "importe": importe,
                            "fecha": fecha_txt
                        })

    print(f"  → Total de comprobantes únicos procesados: {len(dict_ancho_fijo)}")
    return dict_ancho_fijo


def cargar_csvs(archivo_listado, archivo_empresas, archivo_tabla):
    print("\nPASO 2: Cargando CSVs...")
    
    df_listado = pd.read_csv(archivo_listado, dtype=str, encoding="latin-1", sep=";", engine="python")
    df_listado.columns = df_listado.columns.str.strip().str.upper()
    if "CUIT" in df_listado.columns:
        df_listado["CUIT"] = df_listado["CUIT"].str.strip().str.replace('-', '')
    
    df_empresas = pd.read_csv(archivo_empresas, dtype=str, encoding="utf-8-sig", sep=";", engine="python")
    df_empresas.columns = df_empresas.columns.str.strip().str.upper()
    if "CUIT" in df_empresas.columns:
        df_empresas["CUIT"] = df_empresas["CUIT"].str.strip().str.replace('-', '')
    if "NROCUENTA" in df_empresas.columns:
        df_empresas["NROCUENTA"] = df_empresas["NROCUENTA"].str.strip()
    
    df_tabla = pd.read_csv(archivo_tabla, dtype=str, encoding="utf-8-sig", sep=";", engine="python")
    df_tabla.columns = df_tabla.columns.str.strip().str.upper()
    col_comprobante = "COMPROBANTEPAGO" if "COMPROBANTEPAGO" in df_tabla.columns else "COMPROBANTEDEPAGO"
    
    if "NROCUENTA" in df_tabla.columns:
        df_tabla["NROCUENTA"] = df_tabla["NROCUENTA"].str.strip()
    if col_comprobante in df_tabla.columns:
        df_tabla[col_comprobante] = df_tabla[col_comprobante].str.strip().str.lstrip('0')
        
    return df_listado, df_empresas, df_tabla, col_comprobante
