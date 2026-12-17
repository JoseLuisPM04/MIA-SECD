"""Motor de inferencia: encadenamiento hacia delante y hacia atrás.

No sabe nada del tema. Las reglas, las preguntas y los hechos incompatibles
le llegan desde el YAML.
"""

ESTRATEGIAS = {
    "prioridad": lambda regla: -regla.get("prioridad", 0),
    "especificidad": lambda regla: -len(regla["si"]),
    "orden": lambda regla: 0,
}


class Motor:
    def __init__(self, base, estrategia="prioridad", preguntar=None):
        self.base = base
        self.preguntas = base["preguntas"]
        self.incompatibles = base.get("incompatibles", [])
        self.reglas = sorted(base["reglas"], key=ESTRATEGIAS[estrategia])
        self.preguntar = preguntar  # función que consigue la respuesta del usuario

        self.hechos = {}        # hecho -> True o False 
        self.origen = {}        # hecho deducido -> regla que lo ha concluido
        self.en_curso = []      # reglas que se están comprobando 
        self.num_preguntas = 0

        premisas = {p for regla in self.reglas for p in regla["si"]}
        self.objetivos = {r["entonces"] for r in self.reglas} - premisas - set(self.preguntas)

    def disparar(self, regla):
        self.hechos[regla["entonces"]] = True
        self.origen[regla["entonces"]] = regla

    def averiguar(self, hecho):
        """Pregunta un hecho, salvo que sea incompatible con algo que ya es cierto."""
        for par in self.incompatibles:
            if hecho in par and any(self.hechos.get(h) for h in par if h != hecho):
                self.hechos[hecho] = False
                return
        self.num_preguntas += 1
        self.hechos.update(self.preguntar(self, hecho))

    def contradicciones(self):
        """Pares incompatibles que han acabado siendo ciertos a la vez."""
        return [par for par in self.incompatibles if all(self.hechos.get(h) for h in par)]

    #Hacia delante

    def preguntar_todo(self):
        """Hacia delante hay que reunir todos los datos antes de empezar a razonar."""
        usadas = {p for regla in self.reglas for p in regla["si"]}
        for hecho in self.preguntas:
            if hecho in usadas and hecho not in self.hechos:
                self.averiguar(hecho)

    def hacia_adelante(self):
        """Dispara reglas, de una en una, hasta que no quede ninguna que aporte algo."""
        while True:
            conflicto = [r for r in self.reglas
                         if not self.hechos.get(r["entonces"])
                         and all(self.hechos.get(p) for p in r["si"])]
            if not conflicto:
                return
            self.disparar(conflicto[0])  # la primera 

    #Hacia atrás

    def demostrar(self, hecho):
        """¿Es cierto este hecho? Primero intenta deducirlo y, si no puede, lo pregunta."""
        if hecho in self.hechos:
            return self.hechos[hecho]
        if hecho in [r["entonces"] for r in self.en_curso]:
            return False  # ya se está intentando demostrar: sería un ciclo

        for regla in self.reglas:
            if regla["entonces"] == hecho and self.comprobar(regla):
                self.disparar(regla)
                return True

        if hecho in self.preguntas:
            self.averiguar(hecho)
        else:
            self.hechos[hecho] = False
        return self.hechos[hecho]

    def comprobar(self, regla):
        """Intenta demostrar las premisas una a una y para en la primera que falla."""
        self.en_curso.append(regla)
        cumple = all(self.demostrar(p) for p in regla["si"])
        self.en_curso.pop()
        return cumple

    def hacia_atras(self):
        """Busca la siguiente conclusión y para en cuanto la encuentra.

        Devuelve la conclusión, o None si ya no queda nada que probar. Si se
        vuelve a llamar, sigue buscando otras conclusiones.
        """
        while True:
            abiertas = [r for r in self.reglas
                        if r["entonces"] in self.objetivos
                        and not self.hechos.get(r["entonces"])
                        and not any(self.hechos.get(p) is False for p in r["si"])]
            if not abiertas:
                return None

            pistas = self.pistas()
            con_pista = [r for r in abiertas if pistas & set(r["si"])]
            regla = (con_pista or abiertas)[0]
            if self.comprobar(regla):
                self.disparar(regla)
                return regla["entonces"]

    def pistas(self):
        """Hechos ciertos y todo lo que se podría llegar a deducir a partir de ellos."""
        pistas = {h for h, valor in self.hechos.items() if valor}
        for _ in self.reglas:
            pistas |= {r["entonces"] for r in self.reglas if pistas & set(r["si"])}
        return pistas
