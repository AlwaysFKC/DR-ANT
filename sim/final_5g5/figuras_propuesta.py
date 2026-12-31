"""Figura 2 de la propuesta a 5.5 GHz. (a),(b): hardware/antenna_3d; (c): modelo escalado; (d),(e): resultados_*.json.
Intervalos de (d): remuestreo, ver resumen_sensado.py. Uso: python figuras_propuesta.py"""
import os,json;os.environ['GHZ']='5.5'
import numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from pathlib import Path
from PIL import Image
import antena_5ghz as A
E=Path(__file__).resolve().parents[2];O=E/'proposal/figs';D3=E/'hardware/antenna_3d'
plt.rcParams.update({'font.family':'Times New Roman','font.size':9.5,'mathtext.fontset':'stix','axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'axes.edgecolor':'#5B6873','axes.linewidth':.7,'xtick.major.width':.7,'ytick.major.width':.7})
INK,HOT,COOL,MUTE='#000000','#C8501E','#1F78A4','#8A97A3';TX='#22303C'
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
tit(.345,.995,'(b) Board, underside');x=f.add_axes([.335,.50,.315,.44]);im=np.array(Image.open(E/'hardware/pcb_revB1/vista_abajo.png').convert('RGBA').crop((10,11,1445,1446)).resize((1350,1350),Image.LANCZOS))/255.;n=im.shape[0];yy,xx=np.mgrid[:n,:im.shape[1]]
im[...,3]=(np.hypot(xx-im.shape[1]/2,yy-n/2)<668);x.imshow(im,interpolation='lanczos');x.set_xlim(-330,1700);x.set_ylim(1500,-230);x.axis('off')
for t,xy,at,ha in(('SP4T switch\nand loads',(470,345),(-320,-60),'left'),('SMA output',(735,735),(1700,1440),'right'),('control\nregister',(1130,420),(1700,-60),'right')):x.annotate(t,xy,at,ha=ha,va='center',fontsize=8.5,color=TX,arrowprops=dict(arrowstyle='-',color='#5B6873',lw=.7,shrinkA=1,shrinkB=0))
# (c)
a=A.antena();k=np.where(a.ok)[0];an=np.arange(0,361,2.);dB=lambda i:np.maximum(20*np.log10([abs(a.pattern(i,z))+1e-9 for z in an]),-20)
def par(b,n):v=20*np.log10(abs(a.pattern(k,b))+1e-9);w=20*np.log10(abs(a.pattern(k,n))+1e-9);return k[np.where(v>v.max()-1.5,v-np.maximum(w,-25),-99).argmax()]
tit(.675,.995,'(c) Beam and null trade places');x=f.add_axes([.677,.55,.2,.32],projection='polar')
i1,i2,i0=par(0,120),par(120,0),a.index(A.M.FIJA)
for i,c,l,s,lw in((i0,MUTE,'frozen','-',1.2),(i1,COOL,'to A,\nnull B','-',1.8),(i2,HOT,'to B,\nnull A',(0,(4,1.5)),1.8)):x.plot(np.radians(an),dB(i),c=c,label=l,ls=s,lw=lw)
x.set_ylim(-20,6);x.set_yticks([-10,0]);x.set_yticklabels([]);f.text(.905,.905,'rings: −10,\n0 dBi',fontsize=8,color='#5B6873',va='top');x.set_xticks(np.radians([0,60,120,180,240,300]));x.set_xticklabels(['A, 0°','60°','B, 120°','180°','240°','300°'],fontsize=8.5);x.tick_params(axis='x',pad=1);x.grid(lw=.4,color='#CBD2D8');x.spines['polar'].set_color('#9AA5AE')
x.legend(loc='center left',bbox_to_anchor=(1.13,.08),fontsize=8.5,frameon=False,handlelength=1.3,handletextpad=.4,labelspacing=.45,borderpad=0)
for n,i in(('A',i1),('B',i2),('off',i0)):print(n,[round(float(20*np.log10(abs(a.pattern(i,z)))),1) for z in(0,120)])
# (d)
R=json.load(open('resultados_sensado.json',encoding='utf8'));C=[('mesa','5" intermitente','2.5 m\non–off'),('lejos6','5" constante','6 m\nsteady'),('lejos6','5" intermitente','6 m\non–off'),('lejos10','5" constante','10 m\nsteady')]
tit(0,.455,'(d) Detection of one 5-inch propeller (%)');x=f.add_axes([.045,.095,.51,.27]);n=np.arange(4)
for j,(m,l,c) in enumerate((('fija, 27 s','frozen antenna',MUTE),('barrido, 27 s','DR-ANT, sector sweep',HOT))):
    q=[R[a_][b_][m] for a_,b_,_ in C];v=np.array([z['deteccion'] for z in q]);lo,hi=np.array([z['intervalo_95'] for z in q]).T
    X=n+(j-.5)*.36;x.bar(X,v,.33,color=c,label=l);x.errorbar(X,v,[np.maximum(v-lo,0),np.maximum(hi-v,0)],fmt='none',ecolor='#22303C',elinewidth=.8,capsize=2.5)
    [x.text(s_,max(e,w)+3,f'{w}',ha='center',fontsize=9,color=TX) for s_,w,e in zip(X,v,hi)]
x.set_xticks(n,[c[2] for c in C],fontsize=8.5);x.tick_params(axis='x',length=0);x.set_ylim(0,118);x.set_yticks([0,50,100]);x.legend(fontsize=8.5,frameon=False,loc='lower left',bbox_to_anchor=(-.03,.98),ncol=2,handlelength=.9,handletextpad=.4,columnspacing=1.6,borderpad=0)
# (e)
M=json.load(open('resultados_comunicacion_fina.json',encoding='utf8'))['principal: 20 ns, 20 MHz, tabla 10%'];tit(.61,.455,'(e) Router A over router B (dB)');x=f.add_axes([.725,.095,.26,.27])
for y,(m,l,c) in enumerate((('busqueda del nulo','beam + null',HOT),('solo haz','beam only',COOL),('antena fija','frozen\nantenna',MUTE))):
    d,w=M[m]['mediana'],M[m]['peor_decimo'];x.plot([w,d],[y,y],c=c,lw=2.5,solid_capstyle='butt');x.plot(d,y,'o',c=c,ms=8);x.plot([w,w],[y-.16,y+.16],c=c,lw=2.5);x.text(d+1.4,y,f'{d+0:.1f}'.replace('-0.0','0').replace('.0','').replace('-','−'),va='center',fontsize=9,color=TX);x.text(w-.9,y,f'{w:.1f}'.replace('-0.0','0').replace('-','−'),va='center',ha='right',fontsize=8,color='#5B6873',bbox=dict(fc='white',ec='none',pad=.6))
x.set_yticks([0,1,2],['beam + null','beam only','frozen\nantenna'],fontsize=8.5);x.tick_params(axis='y',length=0);x.set_ylim(-.5,2.9);x.set_xlim(-12,24);x.set_xticks([0,10,20],['0','10','20'],fontsize=8.5);x.axvline(0,c='#9AA5AE',lw=.7,zorder=0);x.text(24,2.82,'dot: median; tick: worst tenth',ha='right',va='center',fontsize=8,color='#5B6873',bbox=dict(fc='white',ec='none',pad=.6))
f.savefig(O/'fig2.pdf',dpi=400);f.savefig(O/'fig2.png',dpi=200)
