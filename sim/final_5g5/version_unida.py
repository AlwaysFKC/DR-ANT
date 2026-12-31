"""Version unida: ESPAR de 7 varillas (patrones openEMS/NEC de DR-ANT) + radio coherente de 2 canales (detector de HUSH) a 2.442 GHz.
MODELO, NO MEDICION. Cambia solo la antena; mismo detector y tiempo (6 sectores x 0.9 s).
Supuestos heredados de HUSH: trafico continuo, fluctuacion residual de la directa 2.2e-4 (-73 dB), 8 reflexiones, 2 personas y 1 ventilador.
Umbral: 100 escenas sin dron; falsas alarmas: otras 100; deteccion: 100 con dron.  Uso: python version_unida.py
Tambien: ESP32 (solo amplitud, 500 tramas/s, ganancia con 0.1 dB de variacion) con la misma helice."""
import sys,itertools,os
for v in('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[v]='1'
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'sim'),str(R/'sim'/'ems')]
import k_dron_mejorado as K
import isac_scene as S
from ems_antenna import EmsAntenna
from espar_nec import termination_set as TS
import modelo_antena as MA
FG=float(os.environ.get('GHZ',2.442));ES=FG/2.442;FIJA=MA.FIJA if ES>1.01 else [3]*6                     # GHZ=5.5: antena escalada; mismo tiempo, muestreo y bandas escalados
lam=3e8/(FG*1e9);K.k=2*np.pi/lam;k=K.k
if ES>1.01:K.fr=22500;K.n=6750;K.t=np.arange(K.n)/K.fr;K.BASE=np.exp(2j*np.pi*np.outer(K.t,np.arange(-180,181,3.)))
n,fr,t,Z=K.n,K.fr,K.t,K.Z;AV=2000*1e4/fr                              # promedio de ruido por muestra
f=abs(np.fft.fftfreq(n,1/fr));HI=(f>float(os.environ.get('BANDA_HZ',750)))&(f<1510);REF=(f>1900)&(f<4500)
B=K.BASE;BG=np.linalg.inv(B.conj().T@B+1e-6*np.eye(B.shape[1]))@B.conj().T
SEC=np.arange(0,360,60)
FAN=float(os.environ.get('VENTILADOR',1))   # 0 = ventilador apagado
_A={}
def ant(m):
    if m not in _A:
        a=S.Antenna() if m=='nec' else MA.Antena(R/'sim/out/espar_ems_15.npz',MA.cargas(FG*1e9)) if ES>1.01 else EmsAntenna(npz=R/'sim/out/espar_ems_15.npz')
        a.idx=np.where(a.ok)[0];a.gs=np.stack([a.pattern(a.idx,p) for p in SEC]);_A[m]=a
    return _A[m]
def punta(y):
    y=y-B@(BG@y);P=abs(np.fft.fft(y*np.hanning(n)))**2;return P[HI].mean()/P[REF].mean()
def rot_inercia(r,sig,fs,Rh,b,dt):
    """Como K.rot, pero la irregularidad de giro es suave (variaciones de menos de 10 Hz, 1% rms de velocidad): un rotor tiene inercia."""
    s=np.zeros(n,complex);x=np.linspace(.25,1,8)*Rh
    for f0,p in fs:
        w=sum(r.normal()*np.sin(2*np.pi*q*t+r.uniform(0,6)) for q in r.uniform(1,10,4))/2**.5
        j=2*np.pi*f0/b*.01*np.cumsum(w)/fr
        for q in range(b):s+=np.exp(1j*k*1.6*np.outer(np.cos(2*np.pi*f0/b*(t+dt)+p+j+2*np.pi*q/b),x)).mean(1)
    return s/np.sqrt(np.mean(abs(s-s.mean())**2))*np.sqrt(sig)
if os.environ.get('INERCIA','1')=='1':K.rot=rot_inercia
def puntas(Y):
    Y=Y-(Y@BG.T)@B.T;P=abs(np.fft.fft(Y*np.hanning(n),axis=1))**2;return P[:,HI].mean(1)/P[:,REF].mean(1)
