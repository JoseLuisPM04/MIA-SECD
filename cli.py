"""Puerta de entrada al programa: diagnosticar y probar."""

import argparse
import sys
from pathlib import Path

import yaml

from asistente.explicacion import como, por_que
from asistente.motor import ESTRATEGIAS, Motor

from asistente.validador import validar_base
from asistente.simulacion import simular_sistema
from asistente.graficas import  graficar_membresias, graficar_simulacion, graficar_superficie_3d


RAIZ = Path(__file__).parent
REGLAS = RAIZ / "conocimiento" / "reglas.yaml"
CASOS = RAIZ / "conocimiento" / "casos.yaml"

SI = ("s", "si", "sí")
NO = ("n", "no")
POR_QUE = ("?", "p", "por que", "por qué", "porque")


def cargar_yaml(ruta):
    with open(ruta, encoding="utf-8") as archivo:
        return yaml.safe_load(archivo)


def leer(texto):
    return input(texto).strip().lower()


def preguntar_por_teclado(motor, hecho):
    """Devuelve un diccionario con los hechos que aclara la respuesta."""
    for multiple in motor.base.get("preguntas_multiples", []):
        if hecho in multiple["opciones"].values():
            return preguntar_opcion(motor, hecho, multiple)

    while True:
        respuesta = leer(f"\n{motor.preguntas[hecho]} [s / n / ?] ")
        if respuesta in SI:
            return {hecho: True}
        if respuesta in NO:
            return {hecho: False}
        if respuesta in POR_QUE:
            print(por_que(motor, hecho))
        else:
            print("Responde s (sí), n (no) o ? (¿por qué me lo preguntas?).")


def preguntar_opcion(motor, hecho, multiple):
    """Una pregunta con varias opciones: la elegida es cierta y las demás, falsas."""
    opciones = multiple["opciones"]
    print(f"\n{multiple['texto']}")
    print("  " + ", ".join(opciones))
    while True:
        respuesta = leer("Escribe uno de la lista, ninguno o ?: ")
        if respuesta in POR_QUE:
            print(por_que(motor, hecho))
            continue
        elegida = respuesta.upper().replace(".", "").replace(" ", "")
        if elegida in opciones or respuesta in ("ninguno", *NO):
            return {h: h == opciones.get(elegida) for h in opciones.values()}
        print("Eso no está en la lista.")


# DIAGNOSTICO

def mostrar_conclusiones(motor, conclusiones):
    acciones = motor.base.get("acciones", {})
    print("\nCONCLUSIÓN")
    for hecho in conclusiones:
        print(f"  * {acciones.get(hecho, hecho)}")
    print(f"  Reglas usadas: {', '.join(r['id'] for r in motor.origen.values())}"
          f"  |  Preguntas hechas: {motor.num_preguntas}")


def diagnosticar(args):
    base = cargar_yaml(REGLAS)
    sistema = base.get("sistema", {})
    motor = Motor(base, args.estrategia, preguntar_por_teclado)
    for hecho in args.hechos:
        if hecho not in motor.preguntas:
            print(f"El hecho '{hecho}' no está en las preguntas de la base.")
            return 1
        motor.hechos[hecho] = True

    print(f"{sistema.get('nombre', 'Sistema experto')} · {sistema.get('modelos', '')}")
    print(f"Encadenamiento hacia {args.modo} · estrategia: {args.estrategia}")

    if args.modo == "adelante":
        if not args.hechos:
            motor.preguntar_todo()
        motor.hacia_adelante()
        for par in motor.contradicciones():
            print(f"\nAVISO: {' y '.join(par)} no pueden ser ciertos a la vez. Revisa las respuestas.")
        conclusiones = [h for h in motor.origen if h in motor.objetivos]
        if conclusiones:
            mostrar_conclusiones(motor, conclusiones)
            if leer("\nEscribe «como» para ver cómo lo he concluido, o Enter para terminar: ") in ("como", "cómo", "c"):
                for hecho in conclusiones:
                    print(como(motor, hecho))
            return 0
    else:
        conclusion = motor.hacia_atras()
        while conclusion:
            mostrar_conclusiones(motor, [conclusion])
            opcion = leer("\n«como» = cómo lo he concluido · «seguir» = buscar más causas · Enter = terminar: ")
            if opcion in ("como", "cómo", "c"):
                print(como(motor, conclusion))
                opcion = leer("\n«seguir» = buscar más causas · Enter = terminar: ")
            if opcion not in ("seguir", "s"):
                return 0
            conclusion = motor.hacia_atras()

    print(f"\n{sistema.get('sin_conclusion', 'No se cumple ninguna regla.') if not motor.origen else 'No hay más conclusiones.'}")
    return 0

def fallos_del_caso(base, caso, estrategia):
    """Resuelve un caso con los dos encadenamientos y devuelve la lista de fallos."""
    respuestas = {h: v in (True, "si", "sí") for h, v in (caso.get("respuestas") or {}).items()}
    espera = caso.get("espera") or []
    no_espera = caso.get("no_espera") or []
    fallos = []

    conocidos = set(base["preguntas"]) | {r["entonces"] for r in base["reglas"]}
    for hecho in [*respuestas, *espera, *no_espera]:
        if hecho not in conocidos:
            fallos.append(f"'{hecho}' no existe en la base (¿está mal escrito?)")

    def contestar(motor, hecho):
        return {hecho: respuestas.get(hecho, False)} 

    adelante = Motor(base, estrategia)
    adelante.hechos = dict(respuestas)
    adelante.hacia_adelante()
    atras = Motor(base, estrategia, contestar)

    for nombre, cumple in (("adelante", adelante.hechos.get), ("atrás", atras.demostrar)):
        fallos += [f"hacia {nombre}: falta {h}" for h in espera if not cumple(h)]
        fallos += [f"hacia {nombre}: sobra {h}" for h in no_espera if cumple(h)]
        if not espera:  
            fallos += [f"hacia {nombre}: sobra {h}" for h in sorted(adelante.objetivos)
                       if h not in no_espera and cumple(h)]
    return fallos


