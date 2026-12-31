"""Direccion en dos pasos, sin piezas nuevas. MODELO, NO MEDICION.
1) Barrido de seis sectores (9 s) -> alarma y direccion gruesa, como en casos_dificiles.py.
2) Enfoque: 12 estados elegidos entre los 4096 por el BORDE de su haz (donde la senal cambia mas rapido con el angulo, seis hacia cada lado),
   que ademas anulan el router; 3 pasadas de 0.3 s (10.8 s). Se repite una vez centrado en el angulo nuevo si se pide.
Tabla de patrones con error de calibracion: CAL dB rms, suave con el angulo. Supone cambio rapido entre estados: todos ven la misma actividad de la helice.
Uso: GHZ=5.5 ECO_DB=11 python rumbo_fino.py GRUPO PROCESOS   (POOL=todos|adaptados, CAL=1.0)"""
import os,sys,json,time
import numpy as np
import casos_dificiles as D
from escenas_5ghz import G as GR
from multiprocessing import Pool
V=D.V;n,fr,t,Z,k,K,lam=V.n,V.fr,V.t,V.Z,V.k,V.K,V.lam;ES,AV=V.ES,V.AV;cis=D.cis
POOL=os.environ.get('POOL','todos');CAL=float(os.environ.get('CAL',1.0));KF=12;AN=np.arange(0,360,2.);_P=[None]
def tabla():
    if _P[0] is None:
        A=V.ant('ems');ix=np.arange(4096) if POOL=='todos' else A.idx;_P[0]=(A,ix,np.stack([abs(A.pattern(ix,p)) for p in AN],1))
    return _P[0]
def error_cal(r,m):
    """(m, angulos) factor de amplitud con CAL dB rms: una parte fija por estado y cuatro armonicos del angulo"""
    q=np.radians(AN);x=r.normal(size=(m,1))+sum(r.normal(size=(m,1))*np.cos(h*q)+r.normal(size=(m,1))*np.sin(h*q) for h in(1,2,3,4));return 10**(CAL*x/5**.5/20)