def escena(r,c,h):
    d,R1,R2,e,sig,Rp,nr,ib,fl=c
    N=10**((-95-(e+20*np.log10(lam/(4*np.pi*d))))/10)
    aA=r.uniform(0,360);aD=aA+r.uniform(45,315);aB=aA+r.uniform(60,300);u=lambda:r.uniform(0,360)
    G=lambda s,x:np.sqrt(s/(4*np.pi))*d/(R1*x)
    az=[aA]+[u() for _ in range(8)];hh=np.r_[1,.12*Z(r,8)]
    bz=[aB]+[u() for _ in range(5)];bb=np.r_[1,np.ones(5)*10**(-13/20)]*10**(ib/20)
    f0=r.uniform(300,600) if Rp<.1 else r.uniform(150,300)
    fs=[(f0*(1+r.uniform(-.03,.03)),r.uniform(0,6)) for _ in range(nr)];ff=[(r.uniform(50,90),1.)];af,a1,a2=u(),u(),u()
    W={}
    for m in('ems','nec'):
        a=ant(m);g=lambda i:np.stack([a.pattern(i,p) for p in az],-1)@hh
        gb=lambda i:np.stack([a.pattern(i,p) for p in bz],-1)
        hs=g(a.idx);est=hs+Z(r,len(hs))*.1*np.sqrt(np.mean(abs(hs)**2))          # medida por estado, error -20 dB
        cost=abs(est)**2*fl**2+(abs(gb(a.idx)*bb)**2).sum(-1)/2000+N/2000
        gs=abs(a.gs)*10**(r.normal(0,1,a.gs.shape)/20)                             # patron calibrado con 1 dB de error
        W['reconf_'+m]=(a,a.idx[(gs**2/cost).argmax(1)])
    a=ant('ems');W['fija_omni']=(a,np.array([a.index(FIJA)]*6));W['haz_fijo']=(a,np.array([a.idx[abs(a.gs[0]).argmax()]]*6))
    o={x:np.zeros(6) for x in W}
    for tr in range(3):
        comp=[]
        for q in(a1,a2):
            x=R2*r.uniform(.5,1.2);v=r.uniform(-1.5,1.5);l=.45*np.sin(2*np.pi*1.1*t+r.uniform(0,6))
            comp.append((q,G(.7,x)*np.exp(1j*k*1.6*v*t)+G(.15,x)*np.exp(1j*k*1.6*(v*t+l))))
        vf=K.rot(r,.005,ff,.2,3,tr*.3)*FAN;comp.append((af,G(1,R2)*vf))
        if h:comp.append((aD,G(1,R2)*K.rot(r,sig,fs,Rp,2,tr*.3)))
        nf,nz,nb=Z(r,n),Z(r,n),Z(r,(6,n))
        q=np.arange(10,n-1,20);Y=[];tag=[]
        for x,(a,st) in W.items():
            for j,i in enumerate(st if x[:3]=='rec' else st[:1]):
                y=sum(a.pattern(i,p)*c_ for p,c_ in zip(az,hh))*np.ones(n,complex)
                for p,c_ in comp:y=y+a.pattern(i,p)*c_
                y=y*(1+fl*nf)+np.array([a.pattern(i,p) for p in bz])*bb@nb/2000**.5+np.sqrt(N/2000)*nz
                y[q]=(y[q-1]+y[q+1])/2;Y.append(y);tag.append((x,j))
        for (x,j),v in zip(tag,puntas(np.array(Y))):o[x][j]+=v
    er=abs((SEC[o['reconf_ems'].argmax()]-aD+180)%360-180)
    return {x:v.max() for x,v in o.items()},er
F=2.2e-4
C={'mesa 2.5 m, 1 helice 10" plastico':(3,2.5,2.5,10,1e-5,.127,1,-35,F),
   'mesa 2.5 m, 1 helice 10" carbono (+10 dB)':(3,2.5,2.5,10,1e-4,.127,1,-35,F),
   'mesa 2.5 m, 1 helice 5" plastico':(3,2.5,2.5,10,2.9e-7,.0635,1,-35,F),
   'mesa 2.5 m, 1 helice 5" carbono (+10 dB)':(3,2.5,2.5,10,2.9e-6,.0635,1,-35,F),
   'mesa 1.2 m, 1 helice 10" plastico':(3,2.5,1.2,10,1e-5,.127,1,-35,F),
   'mesa 10" plastico, receptor 10 dB peor':(3,2.5,2.5,10,1e-5,.127,1,-35,F*3.16),
   'mesa 10" carbono, receptor 10 dB peor':(3,2.5,2.5,10,1e-4,.127,1,-35,F*3.16),
   'mesa 10" carbono, router B mismo canal -5 dB':(3,2.5,2.5,10,1e-4,.127,1,-5,F),
   'salon 8 m, 4 helices 10" plastico':(5,8,8,20,4e-5,.127,4,-35,F),
   'salon 8 m, 4 helices 10" carbono':(5,8,8,20,4e-4,.127,4,-35,F)}
def corre(nom):
    c=C[nom];r=np.random.default_rng(int(os.environ.get('SEMILLA',77)));z=[escena(r,c,0)[0] for _ in range(200)];d=[escena(r,c,1) for _ in range(100)];s=f'{nom:46s}'
    for x in('fija_omni','haz_fijo','reconf_ems','reconf_nec'):
        q=np.array([i[x] for i in z]);u=np.quantile(q[:100],.95);s+=f'| {x} {100*np.mean([i[0][x]>u for i in d]):3.0f}% (fa {100*np.mean(q[100:]>u):2.0f}%) '
    return s+f'| error angulo mediano {np.median([i[1] for i in d]):.0f} gr'
def esp32(a):
    nom,pk=a;S.TGT=S.polar(60,2.5);S.RNG=np.random.default_rng(5);an=ant('ems');fr_=S.front(*S.pareto(an),an.ok);st={'omni':an.index(FIJA),'sensado':fr_[-1]};s=f'ESP32, mesa 2.5 m, {nom:20s}'
    for x,i in st.items():
        def q(sg):
            rp=S.RNG.uniform(4500,9000);t_,y=S.rotor_series(an,i,500,2.,sg,rp,sigma_body=0,agc='lock');v,f0,_,_=S.comb_snr(t_,y,60,320);return v,abs(f0-rp/30)<=4
        u=np.quantile([q(0.)[0] for _ in range(20)],.95);s+=f'| {x} {100*np.mean([v>u and ok for v,ok in(q(pk) for _ in range(20))]):3.0f}% '
    return s
if __name__=='__main__':
    from multiprocessing import Pool
    J=list(C) if len(sys.argv)<2 else [list(C)[int(i)] for i in sys.argv[1]]
    with Pool(4) as p:
        e=p.map_async(esp32,[('10" plastico',10**-4.2),('10" carbono',10**-3.2)] if len(sys.argv)<2 or 'e' in sys.argv[2:] else [])
        for l in p.imap(corre,J,1):print(l,flush=True)
        for l in e.get():print(l)
