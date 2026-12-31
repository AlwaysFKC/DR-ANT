"""Modelo 3D de la antena DR-ANT a 5.5 GHz (mm). Genera STEP, STL y las vistas de la propuesta.
Medidas del modelo electromagnetico: varilla 12.8 x 0.9, anillo 13.6, disco 54.5, faldon 13.6 bajo la placa, placa 0.8.
Orientativo (no sale de la simulacion): espesor del faldon, holgura de las varillas, posicion exacta de interruptores y conector.
Requiere cadquery y pyvista. Uso: python antena_3d.py"""
from pathlib import Path
import math, cadquery as cq, pyvista as pv
O=Path(__file__).resolve().parent
RD,HV,RA,DD,HF,TP=0.45,12.8,13.6,54.5,13.6,0.8          # radio y alto de varilla, anillo, disco, faldon, placa
DSW=1.5                                                  # interruptor pegado a la varilla: 1 mm mas de pista cambia las cargas
CU=0.035;HOL=1.5                                         # cobre y radio de la holgura
pos=[(RA*math.cos(math.radians(60*i)),RA*math.sin(math.radians(60*i))) for i in range(6)]
cil=lambda r,z0,z1,p=[(0,0)]:cq.Workplane('XY',origin=(0,0,z0)).pushPoints(p).circle(r).extrude(z1-z0)
P={}
P['placa']=(cil(DD/2-.3,-TP-CU,-CU).cut(cil(RD,-2,1,pos+[(0,0)])),'#2F6B4F')
P['tierra_cobre']=(cil(DD/2-.3,-CU,0).cut(cil(HOL,-1,1,pos+[(0,0)])),'#C98B5E')
P['faldon']=(cil(DD/2,-TP-HF,0).cut(cil(DD/2-.3,-TP-HF-1,1)),'#C98B5E')
P['varilla_central']=(cil(RD,-TP-.6,HV),'#C8501E')
P['varillas_parasitas']=(cil(RD,-TP-.6,HV,pos),'#D9B44A')
sw=pads=None
for i in range(6):
    b=cq.Workplane('XY').box(1.5,1.1,.55).translate((RA+DSW,0,-TP-CU-.28)).rotate((0,0,0),(0,0,1),60*i)
    c=cq.Workplane('XY')
    c=cq.Workplane('XY').pushPoints([(RA+DSW+1.5,-.6),(RA+DSW+1.5,.6)]).box(1.0,.5,.5).translate((0,0,-TP-CU-.25)).rotate((0,0,0),(0,0,1),60*i)
    sw=b if sw is None else sw.union(b);pads=c if pads is None else pads.union(c)
P['interruptores_SP4T']=(sw,'#1B1F24');P['bobinas_y_condensadores']=(pads,'#D8D3C5')
P['conector_SMA']=(cq.Workplane('XY').box(6.35,6.35,1.6).translate((0,0,-TP-CU-1.4)).union(cil(3.1,-12,-TP-CU-2)),'#D4B25A')
A=cq.Assembly(name='DR-ANT_5G5')
for n,(s,c) in P.items():
    r,g,b=(int(c[i:i+2],16)/255 for i in(1,3,5));A.add(s,name=n,color=cq.Color(r,g,b))
A.export(str(O/'DR-ANT_antena_5.5GHz.step'))
cq.exporters.export(cq.Workplane(obj=A.toCompound()),str(O/'DR-ANT_antena_5.5GHz.stl'),tolerance=.02,angularTolerance=.1)
def malla(s):
    v,t=s.val().tessellate(.01,.08) if len(s.vals())==1 else cq.Compound.makeCompound(s.vals()).tessellate(.01,.08)
    import numpy as np
    return pv.PolyData(np.array([q.toTuple() for q in v]),np.hstack([[3,*q] for q in t]))
M={n:(malla(s),c) for n,(s,c) in P.items()}
def vista(f,cam,foco,zoom):
    p=pv.Plotter(off_screen=True,window_size=(1500,1200),lighting='three lights');p.set_background('white')
    for n,(m,c) in M.items():
        met=n in('tierra_cobre','faldon','varilla_central','varillas_parasitas','conector_SMA')
        p.add_mesh(m,color=c,smooth_shading=True,split_sharp_edges=True,specular=.35 if met else .1,specular_power=18,ambient=.28,diffuse=.75)
        p.add_mesh(m.extract_feature_edges(40),color='#3A2A20',line_width=1.6)
    p.camera_position=[cam,foco,(0,0,1)];p.camera.parallel_projection=True;p.camera.parallel_scale=zoom;p.enable_anti_aliasing('ssaa')
    # coordenadas de pantalla de puntos utiles para poner rotulos
    p.show(auto_close=False);p.screenshot(str(O/f));
    ren=p.renderer;out={}
    for k,q in {'fed':(0,0,HV),'fed0':(0,0,0),'par':(*pos[1],HV),'par0':(*pos[1],0),'p0':(*pos[0],0),'p0t':(*pos[0],HV),'p5t':(*pos[5],HV),'p5':(*pos[5],0),'p3t':(*pos[3],HV),'sw':((RA+DSW)*math.cos(math.radians(300)),(RA+DSW)*math.sin(math.radians(300)),-1.4),'sma':(0,0,-12)}.items():
        ren.SetWorldPoint(*q,1);ren.WorldToDisplay();d=ren.GetDisplayPoint();out[k]=(round(d[0]),round(1200-d[1]))
    p.close();return out
import json
pts={'arriba':vista('vista_arriba.png',(64,-58,58),(0,0,-2),28),'abajo':vista('vista_abajo.png',(22,-38,-92),(0,0,-6),29.5)}
json.dump(pts,open(O/'rotulos.json','w'),indent=1)
bb=A.toCompound().BoundingBox();print('caja mm',round(bb.xlen,2),round(bb.ylen,2),round(bb.zmin,2),round(bb.zmax,2),pts)
