import numpy as np
from asistente.difuso import evaluar_control_difuso

# --- 1. CONSTANTES DEL MODELO TÉRMICO ---
K_GANANCIA = 0.0015  # Transferencia desde los radiadores a la estancia
K_PERDIDA = 0.0008  # Pérdida de calor hacia el exterior (aislamiento)
TEMP_IMPULSION_MIN = 30.0
TEMP_IMPULSION_MAX = 70.0


# --- 2. MODELO FÍSICO DE LA VIVIENDA ---
class ModeloTermicoCasa:
    def __init__(self, temp_inicial=15.0, k_ganancia=K_GANANCIA, k_perdida=K_PERDIDA):
        self.temp_int = temp_inicial
        self.k_ganancia = k_ganancia
        self.k_perdida = k_perdida

    def actualizar(self, temp_impulsion, temp_exterior, dt=1.0):
        """
        Actualiza la temperatura interior tras un paso de tiempo dt (1 minuto).
        """
        delta_q_ganado = self.k_ganancia * (temp_impulsion - self.temp_int)
        delta_q_perdido = self.k_perdida * (self.temp_int - temp_exterior)
        self.temp_int += (delta_q_ganado - delta_q_perdido) * dt
        return self.temp_int


# --- 3. CONTROLADOR COMPARATIVO (ON/OFF CON HISTÉRESIS) ---
class ControlOnOff:
    def __init__(
        self,
        temp_max=TEMP_IMPULSION_MAX,
        temp_min=TEMP_IMPULSION_MIN,
        histeresis=0.5,
    ):
        self.temp_max = temp_max
        self.temp_min = temp_min
        self.histeresis = histeresis
        self.encendido = False

    def calcular_impulsion(self, temp_int, consigna):
        error = consigna - temp_int
        if error > self.histeresis:
            self.encendido = True
        elif error < -self.histeresis:
            self.encendido = False
        return self.temp_max if self.encendido else self.temp_min


# --- 4. PERFIL TEMPORAL DE PRUEBA (24 HORAS = 1440 MINUTOS) ---
def generar_escenario_prueba(pasos=1440):
    perfil_temp_ext = []
    perfil_consigna = []

    for t in range(pasos):
        # Temperatura exterior variable (entre 0 °C y 8 °C a lo largo del día)
        # Amanecer frío, mediodía más suave
        temp_ext = 4.0 - 4.0 * np.cos(2 * np.pi * t / 1440)

        # Consignas recomendadas por el IDAE:
        # 20 °C de día (08:00 a 22:00 -> minutos 480 a 1320)
        # 15 °C de noche (22:00 a 08:00)
        consigna = 20.0 if (480 <= t <= 1320) else 15.0

        perfil_temp_ext.append(round(float(temp_ext), 2))
        perfil_consigna.append(consigna)

    return perfil_temp_ext, perfil_consigna


# --- 5. MÉTRICAS Y BUCLE PRINCIPAL DE SIMULACIÓN ---
def calcular_metricas(historia_temp_int, historia_consigna, historia_impulsion):
    arr_int = np.array(historia_temp_int)
    arr_cons = np.array(historia_consigna)
    arr_imp = np.array(historia_impulsion)

    # Error absoluto medio respecto a la consigna (Grado de confort)
    mae = np.mean(np.abs(arr_cons - arr_int))

    # Esfuerzo de control (Consumo aproximado por encima del mínimo)
    esfuerzo = np.sum(arr_imp - TEMP_IMPULSION_MIN)

    return {
        "error_mae": round(float(mae), 3),
        "esfuerzo_control": round(float(esfuerzo), 1),
    }


def simular_sistema():
    perfil_ext, perfil_cons = generar_escenario_prueba()
    pasos = len(perfil_ext)

    # Modelos térmicos independientes para cada controlador
    modelo_difuso = ModeloTermicoCasa(temp_inicial=15.0)
    modelo_onoff = ModeloTermicoCasa(temp_inicial=15.0)
    ctrl_onoff = ControlOnOff()

    res_difuso = {"temp_int": [], "impulsion": []}
    res_onoff = {"temp_int": [], "impulsion": []}

    for t in range(pasos):
        t_ext = perfil_ext[t]
        c_target = perfil_cons[t]

        # A) Control Difuso
        diff_cons_dif = c_target - modelo_difuso.temp_int
        imp_dif = evaluar_control_difuso(t_ext, diff_cons_dif)
        t_int_dif = modelo_difuso.actualizar(imp_dif, t_ext)
        res_difuso["temp_int"].append(round(t_int_dif, 2))
        res_difuso["impulsion"].append(imp_dif)

        # B) Control On/Off
        imp_onoff = ctrl_onoff.calcular_impulsion(modelo_onoff.temp_int, c_target)
        t_int_onoff = modelo_onoff.actualizar(imp_onoff, t_ext)
        res_onoff["temp_int"].append(round(t_int_onoff, 2))
        res_onoff["impulsion"].append(imp_onoff)

    metricas_difuso = calcular_metricas(
        res_difuso["temp_int"], perfil_cons, res_difuso["impulsion"]
    )
    metricas_onoff = calcular_metricas(
        res_onoff["temp_int"], perfil_cons, res_onoff["impulsion"]
    )

    return {
        "perfil_ext": perfil_ext,
        "perfil_cons": perfil_cons,
        "difuso": res_difuso,
        "onoff": res_onoff,
        "metricas": {
            "difuso": metricas_difuso,
            "onoff": metricas_onoff,
        },
    }