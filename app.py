from flask import Flask, render_template, request, send_file, jsonify
from flask_cors import CORS
import pandas as pd
import os
from werkzeug.utils import secure_filename
from datetime import datetime
import traceback

from procesador import procesar_archivo_excel, guardar_resultados

app = Flask(__name__)
CORS(app)

app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024
app.config['ALLOWED_EXTENSIONS'] = {'xlsx', 'xls'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/procesar', methods=['POST'])
def procesar():
    try:
        if 'archivo' not in request.files:
            return jsonify({'success': False, 'error': 'No se ha seleccionado ningún archivo'}), 400

        archivo = request.files['archivo']

        if archivo.filename == '':
            return jsonify({'success': False, 'error': 'No se ha seleccionado ningún archivo'}), 400

        if not allowed_file(archivo.filename):
            return jsonify({'success': False, 'error': 'Formato de archivo no válido. Use .xlsx o .xls'}), 400

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = secure_filename(f"{timestamp}_{archivo.filename}")
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        archivo.save(filepath)

        print(f"Procesando: {filepath}")

        # Retorna 3 hojas
        hoja_detalle, hoja_tiempo, hoja_productividad = procesar_archivo_excel(filepath)

        output_filename = f"resultado_picking_{timestamp}.xlsx"
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
        guardar_resultados(hoja_detalle, hoja_tiempo, hoja_productividad, output_path)

        # STATS para mostrar en pantalla
        stats = {
            'total_registros': len(hoja_detalle),
            'total_usuarios':  hoja_detalle['Usuario'].nunique() if 'Usuario' in hoja_detalle.columns else 0,
            'total_dias':      hoja_detalle['Fecha confirmacion'].nunique() if 'Fecha confirmacion' in hoja_detalle.columns else 0,
            'total_unidades':  int(hoja_detalle['Total Unidades'].sum()) if 'Total Unidades' in hoja_detalle.columns else 0,
            'total_lineas':    int(hoja_detalle['Total Lineas'].sum()) if 'Total Lineas' in hoja_detalle.columns else 0,
            'archivo_resultado': output_filename
        }

        # Conteo por tipo de picking
        if 'TPicking' in hoja_detalle.columns:
            stats['picking_counts'] = hoja_detalle['TPicking'].value_counts().to_dict()
        else:
            stats['picking_counts'] = {'Sin datos': 0}

        return jsonify({
            'success': True,
            'message': 'Archivo procesado exitosamente',
            'stats': stats,
            'download_url': f'/descargar/{output_filename}'
        })

    except Exception as e:
        print(f"Error: {e}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'error': f'Error procesando archivo: {str(e)}'}), 500


@app.route('/descargar/<filename>')
def descargar(filename):
    try:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        return send_file(filepath, as_attachment=True, download_name=filename,
                         mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    except Exception as e:
        return f"Error descargando archivo: {str(e)}", 404


@app.route('/validar', methods=['POST'])
def validar():
    return jsonify({'success': True, 'message': 'Archivo válido'})


if __name__ == '__main__':
    print("=" * 60)
    print("SISTEMA DE PROCESAMIENTO DE PICKING")
    print("=" * 60)
    print("Servidor: http://localhost:5000")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=False)