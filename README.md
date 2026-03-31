# 📦 Sistema de Procesamiento de Picking — Prebel S.A.

> Automatización del análisis de productividad de picking en almacén, desarrollado como herramienta interna para el área de operaciones logísticas.

---

## 📌 Descripción

Aplicación web que automatiza el procesamiento de reportes de picking descargados del sistema SAP (transacción LT23). Permite cargar un archivo Excel con los datos crudos del día y genera automáticamente tres reportes de productividad con métricas clave por usuario, día y tipo de orden.

**Problema que resuelve:** El procesamiento manual de los datos de picking tomaba tiempo significativo y era propenso a errores. Esta herramienta reduce ese proceso a segundos con un solo clic.

---

## ⚙️ ¿Qué hace?

1. **Recibe** un archivo `.xlsx` exportado desde SAP LT23 vía interfaz web
2. **Limpia y transforma** los datos: filtro de usuarios válidos, clasificación de tipo de picking (Uno a Uno / Consolidado), cálculo de tiempos
3. **Genera un Excel procesado** con 3 hojas:

| Hoja | Contenido |
|------|-----------|
| `Datos con Tiempos` | Detalle completo por orden: usuario, horas, unidades, líneas |
| `T.Total_Dia` | Tiempo total trabajado por usuario por día |
| `Productividad` | KPIs: UXH (unidades/hora) y LXH (líneas/hora) por usuario y tipo |

---

## 🛠️ Stack tecnológico

| Capa | Tecnología |
|------|------------|
| **Lenguaje** | Python 3.11 |
| **Framework web** | Flask 2.3 |
| **Procesamiento de datos** | pandas 2.1, NumPy |
| **Generación de Excel** | openpyxl 3.1 |
| **Frontend** | HTML5, CSS3, JavaScript (Vanilla) |
| **Servidor** | Werkzeug (desarrollo) |

---

## 🏗️ Arquitectura

```
┌─────────────────────────────────────────────────────────┐
│                      Cliente (Browser)                   │
│         Drag & Drop / Upload .xlsx → Botón Procesar      │
└──────────────────────────┬──────────────────────────────┘
                           │ HTTP POST /procesar
                           ▼
┌─────────────────────────────────────────────────────────┐
│                    Flask (app.py)                        │
│  Rutas: /  /procesar  /descargar/<file>  /validar       │
│  Manejo de archivos, validación, respuesta JSON         │
└──────────────────────────┬──────────────────────────────┘
                           │ llama a
                           ▼
┌─────────────────────────────────────────────────────────┐
│                  procesador.py                           │
│                                                         │
│  1. Lee Excel crudo (pandas)                            │
│  2. Limpia y filtra datos                               │
│  3. Calcula tiempos (HI → HF)                          │
│  4. Agrupa por orden + usuario                          │
│  5. Genera Hoja1 (Detalle), Hoja2 (Tiempo/Día),        │
│     Hoja3 (Productividad con UXH y LXH)                │
│  6. Guarda Excel final (openpyxl)                       │
└─────────────────────────────────────────────────────────┘
```

**Patrón:** Arquitectura de dos capas — capa de presentación (Flask + HTML) desacoplada de la capa de procesamiento (pandas). Esto permite reutilizar `procesador.py` en otros contextos (scripts, automatizaciones, CLI).

---

## 📁 Estructura del proyecto

```
picking-productividad/
│
├── app.py                  # Servidor Flask — rutas y manejo de archivos
├── procesador.py           # Lógica de transformación y cálculo de datos
│
├── templates/
│   └── index.html          # Interfaz web (upload, progreso, resultados)
│
├── uploads/                # Carpeta temporal (archivos subidos y procesados)
│
└── requirements.txt        # Dependencias del proyecto
```

---

## 🚀 Instalación y ejecución local

### Prerrequisitos
- Python 3.9 o superior
- pip

### Pasos

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/picking-productividad.git
cd picking-productividad

# 2. Crear entorno virtual (recomendado)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Ejecutar la aplicación
python app.py
```

### Acceso
Abrir en el navegador: [http://localhost:5000](http://localhost:5000)

---

## 📊 Uso

1. Exportar el reporte LT23 desde SAP como archivo `.xlsx`
2. Abrir la aplicación en el navegador
3. Arrastrar el archivo o hacer clic en el área de carga
4. Clic en **"Procesar Archivo"**
5. Descargar el Excel procesado con los 3 reportes

---

## 🔍 Lógica de procesamiento destacada

- **Cálculo de tiempo:** diferencia entre hora de inicio (HI) y hora fin (HF), soportando formatos 12h (AM/PM) y 24h
- **Clasificación de picking:**
  - `098XXXXXXX` → Picking Uno a Uno
  - `20000XXXXX` → Picking Consolidado
- **KPIs calculados:**
  - `UXH = Unidades / Horas trabajadas`
  - `LXH = Líneas / Horas trabajadas`
- **Agrupación por orden + usuario:** cada operario acumula solo sus propias unidades y líneas, evitando mezclas entre usuarios en la misma orden

---

## 📦 Dependencias

```txt
flask==2.3.3
pandas==2.1.4
openpyxl==3.1.2
werkzeug==3.0.1
```

---

## 👤 Autor

**John Esteban García Cely**
Practicante de Tecnología — Prebel S.A.
[LinkedIn](https://www.linkedin.com/in/john-garc%C3%ADa-cely/) · [GitHub](https://github.com/johngarciaing85)

---

> Proyecto desarrollado como herramienta interna de automatización para el área de operaciones logísticas de Prebel S.A. — 2026