import pandas as pd
import numpy as np
from datetime import timedelta
import locale

# Intentar configurar locale en español para nombres de meses
try:
    locale.setlocale(locale.LC_TIME, 'Spanish_Spain.1252')  # Para Windows
except:
    try:
        locale.setlocale(locale.LC_TIME, 'es_ES.UTF-8')     # Para Linux/Mac
    except:
        pass


def hora_a_timedelta(hora_str):
    try:
        hora_str = str(hora_str).lower().strip()
        hora_str = hora_str.replace('a. m.', 'am').replace('p. m.', 'pm')
        hora_str = hora_str.replace('.', '').strip()

        if 'am' in hora_str or 'pm' in hora_str:
            hora_limpia = hora_str.replace('am', '').replace('pm', '').strip()
            es_pm = 'pm' in hora_str
            partes = hora_limpia.split(':')
            h = int(partes[0])
            m = int(partes[1]) if len(partes) > 1 else 0
            s = int(float(partes[2])) if len(partes) > 2 else 0
            if es_pm and h != 12:
                h += 12
            elif not es_pm and h == 12:
                h = 0
        else:
            partes = hora_str.split(':')
            h = int(partes[0])
            m = int(partes[1]) if len(partes) > 1 else 0
            s = int(float(partes[2])) if len(partes) > 2 else 0

        return timedelta(hours=h, minutes=m, seconds=s)
    except:
        return None


def calcular_tiempo_total(hi, hf):
    try:
        td_hi = hora_a_timedelta(hi)
        td_hf = hora_a_timedelta(hf)
        if td_hi is None or td_hf is None:
            return '0:00:00'

        diff = td_hf - td_hi

        if diff.total_seconds() < 0:
            diff += timedelta(hours=24)

        total = int(diff.total_seconds())
        h = total // 3600
        m = (total % 3600) // 60
        s = total % 60
        return f"{h}:{m:02d}:{s:02d}"
    except:
        return '0:00:00'


def tiempo_str_a_segundos(tiempo_str):
    try:
        partes = str(tiempo_str).split(':')
        h = int(partes[0])
        m = int(partes[1]) if len(partes) > 1 else 0
        s = int(partes[2]) if len(partes) > 2 else 0
        return h * 3600 + m * 60 + s
    except:
        return 0


def tiempo_str_a_horas(tiempo_str):
    segundos = tiempo_str_a_segundos(tiempo_str)
    if segundos == 0:
        return 0.0
    return round(segundos / 3600, 6)


def segundos_a_hms(segundos):
    segundos = int(segundos)
    h = segundos // 3600
    m = (segundos % 3600) // 60
    s = segundos % 60
    return f"{h}:{m:02d}:{s:02d}"


def clasificar_tipo_ot(ubicacion):
    ub = str(ubicacion).strip()
    if ub.startswith('20000'):
        return 'Picking Consolidado'
    elif ub.startswith('098'):
        return 'Picking Uno a Uno'
    else:
        return 'Otro'


