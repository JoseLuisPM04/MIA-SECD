import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from asistente.difuso import (
    evaluar_control_difuso,
    memb_temp_exterior,
    memb_diff_consigna,
    memb_temp_impulsion_set,
)


def graficar_membresias(guardar_ruta=None):
    """
    Genera los gráficos 2D de las funciones de membresía para las variables
    de entrada (temp_exterior, diff_consigna) y de salida (temp_impulsion).
    """
    fig, axes = plt.subplots(3, 1, figsize=(9, 10))
    fig.suptitle(
        "Funciones de Membresía del Controlador Difuso",
        fontsize=14,
        fontweight="bold",
    )

    # 1. Entrada 1: Temperatura Exterior (-5 °C a 20 °C)
    x_ext = np.linspace(-5, 20, 500)
    mf_ext = [memb_temp_exterior(val) for val in x_ext]
    axes[0].plot(
        x_ext, [m["muy_fria"] for m in mf_ext], label="muy_fria", color="blue"
    )
    axes[0].plot(
        x_ext, [m["fria"] for m in mf_ext], label="fria", color="cyan"
    )
    axes[0].plot(
        x_ext, [m["templada"] for m in mf_ext], label="templada", color="orange"
    )
    axes[0].set_title("Entrada 1: Temperatura Exterior (°C)")
    axes[0].set_xlabel("°C")
    axes[0].set_ylabel("Grado de membresía (μ)")
    axes[0].grid(True, linestyle="--", alpha=0.6)
    axes[0].legend(loc="upper right")

    # 2. Entrada 2: Diferencia con la Consigna (-3 °C a +6 °C)
    x_diff = np.linspace(-3, 6, 500)
    mf_diff = [memb_diff_consigna(val) for val in x_diff]
    axes[1].plot(
        x_diff, [m["pasada"] for m in mf_diff], label="pasada", color="purple"
    )
    axes[1].plot(
        x_diff,
        [m["en_consigna"] for m in mf_diff],
        label="en_consigna",
        color="green",
    )
    axes[1].plot(
        x_diff,
        [m["falta_poco"] for m in mf_diff],
        label="falta_poco",
        color="orange",
    )
    axes[1].plot(
        x_diff,
        [m["falta_mucho"] for m in mf_diff],
        label="falta_mucho",
        color="red",
    )
    axes[1].set_title("Entrada 2: Diferencia con la Consigna (°C)")
    axes[1].set_xlabel("°C (Consigna - Temp_Interior)")
    axes[1].set_ylabel("Grado de membresía (μ)")
    axes[1].grid(True, linestyle="--", alpha=0.6)
    axes[1].legend(loc="upper right")

    # 3. Salida: Temperatura de Impulsión del Agua (30 °C a 70 °C)
    x_imp = np.linspace(30, 70, 500)
    mf_imp = [memb_temp_impulsion_set(val) for val in x_imp]
    axes[2].plot(
        x_imp, [m["baja"] for m in mf_imp], label="baja", color="green"
    )
    axes[2].plot(
        x_imp, [m["media"] for m in mf_imp], label="media", color="orange"
    )
    axes[2].plot(
        x_imp, [m["alta"] for m in mf_imp], label="alta", color="red"
    )
    axes[2].set_title("Salida: Temperatura de Impulsión del Agua (°C)")
    axes[2].set_xlabel("°C")
    axes[2].set_ylabel("Grado de membresía (μ)")
    axes[2].grid(True, linestyle="--", alpha=0.6)
    axes[2].legend(loc="upper right")

    plt.tight_layout()
    if guardar_ruta:
        plt.savefig(guardar_ruta, dpi=300)
        print(f"Gráfica de membresías guardada en: {guardar_ruta}")
    else:
        plt.show()
    plt.close()