def escena(a):
    sem,sig,Rp,pf,ib,geo,cal=a;F=V.F;r=np.random.default_rng(sem);d,R1,R2=geo;e=10;A,ix,PT=tabla()
    N=10**((-95-(e+20*np.log10(lam/(4*np.pi*d))))/10);u=lambda:r.uniform(0,360);G=lambda s,x:np.sqrt(s/(4*np.pi))*d/(R1*x)
    aA=u();aD=aA+r.uniform(45,315);aB=aA+r.uniform(60,300);az=[aA]+[u() for _ in range(8)];hh=np.r_[1,.12*Z(r,8)]
    bz=[aB]+[u() for _ in range(5)];bb=np.r_[1,np.ones(5)*10**(-13/20)]*10**(ib/20);af,a1,a2=u(),u(),u();ff=[(r.uniform(50,90),1.)]
    g=lambda i,zz:np.stack([A.pattern(i,p) for p in zz],-1);hs=g(ix,az)@hh;est=hs+Z(r,len(hs))*.1*np.sqrt(np.mean(abs(hs)**2))
    cost=abs(est)**2*F**2+(abs(g(ix,bz)*bb)**2).sum(-1)/AV+N/AV
    TB=PT*error_cal(r,len(ix));LG=TB**2/cost[:,None]                                # tabla que conoce el sistema
    s6=LG[:,::30].argmax(0)
    vt=r.uniform(35,50) if pf=='lenta' else r.uniform(60,120);E=dict(w=vt/Rp,q=r.uniform(1,5),p=r.uniform(0,6),qv=r.uniform(.5,2),fase=r.uniform(0,6));b=[0.];v=[0.];on=r.random()<.4
    while b[-1]<23:
        L=r.uniform(.2,.5) if on else r.uniform(.3,.75);b+=[b[-1]+.03,b[-1]+L];v+=[float(on)]*2;on=not on
    E['bt'],E['bv']=b,v;pw=[(q,R2*r.uniform(.5,1.2),r.uniform(-1.5,1.5),r.uniform(0,6)) for q in(a1,a2)]
    def mide(sel,T):
        st=ix[sel];pat=lambda p:A.pattern(st,p);H=sum(pat(p)*c for p,c in zip(az,hh));PB=np.stack([pat(p) for p in bz],-1)*bb;out=[]
        for T0 in T:
            Y=np.repeat(H[:,None],n,1).astype(complex)
            for q,x,vv,p0 in pw:Y+=np.outer(pat(q),G(.7,x)*np.exp(1j*k*1.6*vv*t)+G(.15,x)*np.exp(1j*k*1.6*(vv*t+.45*np.sin(2*np.pi*1.1*(t+T0)+p0))))
            Y+=np.outer(pat(af),G(1,R2)*K.rot(r,D.VE,ff,.2,3,T0))
            if pf:Y+=np.outer(pat(aD),G(1,R2)*D.helice(r,sig,Rp,pf,E,T0))
            Y=Y*(1+F*Z(r,n))+PB@Z(r,(6,n))/AV**.5+np.sqrt(N/AV)*Z(r,n);q=np.arange(10,n-1,D.PX);Y[:,q]=(Y[:,q-1]+Y[:,q+1])/2;out.append(D.feats(Y))
        return [np.stack([o[i] for o in out],1) for i in range(3)]
    c=mide(s6,np.arange(9)*.3*2)
    if cal is None:return c
    dr,U=cal;z,j=dr.rec(c)
    if z<=U:return z,None
    bd=dr.z(c,9)[j].argmax()%5;mu=10**dr.c[3][0][bd]
    def ang(c,s,cen):
        X=(c[1][...,bd]-c[2]*mu).reshape(len(s),-1);w=np.maximum((X/c[2].reshape(len(s),-1)).mean(0),0)+1e-9;e=np.maximum(X@w,0);M=TB[s]**2;M=M/np.linalg.norm(M,axis=0)
        q=e@M;q=q if cen is None else np.where(abs((AN-cen+180)%360-180)<=45,q,-1);return AN[q.argmax()]
    a0=ang([x[:,:3] for x in c],s6,None);aa=[a0]                                      # grueso: solo las tres pasadas comunes a los seis sectores
    for vuelta in range(2):
        i0=int(round(aa[-1]/2))%180;lg=10*np.log10(LG);vec=[(i0+q)%180 for q in(-5,0,5)]     # -10, 0, +10 grados
        pen=(lg[:,vec[2]]-lg[:,vec[0]])/20;niv=lg[:,vec].min(1);buen=niv>niv.max()-8;sc=np.where(buen,pen,0);o=np.argsort(sc);f=np.r_[o[:KF//2],o[-KF//2:]]
        aa.append(ang(mide(f,9+vuelta*4.5+np.arange(3)*.9),f,aa[-1]))
    er=[abs((x-aD+180)%360-180) for x in aa];return z,er
if __name__=='__main__':
    g=sys.argv[1];geo,ib,_,CS=GR[g];NZ=int(os.environ.get('NZ',120));ND=int(os.environ.get('ND',60));T=time.time();R={}
    with Pool(int(sys.argv[2])) as p:
        z=p.map(escena,[(7000000+i,0,.1,'',ib,geo,None) for i in range(NZ)],5);dr=D.V2(z,(3,9));U=np.quantile([dr.rec(c)[0] for c in z],.95)
        for i,(h,pf) in enumerate(CS):
            if pf=='lenta':continue
            X=p.map(escena,[(7100000+1000*i+s,*D.Q[h],pf,ib,geo,(dr,U)) for s in range(ND)],5);er=np.array([x[1] for x in X if x[1]])
            R[f'{h} {pf}']=dict(deteccion=round(100*len(er)/ND),**{nm:dict(mediana=round(float(np.median(e)),1),p90=round(float(np.quantile(e,.9)),1),**{f'<={u}':round(100*float(np.mean(e<=u))) for u in(7.5,15)}) for nm,e in zip(('grueso','enfoque 1','enfoque 2'),er.T)})
            print(g,POOL,f'cal {CAL}',h,pf,R[f'{h} {pf}'],round(time.time()-T),'s',flush=True)
    json.dump(R,open(f'{os.environ.get("SALIDA",".")}/resultados_rumbo_{g}_{POOL}_{CAL:g}.json','w'),indent=1,ensure_ascii=False)
