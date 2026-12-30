"""Figura 2 de la propuesta a 5.5 GHz. (a),(b): hardware/antenna_3d; (c): modelo escalado; (d),(e): resultados_*.json.
Intervalos de (d): Wilson 95% con 50 escenas. Uso: python figuras_propuesta.py"""
import os,json;os.environ['GHZ']='5.5'
import numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from pathlib import Path
import antena_5ghz as A
E=Path(__file__).resolve().parents[2];O=E/'proposal/figs';D3=E/'hardware/antenna_3d'
plt.rcParams.update({'font.family':'Times New Roman','font.size':9.5,'mathtext.fontset':'stix','axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'axes.edgecolor':'#5B6873','axes.linewidth':.7,'xtick.major.width':.7,'ytick.major.width':.7})
INK,HOT,COOL,MUTE='#17324D','#C8501E','#1F78A4','#8A97A3';TX='#22303C'
W,H=6.9,3.75;f=plt.figure(figsize=(W,H))
tit=lambda x,y,s:f.text(x,y,s,fontsize=10,fontweight='bold',color=INK,va='top')
P=json.load(open(D3/'rotulos.json'))
def foto(r,arch,rot,ys):
    x=f.add_axes(r);im=plt.imread(D3/arch);x.imshow(im,interpolation='lanczos');x.set_xlim(-40,1540);x.set_ylim(*ys);x.axis('off')
    for t,xy,at,ha in rot:x.annotate(t,xy,at,ha=ha,va='center',fontsize=8.5,color=TX,arrowprops=dict(arrowstyle='-',color='#5B6873',lw=.7,shrinkA=1,shrinkB=0))
    return x
p=P['arriba'];q=P['abajo']
# (a)
tit(0,.995,'(a) Antenna, 3D model');x=foto([0,.50,.325,.44],'vista_arriba.png',[('fed rod',p['fed'],(60,60),'left'),('six parasitic rods,\n12.8 mm tall',p['par'],(1540,30),'right'),('ground skirt, 13.6 mm',(400,1040),(20,1300),'left')],(1360,-60))
x.text(1540,1300,'Ø 54.5 mm',ha='right',va='center',fontsize=8.5,color=TX)
# (b)
tit(.345,.995,'(b) Underside');foto([.335,.50,.315,.44],'vista_abajo.png',[('SMA output',q['sma'],(1540,1290),'right'),('six SP4T switches,\none per rod',q['sw'],(-20,-60),'left')],(1360,-140))
# (c)
a=A.antena();k=np.where(a.ok)[0];an=np.arange(0,361,2.);dB=lambda i:np.maximum(20*np.log10([abs(a.pattern(i,z))+1e-9 for z in an]),-20)
def par(b,n):v=20*np.log10(abs(a.pattern(k,b))+1e-9);w=20*np.log10(abs(a.pattern(k,n))+1e-9);return k[np.where(v>v.max()-1.5,v-np.maximum(w,-25),-99).argmax()]
tit(.675,.995,'(c) Beam and null trade places');x=f.add_axes([.665,.545,.222,.345],projection='polar')
i1,i2,i0=par(0,120),par(120,0),a.index([3]*6)
for i,c,l,s,lw in((i0,MUTE,'all off','-',1.2),(i1,COOL,'to A,\nnull B','-',1.8),(i2,HOT,'to B,\nnull A',(0,(4,1.5)),1.8)):x.plot(np.radians(an),dB(i),c=c,label=l,ls=s,lw=lw)
x.set_ylim(-20,6);x.set_yticks([-10,0]);x.set_yticklabels(['−10','0 dBi'],fontsize=7.5,color='#5B6873');x.set_rlabel_position(255);x.set_xticks(np.radians([0,60,120,180,240,300]));x.set_xticklabels(['A, 0°','60°','B, 120°','180°','240°','300°'],fontsize=8.5);x.tick_params(axis='x',pad=-3);x.grid(lw=.4,color='#CBD2D8');x.spines['polar'].set_color('#9AA5AE')
x.legend(loc='center left',bbox_to_anchor=(1.13,.16),fontsize=8.5,frameon=False,handlelength=1.3,handletextpad=.4,labelspacing=.45,borderpad=0)
for n,i in(('A',i1),('B',i2),('off',i0)):print(n,[round(float(20*np.log10(abs(a.pattern(i,z)))),1) for z in(0,120)])
# (d)
R=json.load(open('resultados_5ghz_antena.json',encoding='utf8'));C=[('mesa','5" intermitente','2.5 m\non–off'),('lejos6','5" constante','6 m\nsteady'),('lejos6','5" intermitente','6 m\non–off'),('lejos10','5" constante','10 m\nsteady')]
tit(0,.455,'(d) Detection of one 5-inch propeller (%)');x=f.add_axes([.045,.095,.51,.27]);n=np.arange(4);N=50
for j,(m,l,c) in enumerate((('fija','fixed monopole',MUTE),('vigilancia','DR-ANT, two states',COOL),('barrido','DR-ANT, sector sweep',HOT))):
    v=np.array([R[a_][b_]['al_5%_de_falsas'][m] for a_,b_,_ in C]);u=v/100;z=1.96;ce=(u+z*z/2/N)/(1+z*z/N);h=z*np.sqrt(u*(1-u)/N+z*z/4/N/N)/(1+z*z/N);lo,hi=100*(ce-h),100*(ce+h)
    X=n+(j-1)*.28;x.bar(X,v,.25,color=c,label=l);x.errorbar(X,v,[np.maximum(v-lo,0),np.maximum(hi-v,0)],fmt='none',ecolor='#22303C',elinewidth=.8,capsize=2)
    [x.text(s,max(e,w)+3,f'{w}',ha='center',fontsize=8,color=TX) for s,w,e in zip(X,v,hi)]
x.set_xticks(n,[c[2] for c in C],fontsize=8.5);x.tick_params(axis='x',length=0);x.set_ylim(0,116);x.set_yticks([0,50,100]);x.legend(fontsize=8.5,frameon=False,loc='lower left',bbox_to_anchor=(-.03,.98),ncol=3,handlelength=.9,handletextpad=.4,columnspacing=1.2,borderpad=0)
# (e)
M=json.load(open('resultados_comunicacion_fina.json',encoding='utf8'));tit(.61,.455,'(e) Router A over router B (dB)');x=f.add_axes([.725,.095,.26,.27])
for y,(m,l,c) in enumerate((('siete senales, tabla 5%','beam + null',HOT),('solo haz','beam only',COOL),('antena fija','fixed\nmonopole',MUTE))):
    d,w=M[m]['mediana'],M[m]['peor_decimo'];x.plot([w,d],[y,y],c=c,lw=2.5,solid_capstyle='butt');x.plot(d,y,'o',c=c,ms=8);x.plot([w,w],[y-.16,y+.16],c=c,lw=2.5);x.text(d+2.4,y,f'{d:.0f}'.replace('-','−'),va='center',fontsize=9,color=TX);x.text(w-1.6,y,f'{w:.0f}'.replace('-0','0').replace('-','−'),va='center',ha='right',fontsize=8,color='#5B6873')
x.set_yticks([0,1,2],['beam + null','beam only','fixed\nmonopole'],fontsize=8.5);x.tick_params(axis='y',length=0);x.set_ylim(-.5,2.9);x.set_xlim(-13,40);x.set_xticks([-10,0,10,20,30],['−10','0','10','20','30'],fontsize=8.5);x.axvline(0,c='#9AA5AE',lw=.7,zorder=0);x.text(40,2.82,'dot: median; tick: worst tenth',ha='right',va='center',fontsize=8,color='#5B6873')
f.savefig(O/'fig2.pdf',dpi=400);f.savefig(O/'fig2.png',dpi=200)
