from utiles import *

NOMBRE = "Mapa de calor"
DESCRIPCION = "Las teclas que más usás se van calentando, de azul a rojo, y contagian a sus vecinas. Al descansar, se enfrían."
CALOR = [(0, 0, 0), (0, 0.05, 0.7), (0, 0.6, 0.7), (0.1, 0.9, 0), (1, 0.7, 0), (1, 0.05, 0), (1, 0.55, 0.45)]


class Modo(Tacto):
    def iniciar(self):
        self.calor, self.cerca = {}, vecinas(list(self.lugares.values()))

    def al_tocar(self, toque):
        self.calor[toque.nombre] = min(1.0, self.calor.get(toque.nombre, 0) + 0.24)
        for n in self.cerca[toque.nombre]:
            self.calor[n] = min(1.0, self.calor.get(n, 0) + 0.07)

    def pintar(self, teclas):
        self.calor = {n: c - self.dt * (0.025 + 0.05 * c) for n, c in self.calor.items() if c > 0.01}
        return [rampa(self.calor.get(k.nombre, 0), CALOR) for k in teclas]
