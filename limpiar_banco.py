#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os

ARCHIVO_ENTRADA = "BANCO_COMPLETO.txt"
ARCHIVO_SALIDA = "BANCO_LIMPIO.txt"

# La lista VIP de códigos que nos interesan
CONCEPTOS_PERMITIDOS = ["123", "125", "127", "128"]

print("="*60)
print(f"🧹 INICIANDO LIMPIEZA DE {ARCHIVO_ENTRADA}...")
print("="*60)

if not os.path.exists(ARCHIVO_ENTRADA):
    print(f"❌ ERROR: No se encontró el archivo {ARCHIVO_ENTRADA}.")
    print("   Asegúrate de haber ejecutado el comando 'cat 386MTER* > BANCO_COMPLETO.txt'")
    exit()

lineas_guardadas = 0
lineas_descartadas = 0

with open(ARCHIVO_ENTRADA, "r", encoding="latin-1", errors="replace") as f_in, \
     open(ARCHIVO_SALIDA, "w", encoding="latin-1") as f_out:
     
    for linea in f_in:
        # Ignoramos líneas vacías, cabeceras o mal formadas
        if not linea.strip() or linea.startswith("T") or len(linea) < 32:
            continue
            
        # Extraemos el concepto (posiciones 28 a 32, quitando los ceros a la izquierda)
        concepto = linea[28:32].strip().lstrip("0")
        
        # Filtro de Aduana
        if concepto in CONCEPTOS_PERMITIDOS:
            f_out.write(linea)
            lineas_guardadas += 1
        else:
            lineas_descartadas += 1

print("✅ LIMPIEZA COMPLETADA CON ÉXITO")
print("="*60)
print(f"  📁 Archivo de entrada : {ARCHIVO_ENTRADA}")
print(f"  📁 Archivo generado   : {ARCHIVO_SALIDA}")
print(f"  🟢 Pagos Útiles (VIP) : {lineas_guardadas:,}")
print(f"  🔴 Pagos Basura       : {lineas_descartadas:,} (Descartados)")
print("="*60)