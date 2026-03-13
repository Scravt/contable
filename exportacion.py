def exportar_resultado(df_listado, archivo_salida):
    print("PASO 5: Exportando resultado...")
    df_listado.to_csv(archivo_salida, index=False, encoding="utf-8-sig", sep=";")

    total = len(df_listado)
    con_127 = df_listado["Monto_127_128"].notna().sum()
    con_otros = df_listado["Monto_Otros_Conceptos"].notna().sum()

    print()
    print("=" * 60)
    print("✅  PROCESO COMPLETADO")
    print("=" * 60)
    print(f"  Archivo de salida     : {archivo_salida}")
    print(f"  Total de filas        : {total:,}")
    print(f"  Filas con 127/128     : {con_127:,}")
    print(f"  Filas con otros pagos : {con_otros:,}")
    print("=" * 60)