def procesar_archivo_excel(ruta_archivo):
    print(f"\n{'='*60}")
    print(f"PROCESANDO...")
    print(f"{'='*60}")

    # 1. LEER — columna F (índice 5) como texto para preservar cero inicial
    df = pd.read_excel(ruta_archivo, dtype={5: str})
    print(f"   {len(df):,} registros crudos")

    # 2. COLUMNAS POR POSICION
    df = df.iloc[:, [0, 1, 4, 5, 6, 7, 8, 9]].copy()
    df.columns = ['orden', 'material', 'cantidad', 'ubicacion_destino', 'fecha', 'hora_inicio', 'usuario', 'hora_fin']

    # 3. LIMPIEZA
    df['usuario'] = df['usuario'].fillna('SIN ASIGNAR')
    df.loc[df['usuario'].astype(str).str.strip() == '', 'usuario'] = 'SIN ASIGNAR'
    df['cantidad'] = pd.to_numeric(df['cantidad'].astype(str).str.extract(r'(\d+)')[0], errors='coerce').fillna(0).astype(int)
    df['fecha'] = pd.to_datetime(df['fecha'], dayfirst=True, errors='coerce')
    df['fecha_str'] = df['fecha'].dt.strftime('%d/%m/%Y').fillna('01/01/2026')
    df['orden'] = df['orden'].astype(str).str.replace('.0', '', regex=False).str.strip()

    # Preservar cero inicial en ubicacion_destino (ej: 985835921 → 0985835921)
    df['ubicacion_destino'] = df['ubicacion_destino'].astype(str).str.strip().str.zfill(10)

    # 4. FILTRO USUARIOS
    USUARIOS_VALIDOS = {
        'DAJARAMILLOR', 'FOCHOA', 'GCARDONA', 'GHERNANDEZC',
        'HGRISALES', 'JDUQUE', 'JVALENCIAV', 'JZAPATAM',
        'KLOPEZ', 'NZAPATA', 'SCHAVERRA', 'SGUTIERREZ',
        'SLOPEZ', 'SRIOS', 'YGARCIA', 'IQUINTERO'
    }

    antes = len(df)
    df = df[df['usuario'].isin(USUARIOS_VALIDOS)].reset_index(drop=True)
    print(f"   Filtro usuarios: {antes:,} -> {len(df):,} ({antes - len(df):,} excluidos)")

    # 5. TIPO OT
    df['tipo_ot'] = df['ubicacion_destino'].apply(clasificar_tipo_ot)


    # CAMBIO PRINCIPAL: Se agregó 'usuario' al groupby para que cada
    # usuario acumule solo sus propias unidades y líneas por orden.
    # Antes: groupby('orden') → mezclaba unidades de todos los usuarios
    # Ahora: groupby(['orden','usuario']) → cada usuario tiene las suyas
   
    # 6. AGRUPAR por orden + usuario
    agg = df.groupby(['orden', 'usuario'], sort=False).agg(
        fecha_str         = ('fecha_str',         'first'),
        hora_inicio       = ('hora_inicio',        'first'),
        hora_fin          = ('hora_fin',           'first'),
        total_unidades    = ('cantidad',           'sum'),
        total_lineas      = ('material',           'count'),
        tipo_ot           = ('tipo_ot',            'first'),
        ubicacion_destino = ('ubicacion_destino',  'first'),
        fecha_dt          = ('fecha',              'first'),
    ).reset_index()


    agg = agg.sort_values(['fecha_dt', 'orden']).reset_index(drop=True)

    # 7. CALCULAR TIEMPO TOTAL (HF - HI) por orden
    agg['tiempo_total'] = agg.apply(
        lambda row: calcular_tiempo_total(row['hora_inicio'], row['hora_fin']), axis=1
    )

    # 8. HORAS DECIMALES
    agg['horas_decimal'] = agg['tiempo_total'].apply(tiempo_str_a_horas)

    # 9. FILTRAR FILAS: solo si comienza or 098 y 20000 eliminar el resto de numros
    antes_filtro = len(agg)
    agg = agg[agg['ubicacion_destino'].str.startswith(('098', '20000'))].reset_index(drop=True)
    print(f"   Filtro ubicación: {antes_filtro:,} -> {len(agg):,} ({antes_filtro - len(agg):,} eliminados)")

    # 10. COLUMNAS DERIVADAS DEL TIEMPO TOTAL
    agg['hora_val']    = agg['tiempo_total'].apply(lambda t: tiempo_str_a_segundos(t) // 3600)
    agg['minuto_val']  = agg['tiempo_total'].apply(lambda t: (tiempo_str_a_segundos(t) % 3600) // 60)
    agg['segundo_val'] = agg['tiempo_total'].apply(lambda t: tiempo_str_a_segundos(t) % 60)

    # 11. TPICKING
    agg['tpicking'] = agg['ubicacion_destino'].apply(
        lambda u: 'Picking Uno a Uno'   if str(u).startswith('098')   else
                  'Picking Consolidado' if str(u).startswith('20000') else ''
    )

    # 12. MES Y AÑO
    MESES_ES = {
        1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
        5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
        9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
    }
    agg['mes_nombre'] = agg['fecha_dt'].dt.month.map(MESES_ES)
    agg['anio']       = agg['fecha_dt'].dt.year

    # HOJA 1: Datos con Tiempos 
    hoja1 = pd.DataFrame({
        'Fecha confirmacion':            agg['fecha_str'],
        'Numero de orden de transporte': agg['orden'],
        'Usuario':                       agg['usuario'],
        'Hora de confirmacion HI':       agg['hora_inicio'],
        'Hora de confirmacion HF':       agg['hora_fin'],
        'Tiempo Total':                  agg['tiempo_total'],
        'Tiempot/Des':                   agg['horas_decimal'],
        'Hora':                          agg['hora_val'],
        'Minuto':                        agg['minuto_val'],
        'Segundo':                       agg['segundo_val'],
        'TPicking':                      agg['tpicking'],
        'Ubicacion de destino':          agg['ubicacion_destino'],
        'Mes':                           agg['mes_nombre'],
        'Año':                           agg['anio'],
        'Total Unidades':                agg['total_unidades'],
        'Total Lineas':                  agg['total_lineas'],
    })
    print(f"   Hoja1: {len(hoja1):,} ordenes | {hoja1['Usuario'].nunique()} usuarios")

    # HOJA 2 Total tiempo por dia por usuario 
    agg['segundos'] = agg['tiempo_total'].apply(tiempo_str_a_segundos)

    hoja4_raw = agg.groupby(['fecha_str', 'usuario'], sort=False).agg(
        total_segundos=('segundos', 'sum')
    ).reset_index()

    hoja4_raw['Total Tiempo Dia'] = hoja4_raw['total_segundos'].apply(segundos_a_hms)

    hoja2 = pd.DataFrame({
        'Fecha':            hoja4_raw['fecha_str'],
        'Usuario':          hoja4_raw['usuario'],
        'Total Tiempo Dia': hoja4_raw['Total Tiempo Dia'],
    })
    hoja2 = hoja2.sort_values(['Fecha', 'Usuario']).reset_index(drop=True)
    print(f"   Hoja2 (T.Total_Dia): {len(hoja2):,} registros")

    # HOJA 3 Productividad 
    prod = hoja1.groupby(
        ['Fecha confirmacion', 'TPicking', 'Usuario'],
        sort=False,
        as_index=False
    ).agg(
        suma_lineas   = ('Total Lineas',   'sum'),
        suma_unidades = ('Total Unidades', 'sum'),
        suma_tiempo   = ('Tiempot/Des',    'sum'),
    )

    prod['UXH'] = prod.apply(
        lambda r: round(r['suma_unidades'] / r['suma_tiempo'], 2) if r['suma_tiempo'] > 0 else 0,
        axis=1
    )
    prod['LXH'] = prod.apply(
        lambda r: round(r['suma_lineas'] / r['suma_tiempo'], 2) if r['suma_tiempo'] > 0 else 0,
        axis=1
    )

    hoja3 = pd.DataFrame({
        'Fecha confirmacion':     prod['Fecha confirmacion'],
        'TPicking':               prod['TPicking'],
        'Usuario':                prod['Usuario'],
        'Suma de Total Lineas':   prod['suma_lineas'],
        'Suma de Total Unidades': prod['suma_unidades'],
        'Suma de Tiempot/Des':    prod['suma_tiempo'],
        'UXH':                    prod['UXH'],
        'LXH':                    prod['LXH'],
    })
    hoja3 = hoja3.sort_values(['Fecha confirmacion', 'Usuario']).reset_index(drop=True)
    print(f"   Hoja3 (Productividad): {len(hoja3):,} registros")

    return hoja1, hoja2, hoja3


def guardar_resultados(df_detalle, df_tiempo_dia, df_productividad, ruta_salida):
    with pd.ExcelWriter(ruta_salida, engine='openpyxl') as writer:
        df_detalle.to_excel(writer,       sheet_name='Datos con Tiempos', index=False)
        df_tiempo_dia.to_excel(writer,    sheet_name='T.Total_Dia',       index=False)
        df_productividad.to_excel(writer, sheet_name='Productividad',     index=False)

        # AUTO-AJUSTE DE COLUMNAS EN TODAS LAS HOJAS
        for sheet in writer.sheets.values():
            for col_cells in sheet.columns:
                max_len = 0
                col_letter = col_cells[0].column_letter
                for cell in col_cells:
                    try:
                        if cell.value:
                            max_len = max(max_len, len(str(cell.value)))
                    except:
                        pass
                sheet.column_dimensions[col_letter].width = max_len + 4

    print(f"   Archivo guardado: {ruta_salida}")
    return ruta_salida