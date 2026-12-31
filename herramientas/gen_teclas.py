# Genera el mapa de teclas para la PC (teclas.json) y para el firmware (mapa_eq.h) desde keyboard.json
import json,sys
k=json.load(open(sys.argv[1],encoding='utf8')); nom="Esc 1 2 3 4 5 6 7 8 9 0 - = Borrar Tab Q W E R T Y U I O P [ ] \\ Mayús A S D F G H J K L ; ' Enter Shift Z X C V B N M , . / ShiftD Ctrl Win Alt Espacio AltGr Fn Menú CtrlD".split()
lay=k['layouts']['LAYOUT_60_ansi']['layout']; assert len(lay)==61==len(nom)
L=k['rgb_matrix']['layout']; leds={tuple(l['matrix']):i for i,l in enumerate(L) if l['flags']}; B=14; paso=15/B; sal=[]; tabla=[(0,0,255)]*len(L)
for n,t in zip(nom,lay):
    i=leds[tuple(t['matrix'])]; w=t.get('w',1); x=t['x']; cx=x+w/2
    b=[j for j in range(B) if x<=(j+.5)*paso<x+w] or [min(B-1,int(cx/paso))]
    tabla[i]=(b[0],b[-1],t['y'])
    sal.append(dict(led=i,nombre=n,x=round(cx/15,4),y=t['y']/4,fila=t['y'],b0=b[0],b1=b[-1],rect=[x,t['y'],w]))
for f in range(5): # cada banda tiene que aparecer en todas las filas
    assert {j for s in sal if s['fila']==f for j in range(s['b0'],s['b1']+1)}==set(range(B)),f
json.dump(sal,open(sys.argv[2],'w',encoding='utf8'),ensure_ascii=False,indent=0)
open(sys.argv[3],'w',encoding='utf8',newline='\n').write('// Generado desde keyboard.json: {primera banda, última banda, fila} por LED. Fila 255 = LED que no es de una tecla.\n#pragma once\n#include <stdint.h>\n#define EQ_LEDS %d\nstatic const uint8_t mapa_eq[EQ_LEDS][3] = {\n%s};\n'%(len(L),''.join('    {%d, %d, %d},\n'%t for t in tabla)))
print('ok',len(L),'leds;',sal[56])
