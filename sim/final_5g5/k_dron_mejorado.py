"""Dron silencioso, diseno V1 contra V2 en condiciones duras: trafico a rafagas e interferencia B a -5 dB en el mismo canal.
V1: nulos solo a las direcciones de A y B, 0.3 s, un iluminador, huecos rellenos con cero.
V2: 16 antenas SOLO con 4 fases (piezas baratas), pesos optimizados con la interferencia medida (rebotes incluidos, error -20 dB),
    0.9 s en tres tramos, ajuste de lo lento (+-180 Hz) solo donde hubo trafico, deteccion por VELOCIDAD DE PUNTA, y opcion de dos iluminadores.
Umbral con 50 escenas sin dron; falsas alarmas comprobadas en otras 30; deteccion en 40."""
import numpy as np,sys
from multiprocessing import Pool
lam=3e8/5.5e9;k=2*np.pi/lam;fr=10000;n=3000;t=np.arange(n)/fr;M=16;m=np.arange(M);FF=np.arange(130,660,3.);BM=np.arange(-30,31,7.5)
sv=lambda d:np.exp(1j*np.pi*m*np.sin(np.radians(d)))
def Z(r,s):return (r.normal(size=s)+1j*r.normal(size=s))/2**.5
def rot(r,sig,fs,R,b,dt):
    s=np.zeros(n,complex);x=np.linspace(.25,1,8)*R
    for f0,p in fs:
        j=np.cumsum(r.normal(0,.005,n))
        for q in range(b):s+=np.exp(1j*k*1.6*np.outer(np.cos(2*np.pi*f0/b*(t+dt)+p+j+2*np.pi*q/b),x)).mean(1)
    return s/np.sqrt(np.mean(abs(s-s.mean())**2))*np.sqrt(sig)
def cuant(R,s,ph=4):                                     # maximiza ganancia/interferencia con fases discretas
    P=np.exp(2j*np.pi*np.arange(ph)/ph);w=P[np.round(np.angle(s)*ph/2/np.pi).astype(int)%ph];best=(-1,w)
    for ini in range(2):
        w=w.copy()
        if ini:w[ini::3]*=1j
        for _ in range(4):
            w0=w.copy()
            for i in range(M):
                W=np.repeat(w[None],ph,0);W[:,i]=P;q=abs(W.conj()@s)**2/np.einsum('ai,ij,aj->a',W.conj(),R,W).real;w[i]=P[q.argmax()];v=q.max()
            if np.all(w==w0):break
        if v>best[0]:best=(v,w.copy())
    return best[1]
def curva(y,Q,on,_):
    y=y*on
    y=(y-y[on].mean())*on
    S=abs(np.fft.fft(y*np.hanning(n)))**2;L=np.log10(1+S/(np.median(S)+1e-30));L=np.convolve(np.r_[L[-2:],L,L[:2]],np.ones(5)/5,'valid');df=fr/n;g=lambda f:L[np.round(f/df).astype(int)%n]
    return sum(g(s*q*FF)-(g(s*(q+.5)*FF)+g(s*(q+.33)*FF)+g(s*(q+.67)*FF))/3 for q in(1,2,3) for s in(1,-1))/6
def punta(y,Q,on):                                       # energia entre 1200 y 3400 Hz (puntas a 40-115 m/s) contra 4000-5000 Hz
    B,Gi=Q;y=y*on;y=y-B@(Gi@(B.conj().T@y));S=abs(np.fft.fft(y*np.hanning(n)))**2;f=abs(np.fft.fftfreq(n,1/fr))
    return np.mean(S[(f>1200)&(f<3400)])/np.mean(S[f>4000])
