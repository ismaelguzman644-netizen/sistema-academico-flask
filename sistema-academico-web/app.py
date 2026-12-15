import os
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "clave-secreta-academica-2026")


def obtener_estado_curso():
    if "estudiantes" not in session:
        session["estudiantes"] = []
        session["totalEstudiantes"] = 0
        session["aprobados"] = 0
        session["reprobados"] = 0
    return (
        session["estudiantes"],
        session["totalEstudiantes"],
        session["aprobados"],
        session["reprobados"],
    )


def evaluar_estudiante(nombre, nota_medio, nota_fin, asistencia, nota_recup=None):
    promedio = round((nota_medio + nota_fin) / 2, 2)

    if asistencia < 70:
        return {
            "nombre": nombre,
            "nota_medio": nota_medio,
            "nota_fin": nota_fin,
            "promedio": promedio,
            "asistencia": asistencia,
            "nota_recup": None,
            "nota_final": promedio,
            "estado": "Reprueba por faltas",
            "aprobo": False,
            "requiere_recup": False,
        }

    if promedio >= 7:
        return {
            "nombre": nombre,
            "nota_medio": nota_medio,
            "nota_fin": nota_fin,
            "promedio": promedio,
            "asistencia": asistencia,
            "nota_recup": None,
            "nota_final": promedio,
            "estado": "Aprueba",
            "aprobo": True,
            "requiere_recup": False,
        }

    if promedio < 5:
        return {
            "nombre": nombre,
            "nota_medio": nota_medio,
            "nota_fin": nota_fin,
            "promedio": promedio,
            "asistencia": asistencia,
            "nota_recup": None,
            "nota_final": promedio,
            "estado": "Reprueba por notas",
            "aprobo": False,
            "requiere_recup": False,
        }

    # Promedio entre 5 y 6.99: requiere prueba de recuperación
    if nota_recup is None:
        return {
            "nombre": nombre,
            "nota_medio": nota_medio,
            "nota_fin": nota_fin,
            "promedio": promedio,
            "asistencia": asistencia,
            "nota_recup": None,
            "nota_final": None,
            "estado": "Debe dar la prueba de recuperación",
            "aprobo": None,
            "requiere_recup": True,
        }

    nota_final = round((promedio + nota_recup) / 2, 2)
    aprobo = nota_final >= 7
    estado = "Aprueba con recuperación" if aprobo else "Reprueba con recuperación"

    return {
        "nombre": nombre,
        "nota_medio": nota_medio,
        "nota_fin": nota_fin,
        "promedio": promedio,
        "asistencia": asistencia,
        "nota_recup": nota_recup,
        "nota_final": nota_final,
        "estado": estado,
        "aprobo": aprobo,
        "requiere_recup": False,
    }


@app.route("/", methods=["GET"])
def index():
    estudiantes, total, aprobados, reprobados = obtener_estado_curso()
    pendiente = session.get("pendiente_recup")
    return render_template(
        "index.html",
        estudiantes=estudiantes,
        totalEstudiantes=total,
        aprobados=aprobados,
        reprobados=reprobados,
        pendiente=pendiente,
        error=request.args.get("error"),
    )


@app.route("/agregar", methods=["POST"])
def agregar_estudiante():
    estudiantes, total, aprobados, reprobados = obtener_estado_curso()

    nombre = request.form.get("nombre", "").strip()
    try:
        nota_medio = float(request.form.get("nota_medio", "").replace(",", "."))
        nota_fin = float(request.form.get("nota_fin", "").replace(",", "."))
        asistencia = float(request.form.get("asistencia", "").replace(",", "."))
    except ValueError:
        return redirect(url_for("index", error="Ingresa valores numéricos válidos."))

    if not nombre:
        return redirect(url_for("index", error="El nombre del estudiante es obligatorio."))
    if not (0 <= nota_medio <= 10 and 0 <= nota_fin <= 10):
        return redirect(url_for("index", error="Las notas deben estar entre 0 y 10."))
    if not (0 <= asistencia <= 100):
        return redirect(url_for("index", error="La asistencia debe estar entre 0 y 100%."))

    resultado = evaluar_estudiante(nombre, nota_medio, nota_fin, asistencia)

    if resultado["requiere_recup"]:
        session["pendiente_recup"] = resultado
        session.modified = True
        return redirect(url_for("index"))

    estudiantes.append(resultado)
    session["estudiantes"] = estudiantes
    session["totalEstudiantes"] = total + 1
    if resultado["aprobo"]:
        session["aprobados"] = aprobados + 1
    else:
        session["reprobados"] = reprobados + 1
    session.modified = True

    return redirect(url_for("index"))


@app.route("/recuperacion", methods=["POST"])
def procesar_recuperacion():
    pendiente = session.get("pendiente_recup")
    if not pendiente:
        return redirect(url_for("index"))

    try:
        nota_recup = float(request.form.get("nota_recup", "").replace(",", "."))
    except ValueError:
        return redirect(url_for("index", error="Ingresa una nota de recuperación válida."))

    if not (0 <= nota_recup <= 10):
        return redirect(url_for("index", error="La nota de recuperación debe estar entre 0 y 10."))

    estudiantes, total, aprobados, reprobados = obtener_estado_curso()
    resultado = evaluar_estudiante(
        pendiente["nombre"],
        pendiente["nota_medio"],
        pendiente["nota_fin"],
        pendiente["asistencia"],
        nota_recup=nota_recup,
    )

    estudiantes.append(resultado)
    session["estudiantes"] = estudiantes
    session["totalEstudiantes"] = total + 1
    if resultado["aprobo"]:
        session["aprobados"] = aprobados + 1
    else:
        session["reprobados"] = reprobados + 1
    session.pop("pendiente_recup", None)
    session.modified = True

    return redirect(url_for("index"))


@app.route("/reiniciar", methods=["POST"])
def reiniciar():
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
