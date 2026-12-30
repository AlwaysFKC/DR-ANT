"""Tablas a 5.5 GHz a partir de las escenas guardadas por escenas_5ghz.py. MODELO, NO MEDICION.
Uso: GHZ=5.5 ECO_DB=11 python analisis_5ghz.py antena|respuestas CARPETA
antena:     deteccion y rumbo, varilla fija contra reconfigurable, 9 s para todas; umbral con la mitad de las escenas sin dron, falsas alarmas con la otra mitad.
respuestas: microfono + tres respuestas (dron / posible dron / nada) en la mesa, y efecto de ceder 1 de cada 9 tramos a escuchar 2.4 GHz.
Microfono, niveles SUPUESTOS a 1 m: helice de 5" 70 dB con punta a 100 m/s y potencia ~ velocidad^5 (10": +6 dB), mitad en tonos; ventilador 50 dB (tonos -10 dB);
cada persona habla la mitad de las veces a 60 dB; sala de 45, 55 o 65 dB entre 0 y 2 kHz."""
import sys,json,pickle,numpy as np,casos_dificiles as D
modo,DIR=sys.argv[1:3];car=lambda g:pickle.load(open(f'{DIR}/{g}.pkl','rb'))
def dets(z):
    H=len(z)//2;dr=D.V2([q[0] for q in z[:H]],(3,8,9));do=D.V2([q[1] for q in z[:H]],(30,));dv=D.V2([q[4] for q in z[:H]],(15,))
    return dr,{'fija':lambda q:do.z(q[1],30).max(),'barrido':lambda q:dr.rec(q[0])[0],'vigilancia':lambda q:dv.z(q[4],15).max()}
def rec8(dr,c):a=dr.z(c,3).max(1);j=np.argsort(a)[-2:];return dr.z(c,8)[j].max()
FS,TT=4000,9.;N=int(FS*TT);t=np.arange(N)/FS;W=1000;HOP=500;win=np.hanning(W)
F0=np.arange(85,500,1.);HM=np.arange(1,5);BI=np.minimum(np.rint(F0[:,None]*HM*4*W/FS).astype(int),2*W-1)     # FFT de 4W: 1 Hz por punto
def armonicos(r,w,niv,H=6):                                  # w: rad/s de la fundamental (N); niv: potencia total en dB
    ph=np.cumsum(w)/FS;a=1./np.arange(1,H+1);a/=np.sqrt((a**2).sum()/2);return 10**(niv/20)*sum(q*np.sin(h*ph+r.uniform(0,6)) for h,q in zip(range(1,H+1),a))
def ruido(r,niv):
    s=np.fft.irfft(np.fft.rfft(r.normal(size=N))/np.maximum(np.fft.rfftfreq(N,1/FS),30)**.5,N);return s/s.std()*10**(niv/20)
def micro(sem,E,pf,Rp,sala):
    r=np.random.default_rng(sem);x=ruido(r,sala)+ruido(r,50-20*np.log10(2.5))
    x+=armonicos(r,2*np.pi*r.uniform(50,90)*np.ones(N),50-10-20*np.log10(2.5))
    for _ in range(2):
        if r.random()<.5:
            f=r.uniform(100,220)*(1+.12*sum(np.sin(2*np.pi*q*t+r.uniform(0,6)) for q in r.uniform(.3,3,3))/3**.5);x+=armonicos(r,2*np.pi*f,60-20*np.log10(r.uniform(1.5,3)),8)*(np.sin(2*np.pi*r.uniform(1,2.5)*t+r.uniform(0,6))>-.2)
    if pf:
        w=E['w']*(1+.01*np.sin(2*np.pi*E['q']*t+E['p']))
        if pf=='variable':w=w*(1+.3*np.sin(2*np.pi*E['qv']*t+E['p']))
        on=np.interp(t,E['bt'],E['bv']) if pf=='intermitente' else 1;niv=70+50*np.log10(E['w']*Rp/100)+(6 if Rp>.1 else 0)-20*np.log10(2.5)
        x+=on*(armonicos(r,2*w,niv-3)+ruido(r,niv-3))
    S=np.stack([abs(np.fft.rfft(x[i:i+W]*win,4*W)[:2*W])**2 for i in range(0,N-W,HOP)]);k=np.arange(2*W)
    m=np.stack([np.median(S[:,max(0,i-100):i+100],1) for i in range(50,2*W,100)],1);S=np.log10(S/np.repeat(m,100,1)+1e-3).clip(-.5,2)
    c=S[:,BI].mean(2);c=np.max([np.roll(c,s,1) for s in range(-3,4)],0);return c.mean(0).max()           # tono estable +-3 Hz durante toda la escucha
