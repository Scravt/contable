import pandas as pd

def normalizar_fecha(fecha_str):
    """Convierte cualquier fecha DD/MM/YYYY o YYYY-MM-DD a YYYYMMDD del banco."""
    if not fecha_str or pd.isna(fecha_str): return ""
    fecha_str = str(fecha_str).split(" ")[0].strip()
    
    if "/" in fecha_str:
        p = fecha_str.split("/")
        if len(p) == 3: return f"{p[2]}{p[1].zfill(2)}{p[0].zfill(2)}"
    elif "-" in fecha_str:
        p = fecha_str.split("-")
        if len(p) == 3:
            if len(p[0]) == 4: return f"{p[0]}{p[1].zfill(2)}{p[2].zfill(2)}" # YYYY-MM-DD
            else: return f"{p[2]}{p[1].zfill(2)}{p[0].zfill(2)}" # DD-MM-YYYY
    return ""

def construir_diccionarios(df_empresas, df_tabla, col_comprobante, dict_ancho_fijo):
    print("PASO 3: Construyendo diccionarios de búsqueda y estado...")
    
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
            comp_str = comp.strip()
            pagos_banco = dict_ancho_fijo.get(comp_str, [])
            if pagos_banco:
                dict_estado_comprobantes[nrocuenta][comp_str] = {
                    "usado": False,
                    "pagos": pagos_banco
                }
                
    return dict_empresas, dict_estado_comprobantes

def enriquecer_pagos(df_listado, dict_empresas, dict_estado_comprobantes):
    print("PASO 4: Cruzando datos (asignación por fecha + documento)...")
    
    df_listado["Monto_127_128"] = None
    df_listado["Monto_Otros_Conceptos"] = None
    
    for idx, row in df_listado.iterrows():
        cuit = str(row.get("CUIT", "")).strip()
        fecha_banco_necesaria = normalizar_fecha(row.get("FECHA DE PAGO", ""))
        
        doc_norm = str(row.get("DOCUMENTO", "")).upper().replace(".", "").replace(" ", "")

        if not cuit or not fecha_banco_necesaria: continue

        nrocuenta = dict_empresas.get(cuit)
        if not nrocuenta: continue
        
        comprobantes_empresa = dict_estado_comprobantes.get(nrocuenta, {})
        if not comprobantes_empresa: continue

        comps_candidatos = []
        for comp_id, comp_data in comprobantes_empresa.items():
            if not comp_data["usado"] and comp_data["pagos"][0]["fecha"] == fecha_banco_necesaria:
                comps_candidatos.append((comp_id, comp_data))

        if not comps_candidatos: continue

        comp_id, comp_elegido = comps_candidatos[0]

        suma_127 = 0.0
        suma_otros = 0.0
        hubo_reparto_real = False

        for pago in comp_elegido["pagos"]:
            concepto = pago["concepto"]
            importe = pago["importe"]
            
            if concepto in ["127", "125"] and "11544" in doc_norm:
                if concepto == "127": suma_127 += importe
                else: suma_otros += importe
                hubo_reparto_real = True
                
            elif concepto == "128" and "DIGITAL" in doc_norm:
                suma_127 += importe
                hubo_reparto_real = True
                
            elif concepto not in ["127", "128", "125"]:
                suma_otros += importe
                hubo_reparto_real = True

        if hubo_reparto_real:
            comp_elegido["usado"] = True 
            if suma_127 > 0: 
                df_listado.at[idx, "Monto_127_128"] = suma_127
            if suma_otros > 0: 
                df_listado.at[idx, "Monto_Otros_Conceptos"] = suma_otros
                
    return df_listado
