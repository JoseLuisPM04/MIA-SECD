"""Explicaciones: «¿por qué me lo preguntas?» y «¿cómo lo has concluido?»."""


def por_que(motor, hecho):
    """Enseña la regla que se está comprobando y qué premisas faltan por saber."""
    if not motor.en_curso:
        return "Hacia delante reúno todos los datos antes de empezar a razonar."

    lineas = []
    for i, regla in enumerate(reversed(motor.en_curso)):
        if i == 0:
            lineas.append(f"Te lo pregunto porque estoy comprobando la regla {regla['id']}:")
        else:
            lineas.append(f"Y esa conclusión la necesito para la regla {regla['id']}:")
        lineas.append(f"    {regla.get('descripcion', '')}")
        for n, premisa in enumerate(regla["si"]):
            if premisa == hecho:
                estado = "es lo que te pregunto"
            elif motor.hechos.get(premisa):
                estado = "ya sé que se cumple"
            else:
                estado = "todavía no lo sé"
            lineas.append(f"    {'SI' if n == 0 else 'Y '} {premisa}  ({estado})")
        lineas.append(f"    ENTONCES {regla['entonces']}")
    return "\n".join(lineas)


def como(motor, hecho, nivel=0):
    """Reconstruye el razonamiento desde la conclusión hasta lo que dijo el usuario."""
    sangria = "    " * nivel
    regla = motor.origen.get(hecho)
    if regla is None:
        return f"{sangria}- {hecho}: me lo has dicho tú"

    lineas = [f"{sangria}- {hecho}: por la regla {regla['id']} ({regla.get('descripcion', '')})"]
    for premisa in regla["si"]:
        lineas.append(como(motor, premisa, nivel + 1))
    return "\n".join(lineas)
