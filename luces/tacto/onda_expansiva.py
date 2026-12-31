from utiles import *

NOMBRE = "Onda expansiva"
DESCRIPCION = "De cada tecla sale un anillo de luz que recorre todo el teclado. Si tocás varias, las ondas se cruzan."


class Modo(Tacto):
    DURA = 1.6

    def pintar(self, teclas):
        sal = []
        for k in teclas:
            c = NEGRO
            for q in self.toques:
                edad = self.t - q.t
                if edad < self.DURA:
                    d = ((k.x * 15 - q.x) ** 2 + ((k.fila - q.fila) * 1.15) ** 2) ** 0.5
                    luz = limitar(1.25 - abs(d - edad * 11) / 1.1) * (1 - edad / self.DURA) ** 0.8
                    c = brillar(c, hsv(q.tono + d * 0.012, 1, luz))
            sal.append(c)
        return sal
