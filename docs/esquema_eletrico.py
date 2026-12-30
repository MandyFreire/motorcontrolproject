"""Esquema elétrico da bancada. Uso: python docs/esquema_eletrico.py  (pip install schemdraw matplotlib)
Gera PDF, SVG e PNG e confere as redes: ponta solta, curto entre redes e rede partida."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import schemdraw
import schemdraw.elements as elm

AQUI = os.path.dirname(os.path.abspath(__file__))
PRETO, AZUL, VERM = "#1c2529", "#1558b0", "#b71c1c"
plt.rcParams.update({"svg.fonttype": "path", "pdf.fonttype": 42, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(16.54, 11.69))
fig.subplots_adjust(0, 0, 1, 1)
d = schemdraw.Drawing(canvas=ax, show=False)
d.config(unit=2, fontsize=11, lw=1.5, color=PRETO)

pinos, fios, nos = [], [], []          # (rede, nome, xy), (rede, a, b), (rede, xy)

def txt(x, y, s, tam=10, cor=PRETO, ha="left", va="center", peso="normal"):
    ax.text(x, y, s, fontsize=tam, color=cor, ha=ha, va=va, fontweight=peso, linespacing=1.5, zorder=9)

def fio(rede, *pts, cor=PRETO, lw=1.5):
    for a, b in zip(pts, pts[1:]):
        fios.append((rede, a, b))
        d.add(elm.Line().at(a).to(b).color(cor).linewidth(lw))

def pino(rede, nome, xy):
    pinos.append((rede, nome, xy))

def no(rede, xy):
    nos.append((rede, xy)); d.add(elm.Dot().at(xy))

def caixa(x0, y0, x1, y1):
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=True, fc="#f7f9fa", ec=PRETO, lw=1.8, zorder=0))

def dois(el, r1, r2, a, b, nome, cor=PRETO):
    d.add(el.at(a).to(b).color(cor)); pino(r1, nome + ".1", a); pino(r2, nome + ".2", b)

def gnd(xy):
    d.add(elm.Ground().at(xy)); pino("GND", "simbolo GND", xy)

def v5(xy):
    d.add(elm.Vdd().at(xy)); txt(xy[0], xy[1] + .75, "+5V", 10, ha="center"); pino("+5V", "simbolo +5V", xy)

# ---- U1 Arduino
caixa(3, 8, 9, 19)
txt(6, 19.9, "U1", 13, ha="center", peso="bold"); txt(6, 19.35, "Arduino Uno", 11, ha="center")
for y, n, rede in [(18, "D2 (INT0)", "ENC_A"), (17.4, "D3 (INT1)", "ENC_B"), (15, "D7", "IN1"),
                   (14, "D8", "IN2"), (13, "D9 (PWM)", "ENA"), (10.5, "5V", "+5V"), (9, "GND", "GND")]:
    txt(8.8, y, n, 10.5, ha="right"); pino(rede, "U1." + n.split()[0], (9, y))
txt(3.2, 14, "USB", 10.5)
d.add(elm.Line().at((1.7, 14)).to((3, 14)).linewidth(3))
txt(.4, 15.1, "J1  USB do PC\n5 V + serial\n115200 baud", 9.5)

# ---- U2 L298N
caixa(14, 9, 20, 16)
txt(17, 16.9, "U2", 13, ha="center", peso="bold"); txt(17, 16.35, "Módulo ponte H L298N (canal A)", 11, ha="center")
for y, n in [(15, "IN1"), (14, "IN2"), (13, "ENA")]:
    txt(14.2, y, n, 10.5); pino(n, "U2." + n, (14, y))
for y, n in [(14.5, "OUT1"), (11.5, "OUT2")]:
    txt(19.8, y, n, 10.5, ha="right"); pino(n, "U2." + n, (20, y))
for x, n, rede in [(15, "+12V", "+12V_M"), (17, "GND", "GND"), (19, "+5V", "NC")]:
    txt(x, 9.35, n, 10.5, ha="center")
    if rede != "NC": pino(rede, "U2." + n, (x, 9))
d.add(elm.Line().at((19, 9)).to((19, 8.5))); d.add(elm.NoConnect().at((19, 8.5)))
txt(19.3, 8.45, "não ligar", 9.5)
txt(16.6, 11.9, "Jumper de ENA: RETIRAR", 9, VERM, ha="center", peso="bold")
txt(16.6, 11.1, "Jumper do regulador\nde 5 V: manter", 9, ha="center")

# ---- sinais
fio("IN1", (9, 15), (14, 15)); fio("IN2", (9, 14), (14, 14))
fio("ENA", (9, 13), (12, 13)); fio("ENA", (12, 13), (14, 13)); no("ENA", (12, 13))
txt(10.4, 15.25, "IN1", 9); txt(10.4, 14.25, "IN2", 9); txt(10.4, 13.25, "PWM", 9)
dois(elm.Resistor(), "ENA", "GND", (12, 13), (12, 10.3), "R1", AZUL); gnd((12, 10.3))
txt(12.4, 11.6, "R1\n10 kΩ", 10, AZUL)
fio("+5V", (9, 10.5), (10.3, 10.5)); v5((10.3, 10.5))
fio("GND", (9, 9), (10.3, 9), (10.3, 8.6)); gnd((10.3, 8.6))

# ---- motor
fio("OUT1", (20, 14.5), (21.7, 14.5))
d.add(elm.Line().at((21.7, 14.5)).to((23.1, 14.5)).color(AZUL).linestyle("--"))
for x in (21.7, 23.1): d.add(elm.Dot(open=True).at((x, 14.5)).color(AZUL))
pino("OUT1", "JP1.1", (21.7, 14.5)); pino("MOT+", "JP1.2", (23.1, 14.5))
txt(22.4, 15.35, "JP1\namperímetro", 9.5, AZUL, ha="center")
fio("MOT+", (23.1, 14.5), (24.9, 14.5), (27, 14.5)); no("MOT+", (24.9, 14.5))
fio("OUT2", (20, 11.5), (24.9, 11.5), (27, 11.5)); no("OUT2", (24.9, 11.5))
dois(elm.Capacitor(), "MOT+", "OUT2", (24.9, 14.5), (24.9, 11.5), "C2", AZUL)
txt(23.0, 13, "C2\n100 nF", 10, AZUL)
dois(elm.Motor(), "MOT+", "OUT2", (27, 14.5), (27, 11.5), "M1")
txt(25.75, 13.95, "M1", 11, peso="bold"); txt(27, 10.75, "Motor DC 12 V*", 10, ha="center")
for y, n, rede in [(14.5, "TP1", "MOT+"), (11.5, "TP2", "OUT2")]:
    d.add(elm.Dot(open=True).at((26.2, y)).color(AZUL)); txt(26.2, y + (.45 if y > 13 else .4), n, 9.5, AZUL, ha="center")

# ---- encoder
caixa(29.3, 11, 33.2, 15.5)
txt(31.2, 13.2, "B1\nEncoder em\nquadratura*", 10.5, ha="center")
d.add(elm.Line().at((27.62, 13)).to((29.3, 13)).linestyle("--")); txt(28.5, 13.35, "eixo", 9, ha="center")
for x, n, rede in [(30, "B", "ENC_B"), (31.2, "A", "ENC_A"), (32.5, "VCC", "+5V")]:
    txt(x, 15.15, n, 10.5, ha="center"); pino(rede, "B1." + n, (x, 15.5))
txt(31.2, 11.35, "GND", 10.5, ha="center"); pino("GND", "B1.GND", (31.2, 11))
fio("ENC_A", (9, 18), (31.2, 18), (31.2, 15.5))
fio("ENC_B", (9, 17.4), (30, 17.4), (30, 15.5))
txt(10.4, 18.25, "ENC_A", 9); txt(10.4, 17.62, "ENC_B", 9)
fio("+5V", (32.5, 15.5), (32.5, 16.3)); v5((32.5, 16.3))
fio("GND", (31.2, 11), (31.2, 10.4)); gnd((31.2, 10.4))

# ---- alimentação 12 V
caixa(3, 3, 7, 6.6)
txt(5, 7.45, "PS1", 13, ha="center", peso="bold"); txt(5, 6.95, "Fonte 12 V DC*", 11, ha="center")
txt(6.8, 5.8, "+", 13, ha="right"); txt(6.8, 3.8, "−", 13, ha="right")
pino("+12V", "PS1.+", (7, 5.8)); pino("GND", "PS1.-", (7, 3.8))
P = 2.4
fio("+12V", (7, 5.8), (7.8, 5.8), lw=P)
dois(elm.Fuse(), "+12V", "+12V_F", (7.8, 5.8), (9.8, 5.8), "F1", AZUL); txt(8.8, 6.6, "F1\n2 A*", 10, AZUL, ha="center")
fio("+12V_F", (9.8, 5.8), (10.4, 5.8), lw=P)
dois(elm.Button(nc=True), "+12V_F", "+12V_M", (10.4, 5.8), (12.4, 5.8), "S1", AZUL)
txt(11.4, 7.1, "S1 emergência\n(contato NF)", 10, AZUL, ha="center")
fio("+12V_M", (12.4, 5.8), (13.5, 5.8), (15, 5.8), (15, 9), lw=P); no("+12V_M", (13.5, 5.8))
dois(elm.Capacitor(polar=True), "+12V_M", "GND", (13.5, 5.8), (13.5, 3.8), "C1", AZUL)
txt(11.35, 4.75, "C1 470 µF\n25 V", 10, AZUL)
fio("GND", (7, 3.8), (9, 3.8), (13.5, 3.8), (17, 3.8), (17, 9), lw=P); no("GND", (13.5, 3.8)); no("GND", (9, 3.8))
fio("GND", (9, 3.8), (9, 3.3)); gnd((9, 3.3))
txt(15.15, 7.6, "+12 V", 9.5); txt(17.15, 7.6, "GND", 9.5)

# ---- notas e legenda
ax.add_patch(plt.Rectangle((19, 1.9), 14.4, 6.05, fill=False, ec="#90a4ae", lw=1))
txt(19.3, 7.5, "Notas", 11, peso="bold")
txt(19.3, 4.75,
    "1. Preto: ligação do firmware e do guia do repositório.\n"
    "    Azul: proteção e medição sugeridas neste esquema.\n"
    "2. * Suposição. Confirme com o modelo real da peça.\n"
    "3. Todos os GND são o mesmo ponto: fonte, U1, U2 e B1.\n"
    "4. F1 protege fiação e fonte, não o U2. Motor que puxa mais de\n"
    "    2 A travado pede outra ponte H.\n"
    "5. R1 mantém o motor parado enquanto o Arduino reinicia ou grava.\n"
    "6. JP1 fica fechado. Abra só para pôr o amperímetro em série.\n"
    "    Tensão do motor (v_max): meça entre TP1 e TP2.\n"
    "7. Depois de usar S1, rearme com o RESET do Arduino apertado.", 9.6)
ax.add_patch(plt.Rectangle((19, .6), 14.4, 1.3, fill=False, ec=PRETO, lw=1.4))
txt(19.3, 1.5, "Esquema elétrico da bancada: controle de velocidade de motor DC", 10.5, peso="bold")
txt(19.3, .97, "motorcontrolproject  |  Folha 1/1  |  Rev. A, 30/12/2026  |  Não montado nem ensaiado", 9.3)
ax.add_patch(plt.Rectangle((.2, .3), 33.5, 23.2 - 2.1, fill=False, ec=PRETO, lw=1.2))

d.draw(show=False)
ax.set_xlim(0, 33.9); ax.set_ylim(0, 21.7); ax.set_aspect("equal"); ax.axis("off")

# ================= conferência das redes =================
def sobre(p, a, b, e=1e-6):
    return min(a[0], b[0]) - e <= p[0] <= max(a[0], b[0]) + e and min(a[1], b[1]) - e <= p[1] <= max(a[1], b[1]) + e
erros = []
for r, a, b in fios:
    assert a[0] == b[0] or a[1] == b[1], ("fio inclinado", r, a, b)
    for p in (a, b):
        n = sum(q == p for _, _, q in pinos) + sum(sobre(p, s, t) for _, s, t in fios) - 1
        if n < 1: erros.append(("ponta solta", r, p))
    for r2, s, t in fios:
        if r2 != r:
            X = max(min(a[0], b[0]), min(s[0], t[0])), min(max(a[0], b[0]), max(s[0], t[0]))
            Y = max(min(a[1], b[1]), min(s[1], t[1])), min(max(a[1], b[1]), max(s[1], t[1]))
            if X[0] <= X[1] and Y[0] <= Y[1]: erros.append(("fios de redes diferentes se tocam", r, r2, X, Y))
    for r2, n, p in pinos:
        if r2 != r and sobre(p, a, b): erros.append(("fio toca pino de outra rede", r, n))
for r, n, p in pinos:
    if not any(r2 == r and sobre(p, a, b) for r2, a, b in fios) and not any(q == p and n2 != n for _, n2, q in pinos):
        erros.append(("pino solto", n))
# cada rede tem que ser um grupo só (GND e +5V se unem pelos símbolos)
for rede in sorted({r for r, _, _ in pinos}):
    f = [(a, b) for r, a, b in fios if r == rede]
    grupos = [{i} for i in range(len(f))]
    for i in range(len(f)):
        for j in range(i):
            if any(sobre(p, *f[j]) for p in f[i]) or any(sobre(p, *f[i]) for p in f[j]):
                gi = next(g for g in grupos if i in g); gj = next(g for g in grupos if j in g)
                if gi is not gj: gi |= gj; grupos.remove(gj)
    if rede in ("GND", "+5V"):
        sim = [p for r, n, p in pinos if n == "simbolo " + rede]
        for g in grupos:
            if not any(sobre(p, *f[i]) for i in g for p in sim): erros.append(("sem símbolo", rede))
    elif len(grupos) != 1: erros.append(("rede partida", rede, len(grupos)))
    print(f"{rede:8s}", ", ".join(n for r, n, _ in pinos if r == rede and "simbolo" not in n))
assert not erros, erros
print("redes OK")

for ext, meta in (("pdf", {"Creator": None, "Producer": None}), ("svg", {"Creator": None, "Date": None}), ("png", {"Software": None})):
    fig.savefig(os.path.join(AQUI, "esquema_eletrico." + ext), dpi=180, metadata=meta)
