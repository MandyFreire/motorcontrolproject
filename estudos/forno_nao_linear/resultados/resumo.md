# Resultados dos testes

Gerado por `comparar.py`. Tudo é simulação.

## Degraus: IAE dividido pelo mínimo físico (só subidas)

| Controlador | 150→250 | 350→450 | 650→750 | 500→900 | 300→900 |
|---|---|---|---|---|---|
| PID fixo | 1,97 | 1,49 | 1,79 | 1,37 | 1,23 |
| PID por tabela | 1,67 | 1,29 | 1,16 | 1,02 | 1,01 |
| Fuzzy no erro | 1,70 | 1,50 | 1,97 | 1,14 | 1,07 |
| Fuzzy no erro e na temperatura | 1,69 | 1,20 | 1,08 | 1,01 | 1,01 |
| PID sintonizado a frio | 1,70 | 1,77 | 3,85 | 2,06 | 1,64 |
| PID sintonizado a quente | 10,93 | 4,85 | 1,37 | 1,02 | 1,01 |

## Degraus: IAE (°C·s)

| Controlador | 150→250 | 350→450 | 650→750 | 500→900 | 300→900 | 900→600 | 500→400 |
|---|---|---|---|---|---|---|---|
| PID fixo | 17827 | 11590 | 13560 | 117473 | 204660 | 96433 | 36956 |
| PID por tabela | 15160 | 10021 | 8750 | 87818 | 169334 | 76623 | 36976 |
| Fuzzy no erro | 15433 | 11639 | 14924 | 97575 | 179120 | 73993 | 34926 |
| Fuzzy no erro e na temperatura | 15328 | 9307 | 8202 | 86543 | 167911 | 70684 | 34394 |
| PID sintonizado a frio | 15460 | 13803 | 29120 | 177116 | 274040 | 148778 | 43538 |
| PID sintonizado a quente | 99152 | 37712 | 10342 | 87558 | 168937 | 72745 | 64308 |

## Degraus: ISE (°C²·s)

| Controlador | 150→250 | 350→450 | 650→750 | 500→900 | 300→900 | 900→600 | 500→400 |
|---|---|---|---|---|---|---|---|
| PID fixo | 840018 | 676197 | 650377 | 24191300 | 70344500 | 13859600 | 2400940 |
| PID por tabela | 829257 | 660954 | 590255 | 23719800 | 69693200 | 13588100 | 2401740 |
| Fuzzy no erro | 830100 | 683884 | 707951 | 23896800 | 69873900 | 13608300 | 2401350 |
| Fuzzy no erro e na temperatura | 828764 | 639611 | 579259 | 23684100 | 69647300 | 13511700 | 2398050 |
| PID sintonizado a frio | 836051 | 694674 | 741757 | 25613000 | 72319200 | 14967500 | 2418350 |
| PID sintonizado a quente | 5071010 | 1269780 | 605397 | 23710800 | 69678200 | 13518300 | 2611600 |

## Degraus: ITAE (°C·s²)

| Controlador | 150→250 | 350→450 | 650→750 | 500→900 | 300→900 | 900→600 | 500→400 |
|---|---|---|---|---|---|---|---|
| PID fixo | 8022920 | 3175360 | 4968960 | 59588200 | 91819600 | 52488300 | 12570500 |
| PID por tabela | 4154690 | 1227910 | 578742 | 12843400 | 31213600 | 16834600 | 12292400 |
| Fuzzy no erro | 3189000 | 1451120 | 6621590 | 33163300 | 52182100 | 13806800 | 8042340 |
| Fuzzy no erro e na temperatura | 3127270 | 713368 | 505464 | 12645300 | 30735400 | 11744500 | 7589410 |
| PID sintonizado a frio | 5252460 | 8914840 | 42715500 | 232944000 | 300440000 | 204480000 | 32320500 |
| PID sintonizado a quente | 124419000 | 41669500 | 1134620 | 12721100 | 30970700 | 14002500 | 107109000 |

## Degraus: Sobressinal (% do degrau)

| Controlador | 150→250 | 350→450 | 650→750 | 500→900 | 300→900 | 900→600 | 500→400 |
|---|---|---|---|---|---|---|---|
| PID fixo | 11,9 | 1,6 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| PID por tabela | 10,3 | 3,9 | 5,5 | 0,0 | 0,0 | 0,0 | 0,7 |
| Fuzzy no erro | 12,4 | 5,1 | 6,1 | 0,7 | 0,4 | 0,7 | 2,0 |
| Fuzzy no erro e na temperatura | 12,2 | 5,8 | 4,1 | 0,6 | 0,6 | 0,2 | 1,7 |
| PID sintonizado a frio | 9,6 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| PID sintonizado a quente | 81,3 | 51,4 | 15,2 | 0,0 | 0,0 | 2,6 | 8,7 |

## Degraus: Acomodação em ±2 % do degrau (s)

| Controlador | 150→250 | 350→450 | 650→750 | 500→900 | 300→900 | 900→600 | 500→400 |
|---|---|---|---|---|---|---|---|
| PID fixo | 1274 | 243 | 592 | 1790 | 1658 | 2020 | 1100 |
| PID por tabela | 733 | 369 | 309 | 506 | 628 | 909 | 1202 |
| Fuzzy no erro | 826 | 635 | 862 | 674 | 770 | 671 | 698 |
| Fuzzy no erro e na temperatura | 816 | 398 | 249 | 447 | 580 | 594 | 664 |
| PID sintonizado a frio | 723 | 295 | 4159 | 5151 | 4499 | 5507 | 2693 |
| PID sintonizado a quente | 5912 | 4637 | 490 | 495 | 616 | 859 | não voltou |

