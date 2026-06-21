from flask import Flask, render_template, request, send_file
import psycopg2
import urllib.parse
import io
import qrcode

app = Flask(__name__)

# 1. Traducimos tu contraseña para proteger los símbolos especiales
mi_clave = urllib.parse.quote("Hi$70r¡aC|i#¡c4D¡gi74L")

# 2. Tu ruta oficial IPv4 de Supabase (Connection Pooler)
# Usamos exactamente la misma que nos dio acceso en la aplicación de escritorio
URL_NUBE = f"postgresql://postgres.uzspvgymxqweytunnvue:{mi_clave}@aws-1-sa-east-1.pooler.supabase.com:5432/postgres"

def conectar_db():
    """Establece conexión con el servidor central de Supabase"""
    return psycopg2.connect(URL_NUBE)

@app.route('/', methods=['GET', 'POST'])
def index():
    paciente = None
    error = None
    dni_buscado = None
    medicos = []
    mensaje_exito = request.args.get('exito')

    if request.method == 'POST':
        dni_buscado = request.form.get('dni', '').strip()
        if dni_buscado:
            try:
                conn = conectar_db()
                cursor = conn.cursor()
                
                # 1. Buscamos al paciente
                cursor.execute("SELECT dni, nombre, apellido, telefono, correo FROM pacientes WHERE dni = %s", (dni_buscado,))
                paciente = cursor.fetchone()
                
                # 2. Si el paciente existe, buscamos a los médicos activos para el turnero
                if paciente:
                    cursor.execute("SELECT id, nombre, apellido, especialidad FROM profesionales WHERE estado = 'Activo'")
                    medicos = cursor.fetchall()
                else:
                    error = "El DNI ingresado no se encuentra registrado en el padrón institucional."
                
                conn.close()
            except Exception as e:
                error = f"Error de conexión con el servidor: {e}"
    
    return render_template('index.html', paciente=paciente, error=error, dni=dni_buscado, medicos=medicos, exito=mensaje_exito)

@app.route('/agendar', methods=['POST'])
def agendar():
    """Recibe los datos del formulario web y los guarda directo en Supabase"""
    dni = request.form.get('dni_paciente')
    id_medico = request.form.get('medico')
    fecha = request.form.get('fecha')
    hora = request.form.get('hora')
    
    try:
        conn = conectar_db()
        cursor = conn.cursor()
        # Guardamos el turno como 'Pendiente' para que aparezca amarillo en tu escritorio
        cursor.execute('''
            INSERT INTO turnos (dni_paciente, id_profesional, fecha, hora, estado)
            VALUES (%s, %s, %s, %s, 'Pendiente')
        ''', (dni, id_medico, fecha, hora))
        conn.commit()
        conn.close()
        
        # Redirigimos a la página principal con un mensaje de éxito
        from flask import redirect, url_for
        return redirect(url_for('index', exito="¡Tu turno ha sido reservado exitosamente!"))
    except Exception as e:
        return f"Error al guardar el turno: {e}"

@app.route('/qr/<dni>')
def generar_qr(dni):
    """Genera al vuelo un código QR limpio que contiene el DNI del paciente"""
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(dni)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="#1E3A8A", back_color="white")
    img_io = io.BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    return send_file(img_io, mimetype='image/png')

if __name__ == '__main__':
    app.run(debug=True)