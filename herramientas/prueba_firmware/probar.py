import ctypes as C, os, sys, random
A=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(A,'..','..','luces'))
from teclado import *; from eq import eq_tecla
d=C.CDLL(sys.argv[1]); u8=C.c_uint8; ahora=C.c_uint32.in_dll(d,'ahora'); brillo=u8.in_dll(d,'brillo'); caps=C.c_int.in_dll(d,'caps'); rein=C.c_int.in_dll(d,'reinicios')
sal=((u8*3)*63).in_dll(d,'salida'); resp=(u8*32).in_dll(d,'respuesta')
def rx(p): assert len(p)<=32; d.recibir((u8*32)(*p.ljust(32,b'\0')))
def ver(): d.dibujar(); return [tuple(x) for x in sal]
def hsv(h,s,v): o=(u8*3)(); d.hsv(h,s,v,o); return tuple(o)
teclas=cargar_teclas(); LIBRE=[(7,7,7)]*63; R=random.Random(5)
rx(bytes([CMD_INFO])); assert list(resp[:4])==[CMD_INFO,PROTOCOLO,63,1]
assert ver()==LIBRE, 'sin datos de la PC no tiene que pintar nada'
for n in range(4000):   # el firmware y la vista previa tienen que dar exactamente lo mismo
    niv=[R.choice((0,1,51,254,255,R.randrange(256))) for _ in range(14)]; pic=[max(a,R.randrange(256)) for a in niv]
    e,t,s,p,f=R.randrange(3),R.randrange(256),R.randrange(256),R.random()<.5,R.randrange(81); brillo.value=R.choice((255,128,0,R.randrange(256)))
    rx(paquete_estilo(e,t,s,p,f)); rx(paquete_eq([x/255 for x in niv],[x/255 for x in pic])); v=ver()
    for k in teclas:
        h,s2,b=eq_tecla(niv,pic,k.b0,k.b1,k.fila,e,t,s,p,f); assert v[k.led]==hsv(h,s2,b*brillo.value//255),(n,k)
    assert v[61]==v[62]==(7,7,7)   # los LED que no son teclas (Bluetooth) no se tocan
brillo.value=255; px=[(R.randrange(256),)*3 for _ in range(63)]
for q in paquetes_pixeles(px): rx(q)
v=ver(); assert all(v[k.led]==px[k.led] for k in teclas)
for malo in (bytes([CMD_PIXELES,60,9|128]+[255]*27),bytes([CMD_PIXELES,255,127|128]+[255]*29),bytes([CMD_EQ,200]+[255]*30),bytes([CMD_ESTILO,99]),bytes(32),b'\xff'*32): rx(malo)
assert ver()==v, 'los paquetes inválidos se ignoran'
ahora.value+=1001; d.tarea(); assert ver()==LIBRE, 'si la PC se calla, vuelve al modo propio'
eq=paquete_eq([1]*14,[1]*14); rx(eq); assert ver()!=LIBRE; rx(bytes([CMD_SOLTAR])); assert ver()==LIBRE
rx(eq); assert d.tecla(3,1)&1; rx(eq); assert ver()==LIBRE, 'Fn+X le saca el control a la PC'
d.tecla(100,1); d.tecla(100,0); rx(eq); assert ver()!=LIBRE, 'Fn+C se lo devuelve'
caps.value=1; assert ver()[28]==(160,160,160); caps.value=0
d.tecla(101,1); ahora.value+=2000; d.tarea(); d.tecla(101,0); ahora.value+=5000; d.tarea(); assert rein.value==0
d.tecla(101,1); ahora.value+=3001; d.tarea(); d.tarea(); assert rein.value==1
print('FIRMWARE OK: 4000 cuadros idénticos a la vista previa')
