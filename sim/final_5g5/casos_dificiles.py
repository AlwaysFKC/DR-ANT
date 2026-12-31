"""Casos dificiles de la version unida. MODELO, NO MEDICION. Mesa 2.5 m, personas y ventilador presentes, 9 s de observacion TOTAL para todas las opciones.
Perfiles: constante | variable (+-30%, 0.5-2 Hz) | intermitente (encendida ~40%, rafagas de 0.2-0.5 s) | lenta (punta 35-50 m/s) | rapida (130-170 m/s)
          | con radio (enlace a saltos en 2.4 GHz: +10 dB sobre el router, rafagas de 1-5 ms, 12% del tiempo).
Detector v1: una banda fija 750-1510 Hz. Detector v2: cinco bandas, ventanas de 0.1 s, borrado de rafagas de radio, y segunda mirada a los 2 mejores sectores.
Umbral con 100 escenas sin dron; falsas alarmas en otras 100; 80 escenas con dron por caso."""
import sys,numpy as np,version_unida as V
from multiprocessing import Pool
n,fr,t,Z,k,K,lam=V.n,V.fr,V.t,V.Z,V.k,V.K,V.lam;ES,AV=V.ES,V.AV;PX=round(20*fr/1e4);V.F=F=V.F*(fr/1e4)**.5   # densidad de ruido constante
def cis(x):x=x.astype(np.float32);return np.cos(x)+1j*np.sin(x)
ED=[ES*x for x in(400,650,900,1200,1600,2200)];w3=n//3;fw=abs(np.fft.fftfreq(w3,1/fr));fv=V.f
MB=np.stack([(fw>=a)&(fw<b) for a,b in zip(ED,ED[1:])]);MR=(fw>2800*ES)&(fw<4500*ES)
PF=['constante','variable','intermitente','lenta','rapida','con radio']
def rellena(Y,malo):
    """Quita los tramos con rafaga y reconstruye ahi SOLO lo lento y fuerte (<650 Hz: ventilador, personas) con lineas espectrales, para que el hueco no lo derrame."""
    i=np.where(malo.any(1))[0];out=Y.copy()
    if len(i)==0:return out
    X=np.where(malo[i],0,Y[i]);bueno=~malo[i];x=np.zeros_like(X);lento=fv<650*ES
    for it in range(40):
        S=np.fft.fft(x+(X-x)*bueno,axis=1)*lento;m=abs(S);S[m<m.max(1,keepdims=True)*10**(-it/20)]=0;x=np.fft.ifft(S,axis=1)
    out[i]=(X-x)*bueno;return out                                           # el modelo lento se resta de todo
def feats(Y):
    Y=Y-(Y@V.BG.T)@V.B.T
    P=abs(np.fft.fft(Y*np.hanning(n),axis=1))**2;v1=P[:,(fv>750*ES)&(fv<1510*ES)].mean(1)/P[:,(fv>1900*ES)&(fv<4500*ES)].mean(1)
    h=np.fft.ifft(np.fft.fft(Y,axis=1)*((fv>2600*ES)&(fv<4600*ES)),axis=1)               # zona sin helices: ahi solo hay ruido o radio
    c=np.cumsum(np.pad(abs(h)**2,((0,0),(16,15))),1);q=(c[:,31:]-c[:,:-31])[:,:n]/31;q=np.pad(q,((0,0),(0,n-q.shape[1])),mode='edge')
    malo=q>6*np.median(q,axis=1,keepdims=True);Yb=rellena(Y,malo).reshape(len(Y),3,w3)
    P=abs(np.fft.fft(Yb*np.hanning(w3),axis=2))**2
    return v1,np.stack([P[:,:,m].mean(2) for m in MB],-1),P[:,:,MR].mean(2)          # (filas), (filas,3,5), (filas,3)
def helice(r,sig,Rh,pf,est,T0):
    """un tramo de 0.3 s de una helice bipala; est guarda velocidad y fase entre tramos"""
    tt=T0+t;x=np.linspace(.25,1,8)*Rh
    w=est['w']*(1+.01*np.sin(2*np.pi*est['q']*tt+est['p']))
    if pf=='variable':w=w*(1+.3*np.sin(2*np.pi*est['qv']*tt+est['p']))
    ph=est['fase']+np.cumsum(w)/fr;est['fase']=ph[-1]
    s=sum(cis(k*1.6*np.outer(np.cos(ph+np.pi*q),x)).mean(1) for q in(0,1))
    s=s-s.mean();s*=np.sqrt(sig/np.mean(abs(s)**2))
    if pf=='intermitente':s=s*np.interp(tt,est['bt'],est['bv'])
    return s