def probar(args):
    base = cargar_yaml(REGLAS)
    casos = cargar_yaml(CASOS)["casos"]
    fallidos = []
    for caso in casos:
        fallos = fallos_del_caso(base, caso, args.estrategia)
        print(f"{'FALLA' if fallos else 'ok   '}  {caso['id']}  {caso['descripcion']}")
        for fallo in fallos:
            print(f"         - {fallo}")
        if fallos:
            fallidos.append(caso["id"])

    print(f"\n{len(casos) - len(fallidos)} de {len(casos)} casos correctos (estrategia: {args.estrategia}).")
    if fallidos:
        print(f"Fallan: {', '.join(fallidos)}")
    return 1 if fallidos else 0

# VALIDACIÓN

def validar(args):
    """Ejecuta la validación estática de la base de conocimiento."""
    ruta = args.archivo or REGLAS
    print(f"🔍 Validando la base de conocimiento: {ruta}...\n")
    try:
        resultado = validar_base(ruta)
    except Exception as e:
        print(f"Error al cargar o procesar la base de conocimiento: {e}")
        return 1

    if resultado.get("advertencias"):
        print("ADVERTENCIAS:")
        for adv in resultado["advertencias"]:
            print(f" • {adv}")
        print()
    else:
        print("No se encontraron advertencias")

    if resultado.get("errores"):
        print("ERRORES CRÍTICOS DETECTADOS:")
        for err in resultado["errores"]:
            print(f" • {err}")
        print("\nLa base de conocimiento NO es válida.")
        return 1
    else:
        print("No se encontraron errores")

    print("¡La base de conocimiento es completamente VÁLIDA!")
    return 0

# SIMULACIÓN

def simular(args):
    """Ejecuta la simulación del control difuso Mamdani vs On/Off."""
    print("Ejecutando simulación térmica 24H (Control Difuso vs On/Off)...\n")
    resultados = simular_sistema()
    metricas = resultados["metricas"]

    print("==================================================")
    print("INFORME DE RENDIMIENTO Y MÉTRICAS TÉRMICAS")
    print("==================================================")
    print("• Control Difuso (Mamdani):")
    print(f" - Error MAE Confort : {metricas['difuso']['error_mae']} °C")
    print(f" - Esfuerzo Control  : {metricas['difuso']['esfuerzo_control']} unidades")
    print("• Control On/Off (Histéresis):")
    print(f" - Error MAE Confort : {metricas['onoff']['error_mae']} °C")
    print(f" - Esfuerzo Control  : {metricas['onoff']['esfuerzo_control']} unidades")
    print("==================================================\n")

    if not getattr(args, "no_plots", False):
        print("Generando representaciones visuales...")
        graficar_membresias("membresias.png")
        graficar_superficie_3d("superficie_3d.png")
        graficar_simulacion(resultados, "simulacion.png")

    return 0


# MAIN
def main():
    parser = argparse.ArgumentParser(description="Sistema experto para la calefacción de casa")
    ordenes = parser.add_subparsers(dest="orden", required=True)

    p = ordenes.add_parser("diagnosticar", help="hace preguntas hasta llegar a una conclusión")
    p.add_argument("--modo", choices=["atras", "adelante"], default="atras", help="tipo de encadenamiento")
    p.add_argument("--estrategia", choices=ESTRATEGIAS, default="prioridad", help="resolución de conflictos")
    p.add_argument("--hechos", nargs="+", default=[], metavar="HECHO", help="hechos que ya se saben")
    p.set_defaults(funcion=diagnosticar)

    p = ordenes.add_parser("probar", help="pasa todos los casos de casos.yaml")
    p.add_argument("--estrategia", choices=ESTRATEGIAS, default="prioridad", help="resolución de conflictos")
    p.set_defaults(funcion=probar)

    p = ordenes.add_parser(
    "validar",
    help="valida la integridad lógica de la base de conocimiento YAML",
    )
    p.add_argument(
        "--archivo",
        type=Path,
        default=REGLAS,
        help="ruta al archivo YAML de reglas",
    )
    p.set_defaults(funcion=validar)

    p = ordenes.add_parser(
        "simular",
        help="ejecuta la simulación térmica 24H (Difuso vs On/Off)",
    )
    p.add_argument(
        "--no-plots",
        action="store_true",
        help="desactiva la generación visual de gráficas",
    )
    p.set_defaults(funcion=simular)

    args = parser.parse_args()
    try:
        return args.funcion(args)
    except yaml.YAMLError as error:
        print(f"El YAML está mal escrito:\n{error}")
    except FileNotFoundError as error:
        print(f"No encuentro el archivo {error.filename}")
    except (KeyboardInterrupt, EOFError):
        print("\nDiagnóstico cancelado.")
    return 1


if __name__ == "__main__":
    sys.exit(main())