def escena(r,G,sig,Rp,duty,ib,h):
    _,d,R1,R2,eirp=G;nt=-101+5-(eirp+20*np.log10(lam/(4*np.pi*d)));aD=r.uniform(-25,25);f0=r.uniform(300,600) if Rp<.1 else r.uniform(150,300)
    fs=[(f0*(1+r.uniform(-.03,.03)),r.uniform(0,6)) for _ in range(4)];ff=[(r.uniform(50,90),r.uniform(0,6))];af,a1,a2=r.uniform(-60,60,3)
    out=dict(v1=[],v2=[],v22=[])
    for il in(0,1):
        aA=r.uniform(-55,-35)*(1 if il==0 else -1);aB=-aA+r.uniform(-8,8);r1=R1*r.uniform(.8,1.2);g=lambda s,x:np.sqrt(s/(4*np.pi))*d/(r1*x)
        H=sv(aA)+sum(sv(r.uniform(-80,80))*Z(r,1)*.12 for _ in range(8));rb=np.stack([sv(aB)]+[sv(r.uniform(-80,80))*10**(-13/20) for _ in range(5)],1)*10**(ib/20)
        cal=1+.05*Z(r,M);N=10**(nt/10);cv=dict(v1=np.zeros((len(BM),len(FF))),v2=np.zeros((len(BM),1)));W={}
        E=rb*cal[:,None];Ri=E@E.conj().T/2000+np.eye(M)*N/2000+1e-7*np.outer(H*cal,(H*cal).conj())*1;e=Z(r,(M,M))*.1/np.sqrt(M);Re=(np.eye(M)+e)@Ri@(np.eye(M)+e).conj().T
        C=np.stack([sv(aA+r.normal(0,.2)),sv(aB+r.normal(0,.2))],1)
        for b in BM:
            w=np.kaiser(M,2)*sv(b);w=w-C@np.linalg.lstsq(C,w,rcond=None)[0];W['v1',b]=abs(w)*np.exp(1j*np.round(np.angle(w)*32/np.pi)*np.pi/32);W['v2',b]=cuant(Re,sv(b))
        for tr in range(3):
            dt=tr*n/fr;X=np.outer(H,np.ones(n)).astype(complex)
            for a in(a1,a2):
                x=R2*r.uniform(.5,1.2);v=r.uniform(-1.5,1.5);p=k*1.6*(v*t+.45*np.sin(2*np.pi*1.1*t+r.uniform(0,6))*0);q=k*1.6*(v*t+.45*np.sin(2*np.pi*1.1*t+r.uniform(0,6)));X+=np.outer(sv(a),g(.7,x)*np.exp(1j*p)+g(.15,x)*np.exp(1j*q))
            X+=np.outer(sv(af),g(1,R2)*rot(r,.005,ff,.2,3,dt))
            if h:X+=np.outer(sv(aD),g(1,R2)*rot(r,sig,fs,Rp,2,dt))
            X=X*cal[:,None]*(1+2.2e-4*Z(r,n))+E@Z(r,(6,n))/2000**.5+np.sqrt(N/2000)*Z(r,(M,n))
            on=np.repeat(r.random(n//10)<duty,10) if duty<1 else np.ones(n,bool)
            if duty>1:i=np.arange(10,n-1,20);X[:,i]=(X[:,i-1]+X[:,i+1])/2      # lampara: huecos de 0.1 ms cada 2 ms, interpolados
            B=BASE*on[:,None];Q=(B,np.linalg.inv(B.conj().T@B+1e-9*on.sum()*np.eye(B.shape[1])))
            for x in('v1','v2'):
                if x=='v1' and(tr or il):continue
                for i,b in enumerate(BM):cv[x][i]+=curva(W[x,b].conj()@X,Q,on,False) if x=='v1' else punta(W[x,b].conj()@X,Q,on)
        if il==0:out['v1']=cv['v1'];out['v2']=cv['v2']/3;pr=cv['v2']/3
        else:out['v22']=(pr+cv['v2']/3)/2
    return {x:(c.max(),abs(BM[np.unravel_index(c.argmax(),c.shape)[0]]-aD)) for x,c in out.items()}
BASE=np.exp(2j*np.pi*np.outer(t,np.arange(-180,181,3.)))
G=dict(mesa=('mesa 2.5 m',3,2.5,2.5,20),salon=('salon 8 m',5,8,8,20),e60=('exterior 60 m',50,60,60,30),e120=('exterior 120 m',50,120,120,30),e200=('exterior 200 m',50,200,200,30))
def corre(a):
    g,sig,Rp,duty,ib=a;r=np.random.default_rng(21);n0=[escena(r,G[g],sig,Rp,duty,ib,0) for _ in range(80)];n1=[escena(r,G[g],sig,Rp,duty,ib,1) for _ in range(40)];o=[]
    for x in('v1','v2','v22'):
        z=np.array([q[x][0] for q in n0]);u=np.quantile(z[:50],.95);y=np.array([q[x][0] for q in n1]);o.append(f'{100*np.mean(y>u):3.0f}% (fa {100*np.mean(z[50:]>u):2.0f}%, {np.median([q[x][1] for q in n1]):2.0f} gr)')
    return f'{G[g][0]:15s}| helice {"5" if Rp<.1 else "10"}" {sig:.0e} m2 | {'lampara propia' if duty>1 else f'trafico {duty*100:4.0f}%'} | B {ib:3d} dB | V1 {o[0]} | V2 {o[1]} | V2 + 2 iluminadores {o[2]}'
if __name__=='__main__':
    s5,s10=map(float,sys.argv[1:3]);J=[('salon',s5,.0635,.3,-5),('salon',s5,.0635,2,-35),('e60',s10,.127,.3,-5),('e60',s10,.127,2,-35),('e120',s10,.127,2,-35),('e200',s10,.127,2,-35),('e60',s10/10,.127,2,-35),('e120',s10,.127,.3,-35)]
    J=[J[int(i)] for i in sys.argv[3]] if len(sys.argv)>3 else J
    with Pool(4) as p:
        for l in p.imap(corre,J,1):print(l,flush=True)
