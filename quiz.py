"""
Pestaña Quiz: Gemini genera las preguntas (1 consulta) y el código las califica.
"""
import json
import gradio as gr
import gemini_cliente as gc

N = 5
TEMAS = [
    "Dockerfile e instrucciones",
    "Imágenes y capas",
    "Caché de capas",
    "Volúmenes y redes",
    "Seguridad (usuario sin root, secretos)",
    "Despliegue en la nube",
]
NIVELES = ["Básico", "Intermedio", "Avanzado"]

PROMPT = """Eres profesor de Docker para estudiantes universitarios.
Crea {n} preguntas de opción múltiple sobre: {tema}. Nivel: {nivel}.
Responde SOLO con JSON válido, sin texto adicional ni bloques de código,
con esta forma exacta:
[{{"pregunta": "...", "opciones": ["...", "...", "...", "..."], "correcta": 0, "explicacion": "..."}}]
Reglas: 4 opciones por pregunta, una sola correcta, "correcta" es el índice (0 a 3)
de la opción correcta, y varía su posición. Todo en español."""


def _leer_json(texto):
    ini, fin = texto.find("["), texto.rfind("]")
    return json.loads(texto[ini:fin + 1])


def generar_quiz(tema, nivel):
    ocultos = [gr.update(visible=False, value=None) for _ in range(N)]
    try:
        r = gc.preguntar(PROMPT.format(n=N, tema=tema, nivel=nivel))
        preguntas = _leer_json(r.text)[:N]
        assert len(preguntas) == N
        for p in preguntas:
            assert len(p["opciones"]) == 4 and 0 <= int(p["correcta"]) <= 3
    except Exception as e:
        return [None, f"❌ No se pudo generar el quiz. Intenta de nuevo. ({e})", ""] + ocultos

    radios = [
        gr.update(label=f"{i+1}. {p['pregunta']}", choices=p["opciones"],
                  value=None, visible=True)
        for i, p in enumerate(preguntas)
    ]
    return [preguntas, "✅ Quiz listo. Responde y pulsa **Calificar**.", ""] + radios


def calificar(preguntas, *respuestas):
    if not preguntas:
        return "Primero genera un quiz."
    puntos, detalle = 0, []
    for i, (p, resp) in enumerate(zip(preguntas, respuestas), start=1):
        correcta = p["opciones"][int(p["correcta"])]
        if resp == correcta:
            puntos += 1
            detalle.append(f"**{i}. ✅ Correcto.** {p['explicacion']}")
        else:
            detalle.append(
                f"**{i}. ❌ Incorrecto.** La respuesta era: *{correcta}*. {p['explicacion']}")
    return f"## Puntaje: {puntos} de {len(preguntas)}\n\n" + "\n\n".join(detalle)


def pestana_quiz():
    gr.Markdown("Elige un tema y pon a prueba lo que sabes de Docker. "
                "Cada quiz usa **una** consulta de tu cuota diaria.")
    with gr.Row():
        tema = gr.Dropdown(TEMAS, value=TEMAS[0], label="Tema")
        nivel = gr.Dropdown(NIVELES, value=NIVELES[0], label="Nivel")
    boton_gen = gr.Button("Generar quiz", variant="primary")
    estado = gr.Markdown()
    quiz = gr.State(None)
    radios = [gr.Radio(choices=[], visible=False, label="") for _ in range(N)]
    boton_cal = gr.Button("Calificar")
    resultado = gr.Markdown()

    boton_gen.click(generar_quiz, inputs=[tema, nivel],
                    outputs=[quiz, estado, resultado] + radios)
    boton_cal.click(calificar, inputs=[quiz] + radios, outputs=resultado)