## Perturbação: porta entreaberta, perda 30 % maior, maior desvio (°C)

| Controlador | 300 °C | 600 °C | 900 °C |
|---|---|---|---|
| PID fixo | 1,87 | 4,37 | 9,72 |
| PID por tabela | 2,01 | 6,55 | 17,13 |
| Fuzzy no erro | 0,76 | 2,00 | 5,80 |
| Fuzzy no erro e na temperatura | 0,92 | 4,43 | 11,55 |
| PID sintonizado a frio | 2,12 | 4,95 | 12,05 |
| PID sintonizado a quente | 9,46 | 8,05 | 17,03 |

## Perturbação: porta entreaberta, perda 30 % maior, IAE (°C·s)

| Controlador | 300 °C | 600 °C | 900 °C |
|---|---|---|---|
| PID fixo | 1127 | 4901 | 14497 |
| PID por tabela | 1943 | 2195 | 2832 |
| Fuzzy no erro | 64 | 300 | 3251 |
| Fuzzy no erro e na temperatura | 98 | 455 | 1285 |
| PID sintonizado a frio | 3088 | 13101 | 37304 |
| PID sintonizado a quente | 27927 | 1894 | 2797 |

## Perturbação: porta entreaberta, perda 30 % maior, tempo até voltar a ±1 °C (s)

| Controlador | 300 °C | 600 °C | 900 °C |
|---|---|---|---|
| PID fixo | 251 | 1692 | 3144 |
| PID por tabela | 286 | 632 | 310 |
| Fuzzy no erro | 0 | 228 | 668 |
| Fuzzy no erro e na temperatura | 0 | 120 | 271 |
| PID sintonizado a frio | 348 | 5041 | não voltou |
| PID sintonizado a quente | não voltou | 592 | 308 |

## Perturbação: queda de 15 % na potência, maior desvio (°C)

| Controlador | 300 °C | 600 °C | 900 °C |
|---|---|---|---|
| PID fixo | 0,62 | 2,15 | 5,75 |
| PID por tabela | 0,70 | 3,11 | 9,09 |
| Fuzzy no erro | 0,11 | 0,44 | 1,52 |
| Fuzzy no erro e na temperatura | 0,17 | 1,37 | 5,76 |
| PID sintonizado a frio | 0,78 | 2,70 | 7,17 |
| PID sintonizado a quente | 9,51 | 3,65 | 9,02 |

## Perturbação: queda de 15 % na potência, IAE (°C·s)

| Controlador | 300 °C | 600 °C | 900 °C |
|---|---|---|---|
| PID fixo | 662 | 2883 | 8534 |
| PID por tabela | 1135 | 1281 | 1717 |
| Fuzzy no erro | 27 | 118 | 1645 |
| Fuzzy no erro e na temperatura | 41 | 226 | 999 |
| PID sintonizado a frio | 1800 | 7704 | 22057 |
| PID sintonizado a quente | 21903 | 1123 | 1690 |

## Perturbação: queda de 15 % na potência, tempo até voltar a ±1 °C (s)

| Controlador | 300 °C | 600 °C | 900 °C |
|---|---|---|---|
| PID fixo | 0 | 1156 | 2484 |
| PID por tabela | 0 | 506 | 321 |
| Fuzzy no erro | 0 | 0 | 302 |
| Fuzzy no erro e na temperatura | 0 | 132 | 301 |
| PID sintonizado a frio | 0 | 3438 | não voltou |
| PID sintonizado a quente | não voltou | 500 | 318 |

## 200 fornos sorteados, parâmetros ±25 %, com ruído de 0,5 °C

| Controlador | Degrau | IAE mediano | Sobressinal mediano | Sobressinal, pior de 20 | Fornos acima de 10 % |
|---|---|---|---|---|---|
| PID fixo | 200→300 | 15948 | 7,7 % | 19,0 % | 62 |
| PID por tabela | 200→300 | 12913 | 6,0 % | 17,3 % | 52 |
| Fuzzy no erro | 200→300 | 22761 | 8,9 % | 20,2 % | 63 |
| Fuzzy no erro e na temperatura | 200→300 | 18192 | 9,1 % | 20,2 % | 65 |
| PID sintonizado a frio | 200→300 | 13180 | 5,4 % | 15,4 % | 38 |
| PID sintonizado a quente | 200→300 | 67568 | 72,4 % | 90,6 % | 200 |
| PID fixo | 500→600 | 10739 | 0,3 % | 1,1 % | 0 |
| PID por tabela | 500→600 | 9155 | 4,9 % | 9,1 % | 6 |
| Fuzzy no erro | 500→600 | 13674 | 6,1 % | 6,6 % | 0 |
| Fuzzy no erro e na temperatura | 500→600 | 8859 | 6,7 % | 11,6 % | 20 |
| PID sintonizado a frio | 500→600 | 18108 | 0,0 % | 0,0 % | 0 |
| PID sintonizado a quente | 500→600 | 16976 | 33,3 % | 41,5 % | 200 |
| PID fixo | 800→900 | 19649 | 0,0 % | 0,0 % | 0 |
| PID por tabela | 800→900 | 11016 | 1,8 % | 7,3 % | 1 |
| Fuzzy no erro | 800→900 | 17497 | 3,9 % | 6,1 % | 0 |
| Fuzzy no erro e na temperatura | 800→900 | 10707 | 2,8 % | 7,4 % | 3 |
| PID sintonizado a frio | 800→900 | 36907 | 0,0 % | 0,0 % | 0 |
| PID sintonizado a quente | 800→900 | 10989 | 1,7 % | 7,1 % | 0 |