def graficar_superficie_3d(guardar_ruta=None):
    """
    Genera el gráfico tridimensional (3D) de la superficie de control difuso.
    - Eje X: Temp. Exterior (-5 a 20 °C)
    - Eje Y: Diferencia Consigna (-3 a +6 °C)
    - Eje Z: Temp. Impulsión (30 a 70 °C)
    """
    x_ext = np.linspace(-5, 20, 40)
    y_diff = np.linspace(-3, 6, 40)
    X, Y = np.meshgrid(x_ext, y_diff)
    Z = np.zeros_like(X)

    for i in range(X.shape[0]):
        for j in range(X.shape[1]):
            Z[i, j] = evaluar_control_difuso(X[i, j], Y[i, j])

    fig = plt.figure(figsize=(10, 7))
    ax = fig.add_subplot(111, projection="3d")
    surf = ax.plot_surface(
        X, Y, Z, cmap="coolwarm", edgecolor="none", alpha=0.9
    )
    ax.set_title(
        "Superficie de Control Difuso 3D (Mamdani)",
        fontsize=13,
        fontweight="bold",
    )
    ax.set_xlabel("Temp. Exterior (°C)", fontsize=10, labelpad=10)
    ax.set_ylabel("Diff. Consigna (°C)", fontsize=10, labelpad=10)
    ax.set_zlabel("Temp. Impulsión (°C)", fontsize=10, labelpad=10)
    fig.colorbar(surf, ax=ax, shrink=0.5, aspect=10, label="Impulsión (°C)")

    if guardar_ruta:
        plt.savefig(guardar_ruta, dpi=300)
        print(f"Superficie 3D guardada en: {guardar_ruta}")
    else:
        plt.show()
    plt.close()


def graficar_simulacion(resultados_sim, guardar_ruta=None):
    """
    Grafica la evolución temporal a 24 horas comparando el Control Difuso
    frente al On/Off.
    """
    perfil_ext = resultados_sim["perfil_ext"]
    perfil_cons = resultados_sim["perfil_cons"]
    difuso = resultados_sim["difuso"]
    onoff = resultados_sim["onoff"]

    minutos = np.arange(len(perfil_ext))
    horas = minutos / 60.0

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
    fig.suptitle(
        "Simulación Térmica 24H: Control Difuso vs Control On/Off",
        fontsize=14,
        fontweight="bold",
    )

    # Subplot 1: Temperaturas de la vivienda (Interiores, Exterior y Consigna)
    ax1.plot(horas, perfil_cons, "k--", linewidth=2, label="Consigna IDAE (°C)")
    ax1.plot(horas, perfil_ext, "g:", linewidth=1.5, label="Temp. Exterior (°C)")
    ax1.plot(
        horas, difuso["temp_int"], "b-", linewidth=2, label="Temp. Int (Difuso)"
    )
    ax1.plot(
        horas,
        onoff["temp_int"],
        "r-",
        linewidth=1.5,
        alpha=0.8,
        label="Temp. Int (On/Off)",
    )
    ax1.set_ylabel("Temperatura (°C)")
    ax1.set_title("Evolución de la Temperatura Interior de la Vivienda")
    ax1.grid(True, linestyle="--", alpha=0.6)
    ax1.legend(loc="upper right")

    # Subplot 2: Modulación de la temperatura de agua enviada a los radiadores
    ax2.plot(
        horas,
        difuso["impulsion"],
        "b-",
        linewidth=2,
        label="Impulsión Agua (Difuso)",
    )
    ax2.step(
        horas,
        onoff["impulsion"],
        "r-",
        linewidth=1.5,
        alpha=0.8,
        label="Impulsión Agua (On/Off)",
        where="post",
    )
    ax2.set_xlabel("Tiempo (Horas)")
    ax2.set_ylabel("Temp. Impulsión Radiadores (°C)")
    ax2.set_title("Modulación de la Temperatura del Agua de Impulsión")
    ax2.grid(True, linestyle="--", alpha=0.6)
    ax2.legend(loc="upper right")

    plt.tight_layout()
    if guardar_ruta:
        plt.savefig(guardar_ruta, dpi=300)
        print(f"Gráfica de simulación guardada en: {guardar_ruta}")
    else:
        plt.show()
    plt.close()