if __name__=='__main__':
    R={}
    if modo=='antena':
        for g in('mesa','lejos6','lejos10','mismo_canal'):
            NZ,CS,ND,X=car(g);z=X[:NZ];H=NZ//2;dr,f=dets(z);U={x:np.quantile([h(q) for q in z[:H]],.95) for x,h in f.items()};R[g]={}
            U5={x:np.quantile([h(q) for q in z[H:]],.95) for x,h in f.items()};R[g]['falsas alarmas']={x:round(100*np.mean([h(q)>U[x] for q in z[H:]])) for x,h in f.items()}
            for a,(h_,pf) in enumerate(CS):
                Y=X[NZ+a*ND:][:ND];d=R[g][h_+' '+pf]={x:round(100*np.mean([h(q)>U[x] for q in Y])) for x,h in f.items()}
                er=[abs((D.rumbo(q[0],q[2],dr,dr.rec(q[0])[1])-q[3]+180)%360-180) for q in Y if f['barrido'](q)>U['barrido']];d['al_5%_de_falsas']={x:round(100*np.mean([h(q)>U5[x] for q in Y])) for x,h in f.items()};d['rumbo_mediano']=round(float(np.median(er))) if er else None;d['rumbo_<=30']=round(100*np.mean(np.array(er)<=30)) if er else None
            print(g);[print('   ',x,y) for x,y in R[g].items()]
    else:
        from multiprocessing import Pool
        NZ,CS,ND,X=car('mesa');H=NZ//2;dr,f=dets(X[:NZ]);rf=np.array([f['barrido'](q) for q in X]);r8=np.array([rec8(dr,q[0]) for q in X]);pfs=[('','')]*NZ+[c for c in CS for _ in range(ND)]
        u5,u90,u99=[np.quantile(rf[:H],q) for q in(.95,.90,.99)];v5=np.quantile(r8[:H],.95)
        with Pool(4) as p:M={s:np.array(p.starmap(micro,[(s*100000+i,X[i][5],pfs[i][1],D.Q[pfs[i][0]][1] if pfs[i][0] else 0,s) for i in range(len(X))],10)) for s in(45,55,65)}
        grupos={'sin dron':slice(H,NZ),**{f'{h} {q}':slice(NZ+a*ND,NZ+(a+1)*ND) for a,(h,q) in enumerate(CS)}}
        for s in M:
            m95,m99=np.quantile(M[s][:H],.95),np.quantile(M[s][:H],.99);dron=(rf>u99)|((rf>u90)&(M[s]>m95));pos=~dron&((rf>u90)|(M[s]>m99))
            R[f'sala {s} dB']={g:dict(solo_radio=round(100*(rf[i]>u5).mean()),solo_micro=round(100*(M[s][i]>m95).mean()),dron=round(100*dron[i].mean()),posible=round(100*pos[i].mean()),nada=round(100*(~dron&~pos)[i].mean()),radio_8de9=round(100*(r8[i]>v5).mean())) for g,i in grupos.items()}
            print(f'sala {s} dB');[print('   ',x,y) for x,y in R[f'sala {s} dB'].items()]
    json.dump(R,open(f'resultados_5ghz_{modo}.json','w'),indent=1,ensure_ascii=False)
