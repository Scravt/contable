#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de cruce de datos contables masivo con FILTRADO POR FECHA, PERIODO Y DOCUMENTO.
Punto de entrada principal refactorizado.
"""

from config import ARCHIVOS_DIR, ARCHIVO_LISTADO, ARCHIVO_EMPRESAS, ARCHIVO_TABLA, ARCHIVO_SALIDA
from lectura_datos import parsear_archivos_banco, cargar_csvs
from procesamiento import construir_diccionarios, enriquecer_pagos
from exportacion import exportar_resultado

def main():
    # 1. Parsear archivos de banco
    dict_ancho_fijo = parsear_archivos_banco(ARCHIVOS_DIR)
    
    # 2. Cargar CSVs
    df_listado, df_empresas, df_tabla, col_comprobante = cargar_csvs(
        ARCHIVO_LISTADO, 
        ARCHIVO_EMPRESAS, 
        ARCHIVO_TABLA
    )
    
    # 3. Construir diccionarios
    dict_empresas, dict_estado_comprobantes = construir_diccionarios(
        df_empresas, 
        df_tabla, 
        col_comprobante, 
        dict_ancho_fijo
    )
    
    # 4. Cruzar datos
    df_listado_enriquecido = enriquecer_pagos(df_listado, dict_empresas, dict_estado_comprobantes)
    
    # 5. Exportar resultado
    exportar_resultado(df_listado_enriquecido, ARCHIVO_SALIDA)

if __name__ == "__main__":
    main()