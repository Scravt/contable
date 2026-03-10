# Contexto del Proyecto
Eres un agente experto en ingeniería de datos. Tu objetivo es crear un script (preferentemente usando Python con Pandas o Node.js) para procesar, cruzar y enriquecer datos provenientes de 4 archivos distintos (3 CSV/Excel y 1 de texto plano de ancho fijo).

El resultado final debe ser un nuevo archivo basado en el archivo de origen (`ListadoPagos.csv`), al cual se le añadirán dos columnas nuevas con información cruzada de los otros archivos.

## 📁 Archivos de Entrada y Estructura Requerida

**IMPORTANTE:** Todos los archivos de entrada se encuentran ubicados dentro de la carpeta local `./archivos_base/`.

1. **archivos_base/ListadoPagos.csv (Archivo Base)**
   - **Rol:** Es el origen del flujo. Es el archivo que debe ser enriquecido.
   - **Dato clave a extraer:** `CUIT` (para buscar la empresa).

2. **archivos_base/empresas.csv**
   - **Rol:** Tabla diccionario para obtener el número de cuenta.
   - **Datos a extraer:** `CUIT` (llave de búsqueda), `NROCUENTA` (dato objetivo) y `RAZON` (opcional/referencia).

3. **archivos_base/TABLA_PAGOS_EXTERNOS.csv**
   - **Rol:** Tabla puente entre la cuenta y el comprobante.
   - **Datos a extraer:** `NROCUENTA` (llave de búsqueda) y `COMPROBANTEPAGO` (dato objetivo).

4. **archivos_base/386MTER020126.102 (Texto Plano de Ancho Fijo)**
   - **Rol:** Origen de los montos económicos.
   - **Reglas de Parseo (Ancho Fijo / Posiciones documentadas en base 1):**
     - `convenio`: posiciones 1-4 (longitud 4)
     - `comprobante`: posiciones 5-12 (longitud 8) -> *Llave de búsqueda (match con COMPROBANTEPAGO)*
     - `importe`: posiciones 13-20 (longitud 8) -> *Dato a extraer*
     - `vencimiento`: posiciones 21-28 (longitud 8)
     - `concepto`: posiciones 29-32 (longitud 4) -> *Filtro clave (127 o 128)*
     - `subconcepto`: posiciones 33-36 (longitud 4)
     - `cliente`: posiciones 37-40 (longitud 4)
     - `dig_verificador`: posiciones 41-42 (longitud 2)
   - *Nota para el script:* Ten en cuenta la conversión de índices (0-based vs 1-based) al hacer los substrings según el lenguaje que utilices. Ejemplo en JS/Python: el comprobante va del índice 4 al 12. 

## 🔄 Lógica de Negocio y Flujo de Cruce (Data Flow)

Por cada fila en el archivo **ListadoPagos.csv**, ejecuta el siguiente recorrido:

1. **Paso 1:** Tomar el valor del `CUIT` original.
2. **Paso 2:** Buscar ese `CUIT` en **empresas.csv** y obtener el `NROCUENTA`.
3. **Paso 3:** Con ese `NROCUENTA`, buscar en **TABLA_PAGOS_EXTERNOS.csv** y obtener el `COMPROBANTEPAGO`.
4. **Paso 4:** Buscar ese `COMPROBANTEPAGO` dentro del archivo de texto plano **386MTER020126.102** (buscando coincidencias en la columna parseada de `comprobante`).
5. **Paso 5:** Si la fila coincidente en el texto plano tiene un `concepto` igual a `0127`, `127`, `0128` o `128` (manejar posibles ceros a la izquierda), extraer el valor numérico del `importe`.

## 📤 Salida Esperada (Output)

Generar un archivo `ListadoPagos_Enriquecido.csv` en la raíz del proyecto (fuera de la carpeta `archivos_base`) que contenga todas las columnas originales más dos columnas nuevas al final:
- `Concepto_Pagos`: Indicará el código encontrado (127 o 128) o quedará vacío si no aplica.
- `Monto_Pagado`: Contendrá el `importe` extraído del texto plano. Si el flujo se rompe (no se encontró CUIT o no hubo match de comprobante), esta columna queda vacía o en 0.

## ⚙️ Restricciones Técnicas
- **Método:** Usa el enfoque más eficiente (DataFrames en memoria o Base de Datos temporal).
- **Sanitización Estricta:** Limpia espacios en blanco (`trim`/`strip`) al extraer las cadenas de ancho fijo.
- **Tipado Fuerte:** Trata los CUITs, Cuentas y Comprobantes estrictamente como `Strings` (textos) durante el cruce para evitar que el motor elimine los ceros a la izquierda de forma automática.
- **Formato de Importe:** Ten en cuenta que en estos sistemas mainframe, los últimos 2 dígitos del importe (posiciones 19 y 20) suelen representar los centavos. Convierte el string a un número decimal flotante adecuado.