def rafagas(r):                                          # duracion 1-5 ms, inicio libre, ~12% del tiempo
    m=np.zeros(n);i=0
    while i<n:i+=int(r.exponential(220)*fr/1e4);j=int(r.integers(10,50)*fr/1e4);m[i:i+j]=1;i+=j
    return m
def escena(a):
    sem,sig,Rp,pf,ib,Fx=a[:6];F=V.F*Fx;r=np.random.default_rng(sem);d,R1,R2=a[6] if len(a)>6 else(3,2.5,2.5);e=10
    N=10**((-95-(e+20*np.log10(lam/(4*np.pi*d))))/10);u=lambda:r.uniform(0,360);G=lambda s,x:np.sqrt(s/(4*np.pi))*d/(R1*x)
    aA=u();aD=aA+r.uniform(45,315);aB=aA+r.uniform(60,300);az=[aA]+[u() for _ in range(8)];hh=np.r_[1,.12*Z(r,8)]
    bz=[aB]+[u() for _ in range(5)];bb=np.r_[1,np.ones(5)*10**(-13/20)]*10**(ib/20);af,a1,a2=u(),u(),u();ff=[(r.uniform(50,90),1.)]
    A=V.ant('ems');g=lambda i,zz:np.stack([A.pattern(i,p) for p in zz],-1)
    hs=g(A.idx,az)@hh;est=hs+Z(r,len(hs))*.1*np.sqrt(np.mean(abs(hs)**2));cost=abs(est)**2*F**2+(abs(g(A.idx,bz)*bb)**2).sum(-1)/AV+N/AV
    gs=abs(A.gs)*10**(r.normal(0,1,A.gs.shape)/20);lg=gs**2/cost                              # (6 sectores, estados)
    v1=np.log(lg).mean(0).argmax();v2=np.log(np.maximum(lg,lg[:,[v1]])).mean(0).argmax()      # vigilancia: dos patrones anchos y complementarios que anulan el router
    st=np.r_[A.idx[lg.argmax(1)],A.idx[[v1,v2]],A.index(V.FIJA)]
    vt=r.uniform(35,50) if pf=='lenta' else r.uniform(130,170) if pf=='rapida' else r.uniform(60,120)
    E=dict(w=vt/Rp,q=r.uniform(1,5),p=r.uniform(0,6),qv=r.uniform(.5,2),fase=r.uniform(0,6));b=[0.];v=[0.];on=r.random()<.4
    while b[-1]<9.5:
        L=r.uniform(.2,.5) if on else r.uniform(.3,.75);b+=[b[-1]+.03,b[-1]+L];v+=[float(on)]*2;on=not on
    E['bt'],E['bv']=b,v
    pw=[(q,R2*r.uniform(.5,1.2),r.uniform(-1.5,1.5),r.uniform(0,6)) for q in(a1,a2)]
    pat=lambda p:A.pattern(st,p)                                                       # (9 estados)
    H=sum(pat(p)*c for p,c in zip(az,hh));PB=np.stack([pat(p) for p in bz],-1)*bb;out=[]
    for tr in range(30):
        s=slice(0,9) if tr<9 else slice(6,9) if tr<15 else slice(8,9);T0=tr*.3;Y=np.repeat(H[s][:,None],n,1).astype(complex)
        for q,x,vv,p0 in pw:
            y=G(.7,x)*np.exp(1j*k*1.6*vv*t)+G(.15,x)*np.exp(1j*k*1.6*(vv*t+.45*np.sin(2*np.pi*1.1*(t+T0)+p0)));Y+=np.outer(pat(q)[s],y)
        Y+=np.outer(pat(af)[s],G(1,R2)*K.rot(r,VE,ff,.2,3,T0))
        if pf and pf!='solo radio':Y+=np.outer(pat(aD)[s],G(1,R2)*helice(r,sig,Rp,pf,E,T0))
        Y=Y*(1+F*Z(r,n))+PB[s]@Z(r,(6,n))/AV**.5+np.sqrt(N/AV)*Z(r,n)
        if pf[-5:]=='radio':Y+=np.outer(pat(aD)[s],rafagas(r)*Z(r,n)*10**.5/AV**.5)
        q=np.arange(10,n-1,PX);Y[:,q]=(Y[:,q-1]+Y[:,q+1])/2;out.append(feats(Y))
    rec=[np.stack([o[i][:6] for o in out[:9]],1) for i in range(3)];om=[np.stack([o[i][-1:] for o in out],1) for i in range(3)];vi=[np.stack([o[i][-3:-1] for o in out[:15]],1) for i in range(3)]
    return rec,om,st[:6],aD,vi,E
