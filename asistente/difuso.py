import numpy as np


# --- FUNCIONES DE MEMBRESÍA AUXILIARES ---
def trimf(x, abc):
    """Función de membresía triangular."""
    a, b, c = abc
    if x <= a or x >= c:
        return 0.0
    if a < x <= b:
        return (x - a) / (b - a) if b != a else 1.0
    if b < x < c:
        return (c - x) / (c - b) if c != b else 1.0
    return 0.0


def trapmf(x, abcd):
    """Función de membresía trapezoidal."""
    a, b, c, d = abcd
    if x <= a or x >= d:
        return 0.0
    if a < x < b:
        return (x - a) / (b - a) if b != a else 1.0
    if b <= x <= c:
        return 1.0
    if c < x < d:
        return (d - x) / (d - c) if d != c else 1.0
    return 0.0


# --- FUZZIFICACIÓN DE ENTRADAS Y SALIDA ---
def memb_temp_exterior(val):
    return {
        "muy_fria": trapmf(val, [-5.0, -5.0, 0.0, 5.0]),
        "fria": trimf(val, [2.0, 7.5, 13.0]),
        "templada": trapmf(val, [10.0, 15.0, 20.0, 20.0]),
    }


def memb_diff_consigna(val):
    return {
        "pasada": trapmf(val, [-3.0, -3.0, -1.0, 0.0]),
        "en_consigna": trimf(val, [-0.5, 0.0, 0.5]),
        "falta_poco": trimf(val, [0.2, 1.5, 3.0]),
        "falta_mucho": trapmf(val, [2.0, 4.0, 6.0, 6.0]),
    }


def memb_temp_impulsion_set(x):
    return {
        "baja": trapmf(x, [30.0, 30.0, 40.0, 50.0]),
        "media": trimf(x, [42.0, 52.0, 62.0]),
        "alta": trapmf(x, [55.0, 65.0, 70.0, 70.0]),
    }


# --- MOTOR DE INFERENCIA Y DEFUZZIFICACIÓN (COG / CENTROIDE) ---
def evaluar_control_difuso(temp_ext, diff_consigna):
    """
    Calcula la temperatura de impulsión (30 °C a 70 °C) en función de la
    temperatura exterior y la diferencia con la consigna.
    """
    temp_ext = float(np.clip(temp_ext, -5.0, 20.0))
    diff_consigna = float(np.clip(diff_consigna, -3.0, 6.0))

    ext = memb_temp_exterior(temp_ext)
    diff = memb_diff_consigna(diff_consigna)

    # Base de Reglas Difusas (Mamdani)
    r_alta = [
        min(ext["muy_fria"], diff["falta_mucho"]),
        min(ext["muy_fria"], diff["falta_poco"]),
        min(ext["fria"], diff["falta_mucho"]),
    ]
    r_media = [
        min(ext["muy_fria"], diff["en_consigna"]),
        min(ext["fria"], diff["falta_poco"]),
        min(ext["fria"], diff["en_consigna"]),
        min(ext["templada"], diff["falta_mucho"]),
    ]
    r_baja = [
        min(ext["muy_fria"], diff["pasada"]),
        min(ext["fria"], diff["pasada"]),
        min(ext["templada"], diff["falta_poco"]),
        min(ext["templada"], diff["en_consigna"]),
        min(ext["templada"], diff["pasada"]),
    ]

    act_alta = max(r_alta) if r_alta else 0.0
    act_media = max(r_media) if r_media else 0.0
    act_baja = max(r_baja) if r_baja else 0.0

    # Defuzzificación por el Centroide (CoG)
    eje_x = np.linspace(30.0, 70.0, 200)
    agregado = np.zeros_like(eje_x)

    for i, x in enumerate(eje_x):
        m_salida = memb_temp_impulsion_set(x)
        mu_baja = min(act_baja, m_salida["baja"])
        mu_media = min(act_media, m_salida["media"])
        mu_alta = min(act_alta, m_salida["alta"])
        agregado[i] = max(mu_baja, mu_media, mu_alta)

    suma_agregado = np.sum(agregado)
    if suma_agregado == 0:
        return 40.0

    centroide = np.sum(eje_x * agregado) / suma_agregado
    return round(float(centroide), 2)