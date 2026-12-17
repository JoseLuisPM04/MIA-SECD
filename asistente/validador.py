import yaml


def cargar_reglas(ruta_yaml):
    """Carga el archivo YAML con la base de conocimiento."""
    with open(ruta_yaml, "r", encoding="utf-8") as archivo:
        return yaml.safe_load(archivo)


class ValidadorReglas:
    def __init__(self, datos):
        self.preguntas = datos.get("preguntas", {})
        self.incompatibles = datos.get("incompatibles", [])
        self.reglas = datos.get("reglas", [])
        self.acciones = datos.get("acciones", {})
        self.errores = []
        self.advertencias = []

    def validar_premisas_huerfanas(self):
        """
        Detecta premisas en el 'si' de alguna regla que no estén en 'preguntas'
        ni sean deducidas por el 'entonces' de ninguna otra regla.
        """
        hechos_concluidos = {r["entonces"] for r in self.reglas if "entonces" in r}
        hechos_preguntables = set(self.preguntas.keys())

        for regla in self.reglas:
            r_id = regla.get("id", "desconocido")
            premisas = regla.get("si", [])
            for p in premisas:
                if p not in hechos_concluidos and p not in hechos_preguntables:
                    self.errores.append(
                        f"Premisa huérfana '{p}' en regla '{r_id}'."
                    )

    def validar_reglas_muertas(self):
        """
        Detecta reglas cuyas conclusiones no alimenten a otras reglas ni sean
        acciones, recomendaciones o diagnósticos finales.
        """
        todas_premisas = set()
        for r in self.reglas:
            todas_premisas.update(r.get("si", []))

        hechos_validos_finales = set(self.acciones.keys()).union(
            set(self.preguntas.keys())
        )

        for regla in self.reglas:
            r_id = regla.get("id", "desconocido")
            conclusion = regla.get("entonces")
            if conclusion and conclusion not in todas_premisas:
                # Comprueba si la conclusión es un hecho final válido
                # (acción, recomendación o deducción)
                es_meta_final = conclusion in hechos_validos_finales or any(
                    conclusion.startswith(pref)
                    for pref in [
                        "accion_",
                        "falta_",
                        "recomendacion_",
                        "diagnostico_",
                        "presion_",
                    ]
                )
                if not es_meta_final:
                    self.advertencias.append(
                        f"Advertencia: Regla '{r_id}' concluye '{conclusion}' "
                        "que no alimenta a otra regla ni es una acción final."
                    )

    def validar_ciclos(self):
        """Detecta dependencias circulares (bucles infinitos) mediante DFS."""
        grafo = {}
        for regla in self.reglas:
            conclusion = regla.get("entonces")
            for p in regla.get("si", []):
                if p not in grafo:
                    grafo[p] = []
                if conclusion:
                    grafo[p].append(conclusion)

        visitados = set()
        pila = set()

        def dfs(nodo, camino):
            visitados.add(nodo)
            pila.add(nodo)
            camino.append(nodo)

            for vecino in grafo.get(nodo, []):
                if vecino not in visitados:
                    if dfs(vecino, camino):
                        return True
                elif vecino in pila:
                    ciclo = camino[camino.index(vecino) :] + [vecino]
                    self.errores.append(f"Ciclo detectado: {' -> '.join(ciclo)}")
                    return True

            pila.remove(nodo)
            camino.pop()
            return False

        for nodo in list(grafo.keys()):
            if nodo not in visitados:
                dfs(nodo, [])

    def validar_incompatibilidades(self):
        """
        Verifica que una regla no requiera en su 'si' dos hechos
        declarados incompatibles.
        """
        for regla in self.reglas:
            r_id = regla.get("id", "desconocido")
            premisas = set(regla.get("si", []))
            for par in self.incompatibles:
                if len(par) == 2:
                    h1, h2 = par[0], par[1]
                    if h1 in premisas and h2 in premisas:
                        self.errores.append(
                            f"Incompatibilidad detectada en regla '{r_id}': "
                            f"'{h1}' y '{h2}' no pueden ser verdaderos al mismo tiempo."
                        )

    def ejecutar_validaciones(self):
        self.validar_premisas_huerfanas()
        self.validar_reglas_muertas()
        self.validar_ciclos()
        self.validar_incompatibilidades()

        # Una base de conocimiento es válida si NO contiene errores fatales
        return {
            "valido": len(self.errores) == 0,
            "errores": self.errores,
            "advertencias": self.advertencias,
        }


def validar_base(ruta_yaml="conocimiento/reglas.yaml"):
    """Punto de entrada principal para validar la base de conocimiento."""
    datos = cargar_reglas(ruta_yaml)
    validador = ValidadorReglas(datos)
    return validador.ejecutar_validaciones()