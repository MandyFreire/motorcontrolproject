"""Figura da nota: PID, uma rede que salta e a mesma rede com os congelamentos do PID."""
import os; os.environ["OMP_NUM_THREADS"]="1"
import csv, warnings; warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from lote import *
p,K=MotorParams(),ganhos_ctms();ref=ref_padrao(p);D=coletar(make_pid(K,p),params=p)
R=[r for r in csv.DictReader(open("resultados/causa.csv")) if r["condicao"]=="original"]
S=[r for r in R if r["mudou"]=="1"]; s=min(S,key=lambda r:float(r["rmse_val"]));sem=int(s["semente"]);print("semente",sem,s)
Y0,C0,U0=simular(mapa_pid(K),1,p,ref,K);it0=itae(Y0,ref)[0];o0=sobressinal(Y0,ref)[0]
print("pid itae",it0,"os",o0);
for nome,G in(("salto",S),("sem",[r for r in R if r["mudou"]!="1"])):
    print(nome,len(G),"menor sobressinal que PID",sum(float(r["sobressinal"])<o0-1e-9 for r in G),"menor ITAE",sum(float(r["itae"])<it0 for r in G),"itae min/max",min(float(r["itae"]) for r in G),max(float(r["itae"]) for r in G))
w,_=treinar(*D,sem);f=mapa_redes([w]);Y,C,U=simular(f,1,p,ref,K);Yi,_,_=simular(f,1,p,ref,K,modo="imposta",seq=C0)
t=np.arange(600)*TS;print("congelou na amostra",np.nonzero(C[:,0])[0],"U",U[C[:,0],0],"pico pid",U0.max(),np.argmax(U0))
fig,a=plt.subplots(1,2,figsize=(10,3.8),dpi=150)
a[0].axhline(12,color="#666",lw=1,ls=":");a[0].plot(t,U0,color="#1f5fa8",lw=2,label="PID");a[0].plot(t,U,color="#c8501e",lw=1.6,ls="--",label="Rede")
k=np.nonzero(C[:,0])[0][0];a[0].plot(t[k],U[k],"o",color="#c8501e");a[0].annotate("a rede passa de 12 V\ne o integrador congela",(t[k],U[k,0]),(.2,11.965),fontsize=9,arrowprops=dict(arrowstyle="-",color="#666"))
a[0].set_xlim(.05,.3);a[0].set_ylim(11.94,12.006);a[0].ticklabel_format(useOffset=False);a[0].set_xlabel("tempo (s)");a[0].set_ylabel("tensão pedida (V)");a[0].set_title("Tensão perto do limite",fontsize=11)
a[1].axhline(100,color="#666",lw=1,ls=":");a[1].plot(t,Y0/ref*100,color="#1f5fa8",lw=2,label="PID");a[1].plot(t,Y/ref*100,color="#c8501e",lw=1.6,ls="--",label="Rede");a[1].plot(t,Yi/ref*100,color="#2a8a57",lw=1.6,ls=":",label="Rede com os congelamentos do PID")
a[1].set_xlim(.7,3);a[1].set_ylim(97,100.3);a[1].set_xlabel("tempo (s)");a[1].set_ylabel("velocidade (% da referência)");a[1].set_title("Resposta ao degrau",fontsize=11);a[1].legend(fontsize=8.5,loc="lower right",frameon=False)
for x in a:
    x.spines[["top","right"]].set_visible(False)
fig.tight_layout();fig.savefig("figura1.png")