def L(P,Rf,m):                                          # (sect,tramos,3,5) -> log cociente medio y del 30% mas activo
    q=(P[:,:m]/Rf[:,:m,:,None]).reshape(len(P),-1,5);top=np.sort(q,1)[:,-max(1,int(q.shape[1]*.3)):].mean(1)
    return np.log10(np.concatenate([q.mean(1),top],-1))
class V2:
    def __init__(s,cal,ms):
        s.c={m:(lambda x:(np.median(x,0),x.std(0)))(np.concatenate([L(c[1],c[2],m) for c in cal])) for m in ms}
    def z(s,c,m):mu,sd=s.c[m];return (L(c[1],c[2],m)-mu)/sd
    def rec(s,c):
        a=s.z(c,3).max(1);j=np.argsort(a)[-2:];z=s.z(c,9)[j].max(1);return z.max(),j[z.argmax()]
def rumbo(c,st,det,j):
    b=det.z(c,9)[j].argmax()%5;e=np.maximum((c[1][:,:3,:,b]-c[2][:,:3]*10**det.c[3][0][b]).mean((1,2)),0);an=np.arange(0,360,5)
    M=np.stack([abs(V.ant('ems').pattern(st,p))**2 for p in an],1);M/=np.linalg.norm(M,axis=0);return an[(e@M).argmax()]
GE=10**(float(__import__('os').environ.get('ECO_DB',0))/10);Q={'5"':(2.9e-7*GE,.0635),'10"':(1e-5*GE,.127)};VE=.005*GE   # eco extra de helices Y ventilador en 5 GHz
G={'5 GHz contra 2.4':(-35,1,[('5"','constante'),('5"','variable'),('5"','intermitente'),('5"','lenta'),('10"','lenta')]),
   'receptor 10 dB peor, 5"':(-35,3.16,[('5"','constante'),('5"','intermitente')]),
   'radio':(-35,1,[('5"','solo radio'),('5"','con radio'),('10"','con radio'),('5"','constante'),('5"','intermitente'),('10"','lenta')]),
   'mesa normal':(-35,1,[('5"',p) for p in PF]+[('10"','lenta'),('10"','variable'),('10"','intermitente'),('10"','con radio'),('5"','solo radio')]),
   'router B en el mismo canal':(-5,1,[('5"','constante'),('10"','constante'),('10"','intermitente')]),
   'receptor 10 dB peor':(-35,3.16,[('5"','constante'),('10"','constante'),('10"','intermitente')])}
if __name__=='__main__':
    if len(sys.argv)<4:sys.exit('Uso: python casos_dificiles.py <caso 0..%d> <semilla> <procesos>'%(len(G)-1))
    g=list(G)[int(sys.argv[1])];S0=int(sys.argv[2]);ib,Fx,CS=G[g];ND=50;NZ=160;np_=int(sys.argv[3])
    J=[(S0+i,0,.1,'',ib,Fx) for i in range(NZ)]+[(S0+5000+i,*Q[h],p,ib,Fx) for h,p in CS for i in range(ND)]
    with Pool(np_) as p:D=p.map(escena,J,10)
    z=D[:NZ];H=NZ//2;dr=V2([q[0] for q in z[:H]],(3,9));do=V2([q[1] for q in z[:H]],(30,));dv=V2([q[4] for q in z[:H]],(15,))
    f={'varilla fija':lambda q:do.z(q[1],30).max(),'barrido por sectores':lambda q:dr.rec(q[0])[0],'vigilancia 2 patrones':lambda q:dv.z(q[4],15).max()}
    U={x:np.quantile([h(q) for q in z[:H]],.95) for x,h in f.items()}
    print(f'== {g}\n{"falsas alarmas, sin dron":26s}| '+' | '.join(f'{x} {100*np.mean([h(q)>U[x] for q in z[H:]]):3.0f}%' for x,h in f.items()))
    for a,(h_,pf) in enumerate(CS):
        X=D[NZ+a*ND:][:ND];er=[abs((rumbo(q[0],q[2],dr,dr.rec(q[0])[1])-q[3]+180)%360-180) for q in X if f['vigilancia 2 patrones'](q)>U['vigilancia 2 patrones']]
        print(f'{h_:4s}{pf:22s}| '+' | '.join(f'{x} {100*np.mean([h(q)>U[x] for q in X]):3.0f}%' for x,h in f.items())+f' | rumbo {np.median(er) if er else -1:.0f} gr')
