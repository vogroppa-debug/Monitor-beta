import os
import ssl
import urllib.request
import pandas as pd

def download_and_process():
    # URL oficial de Cammesa para el reporte de generación local mensual
    url = "https://microfe.cammesa.com/static-content/CammesaWeb/download-manager-files/Sintesis%20Mensual/Estadisticas/Generaci%C3%B3n%20Local%20Mensual.xlsx"
    dest = "Generacion_Local_Mensual.xlsx"
    csv_dest = "generacion_salta.csv"
    
    # Headers para emular un navegador y evitar el bloqueo por parte del servidor de Cammesa
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    print("Descargando archivo Excel desde Cammesa...")
    req = urllib.request.Request(url, headers=headers)
    context = ssl._create_unverified_context()
    
    with urllib.request.urlopen(req, context=context) as response, open(dest, 'wb') as out_file:
        out_file.write(response.read())
    print("Descarga completada.")
    
    print("Procesando datos con pandas...")
    # Cargar el Excel. La tabla detallada comienza en la fila 20 (base 0, fila 21 en Excel)
    df = pd.read_excel(dest, sheet_name='GENERACION', header=20)
    
    # Conservar únicamente las columnas que corresponden al detalle plano por máquina
    df = df.iloc[:, :16]
    
    # Renombrar columnas para estandarizarlas y corregir posibles caracteres especiales
    df.columns = [
        'AÑO', 'MES', 'MAQUINA', 'CENTRAL', 'AGENTE', 'AGENTE_DESCRIPCION', 
        'REGION', 'PROVINCIA', 'PAIS', 'TIPO_MAQUINA', 'FUENTE_GENERACION', 
        'TECNOLOGIA', 'CATEGORIA_HIDRAULICA', 'CATEGORIA_REGION', 'MERCADO', 
        'GENERACION_NETA_MWH'
    ]
    
    # Filtrar exclusivamente los registros correspondientes a la provincia de Salta
    salta_df = df[df['PROVINCIA'] == 'SALTA'].copy()
    
    # Normalizar el formato de la fecha del mes a YYYY-MM-DD
    salta_df['MES'] = pd.to_datetime(salta_df['MES']).dt.strftime('%Y-%m-%d')
    
    # Guardar en archivo CSV con codificación utf-8-sig para correcta apertura en MS Excel
    salta_df.to_csv(csv_dest, index=False, encoding='utf-8-sig')
    print(f"Archivo CSV guardado exitosamente en: {csv_dest}")
    print(f"Total de registros exportados: {len(salta_df)}")
    
if __name__ == "__main__":
    download_and_process()
