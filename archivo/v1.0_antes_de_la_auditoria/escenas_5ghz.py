"""Escenas a 5.5 GHz para la propuesta. MODELO, NO MEDICION. Guarda las caracteristicas de cada escena; las tablas las hace analisis_5ghz.py.
Uso: GHZ=5.5 ECO_DB=11 python escenas_5ghz.py GRUPO PROCESOS CARPETA_SALIDA"""
import sys,pickle,time
import casos_dificiles as D
from multiprocessing import Pool
P5=[('5"',p) for p in('constante','variable','intermitente','lenta')]
#        d (router-receptor), R1 (router-helice), R2 (helice-receptor) en m; nivel del router B (dB); escenas sin dron; casos
G={'mesa':((3,2.5,2.5),-35,240,P5+[('10"','lenta')]),
   'lejos6':((5,6,6),-35,160,[('5"','constante'),('5"','intermitente')]),
   'lejos10':((8,10,10),-35,160,[('5"','constante'),('5"','intermitente'),('10"','intermitente')]),
   'mismo_canal':((3,2.5,2.5),-5,160,[('5"','constante'),('5"','intermitente')])}
ND=50
if __name__=='__main__':
    g=sys.argv[1];geo,ib,NZ,CS=G[g];S0=9000000+100000*list(G).index(g);T=time.time()
    J=[(S0+i,0,.1,'',ib,1,geo) for i in range(NZ)]+[(S0+5000+1000*c+i,*D.Q[h],p,ib,1,geo) for c,(h,p) in enumerate(CS) for i in range(ND)]
    with Pool(int(sys.argv[2])) as p:X=p.map(D.escena,J,5)
    pickle.dump((NZ,CS,ND,X),open(f'{sys.argv[3]}/{g}.pkl','wb'));print(g,len(J),'escenas',round(time.time()-T),'s')
