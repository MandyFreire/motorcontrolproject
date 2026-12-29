# Resultados do forno com tempo morto

Gerado por `comparar.py`. Colunas: tempo morto em segundos.

## Critério J no modelo linear

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 1,16 | 8,56 | instável | instável | instável | instável |
| Smith com os ganhos sem tempo morto | 1,09 | 0,94 | 0,85 | 0,82 | 0,81 | 0,83 |
| PID | 1,40 | 1,27 | 1,19 | 1,14 | 1,12 | 1,11 |
| Smith + PI | 1,67 | 1,24 | 1,08 | 1,03 | 1,03 | 1,07 |
| Smith + PID | 1,30 | 1,12 | 1,03 | 0,99 | 0,99 | 1,02 |
| PID pela regra SIMC | 1,21 | 1,15 | 1,13 | 1,13 | 1,18 | 1,28 |

## Mst no modelo linear

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 2,99 | 161,16 | instável | instável | instável | instável |
| Smith com os ganhos sem tempo morto | 1,77 | 1,97 | 2,17 | 2,20 | 2,11 | 2,18 |
| PID | 1,60 | 1,60 | 1,60 | 1,60 | 1,60 | 1,60 |
| Smith + PI | 1,47 | 1,58 | 1,60 | 1,60 | 1,60 | 1,60 |
| Smith + PID | 1,60 | 1,60 | 1,60 | 1,60 | 1,60 | 1,60 |
| PID pela regra SIMC | 2,27 | 1,88 | 1,68 | 1,61 | 1,59 | 1,59 |

## Aumento de tempo morto que a malha aguenta (fração, busca até 3)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 1,01 | 0,00 | instável | instável | instável | instável |
| Smith com os ganhos sem tempo morto | 2,50 | 1,61 | 1,25 | 0,25 | 0,13 | 0,05 |
| PID | 3,00 | 2,82 | 2,51 | 2,26 | 2,04 | 1,83 |
| Smith + PI | 3,00 | 3,00 | 2,78 | 2,33 | 2,11 | 2,01 |
| Smith + PID | 2,97 | 2,69 | 2,35 | 2,00 | 1,81 | 1,77 |
| PID pela regra SIMC | 1,53 | 1,93 | 2,18 | 2,17 | 2,16 | 2,15 |

## Redução de tempo morto que a malha aguenta (fração, 1 = toda)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 1,00 | 1,00 | instável | instável | instável | instável |
| Smith com os ganhos sem tempo morto | 1,00 | 1,00 | 1,00 | 0,23 | 0,12 | 0,05 |
| PID | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 |
| Smith + PI | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 |
| Smith + PID | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 |
| PID pela regra SIMC | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 | 1,00 |

## 500→600 °C, acomodação em ±2 °C (s)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 807 | não acomoda | não acomoda | não acomoda | não acomoda | não acomoda |
| Smith com os ganhos sem tempo morto | 410 | 482 | 741 | 1.154 | 1.498 | 2.479 |
| PID | 1.000 | 798 | 776 | 1.608 | 2.514 | 3.828 |
| Smith + PI | 343 | 367 | 541 | 949 | 1.851 | 4.411 |
| Smith + PID | 487 | 303 | 1.098 | 1.739 | 2.052 | 2.767 |
| PID pela regra SIMC | 868 | 1.468 | 1.537 | 1.739 | 2.822 | 4.850 |

## 500→600 °C, sobressinal (°C)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 24,6 | 57,1 | 118,9 | 227,0 | 344,4 | 404,7 |
| Smith com os ganhos sem tempo morto | 3,9 | 8,5 | 15,7 | 16,8 | 16,8 | 16,8 |
| PID | 3,2 | 2,1 | 2,3 | 3,4 | 3,7 | 3,5 |
| Smith + PI | 1,5 | 1,2 | 1,3 | 0,8 | 0,0 | 0,0 |
| Smith + PID | 0,0 | 0,3 | 2,5 | 3,4 | 2,1 | 0,0 |
| PID pela regra SIMC | 8,7 | 9,8 | 5,6 | 6,6 | 4,8 | 2,5 |

## 500→600 °C, IAE (°C·s)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 15.471 | 60.461 | 234.523 | 573.719 | 1.174.906 | 2.377.863 |
| Smith com os ganhos sem tempo morto | 11.517 | 15.223 | 23.376 | 37.742 | 62.570 | 111.747 |
| PID | 16.194 | 21.669 | 33.628 | 56.778 | 97.629 | 171.896 |
| Smith + PI | 17.897 | 20.756 | 31.697 | 51.621 | 91.249 | 172.631 |
| Smith + PID | 14.713 | 16.737 | 29.377 | 49.465 | 84.197 | 152.972 |
| PID pela regra SIMC | 14.479 | 24.232 | 34.807 | 59.047 | 106.318 | 201.874 |

## Porta a 550 °C, IAE (°C·s)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 2.479 | 13.309 | 194.487 | 484.020 | 1.004.213 | 2.134.514 |
| Smith com os ganhos sem tempo morto | 4.552 | 6.629 | 10.790 | 19.118 | 35.776 | 69.083 |
| PID | 7.195 | 12.233 | 20.535 | 34.516 | 60.775 | 110.118 |
| Smith + PI | 12.673 | 14.764 | 20.628 | 34.981 | 63.725 | 119.953 |
| Smith + PID | 7.382 | 11.742 | 17.421 | 29.680 | 55.031 | 106.423 |
| PID pela regra SIMC | 1.916 | 6.522 | 17.369 | 34.008 | 67.301 | 133.894 |

## Porta a 550 °C, maior desvio (°C)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 7,9 | 10,2 | 100,0 | 219,9 | 323,7 | 371,6 |
| Smith com os ganhos sem tempo morto | 8,2 | 10,5 | 14,6 | 21,9 | 33,0 | 46,1 |
| PID | 8,3 | 12,2 | 18,1 | 25,9 | 35,6 | 46,6 |
| Smith + PI | 13,3 | 15,2 | 20,0 | 27,4 | 37,2 | 48,0 |
| Smith + PID | 7,7 | 11,9 | 17,5 | 25,1 | 35,1 | 46,7 |
| PID pela regra SIMC | 6,8 | 10,9 | 17,5 | 26,8 | 38,0 | 48,6 |

## Porta a 550 °C, volta a ±1 °C (s)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 624 | não acomoda | não acomoda | não acomoda | não acomoda | não acomoda |
| Smith com os ganhos sem tempo morto | 1.211 | 1.537 | 2.005 | 2.636 | 3.534 | 5.016 |
| PID | 1.866 | 2.455 | 3.021 | 3.676 | 4.840 | 6.924 |
| Smith + PI | 2.335 | 2.486 | 2.676 | 3.436 | 4.875 | 7.686 |
| Smith + PID | 2.062 | 2.407 | 2.519 | 3.113 | 4.363 | 6.906 |
| PID pela regra SIMC | 563 | 1.376 | 2.607 | 3.487 | 4.904 | 7.457 |

## 200→300 °C, acomodação em ±2 °C (s)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 2.316 | não acomoda | não acomoda | não acomoda | não acomoda | não acomoda |
| Smith com os ganhos sem tempo morto | 1.592 | 1.739 | 2.004 | 2.846 | 4.547 | não acomoda |
| PID | 1.912 | 2.121 | 2.799 | 4.216 | não acomoda | não acomoda |
| Smith + PI | 2.170 | 2.338 | 3.099 | 4.643 | não acomoda | não acomoda |
| Smith + PID | 1.528 | 2.024 | 2.709 | 4.219 | 8.232 | não acomoda |
| PID pela regra SIMC | 1.343 | 1.873 | 2.698 | 4.556 | não acomoda | não acomoda |

## 200→300 °C, sobressinal (°C)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 60,4 | 101,1 | 182,0 | 330,5 | 544,3 | 690,6 |
| Smith com os ganhos sem tempo morto | 33,2 | 33,5 | 28,9 | 37,5 | 55,7 | 82,7 |
| PID | 21,5 | 28,4 | 38,8 | 51,1 | 66,0 | 84,2 |
| Smith + PI | 30,6 | 33,3 | 41,0 | 49,0 | 59,6 | 72,4 |
| Smith + PID | 18,0 | 26,7 | 38,2 | 50,0 | 62,1 | 75,5 |
| PID pela regra SIMC | 31,7 | 37,5 | 42,6 | 56,8 | 71,1 | 83,6 |

## 800→900 °C, acomodação em ±2 °C (s)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 1.151 | 1.988 | não acomoda | não acomoda | não acomoda | não acomoda |
| Smith com os ganhos sem tempo morto | 1.564 | 1.997 | 2.917 | não acomoda | 7.513 | 12.567 |
| PID | 2.307 | 2.956 | 4.154 | 5.882 | não acomoda | não acomoda |
| Smith + PI | 3.033 | 3.323 | 3.932 | 5.820 | não acomoda | não acomoda |
| Smith + PID | 2.706 | 3.256 | 3.487 | 5.054 | não acomoda | não acomoda |
| PID pela regra SIMC | 422 | 1.643 | 3.460 | 5.691 | não acomoda | não acomoda |

## 800→900 °C, sobressinal (°C)

| Controlador | 30 | 60 | 120 | 240 | 480 | 960 |
|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 0,0 | 7,7 | 29,9 | 62,4 | 95,1 | 110,4 |
| Smith com os ganhos sem tempo morto | 0,0 | 0,0 | 0,0 | 7,0 | 1,0 | 2,3 |
| PID | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| Smith + PI | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| Smith + PID | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| PID pela regra SIMC | 1,7 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |

## Tempo morto real diferente do modelo, L = 60 s, IAE

| Controlador | 0,50 | 0,75 | 0,90 | 1,00 | 1,10 | 1,25 | 1,50 |
|---|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 15.471 | 24.686 | 38.428 | 60.461 | 81.282 | 101.701 | 134.726 |
| Smith com os ganhos sem tempo morto | 13.691 | 13.998 | 14.356 | 15.223 | 16.666 | 19.394 | 25.188 |
| PID | 20.807 | 21.227 | 21.476 | 21.669 | 22.090 | 23.157 | 25.563 |
| Smith + PI | 20.465 | 20.465 | 20.466 | 20.756 | 21.410 | 22.715 | 25.527 |
| Smith + PID | 16.393 | 16.553 | 16.665 | 16.737 | 17.052 | 18.496 | 21.904 |
| PID pela regra SIMC | 22.290 | 22.842 | 23.482 | 24.232 | 25.132 | 26.646 | 29.413 |

## Tempo morto real diferente do modelo, L = 60 s, oscilação no fim (°C)

| Controlador | 0,50 | 0,75 | 0,90 | 1,00 | 1,10 | 1,25 | 1,50 |
|---|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 0,0 | 0,5 | 7,8 | 25,9 | 42,1 | 54,4 | 76,3 |
| Smith com os ganhos sem tempo morto | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,1 |
| PID | 0,2 | 0,3 | 0,3 | 0,3 | 0,3 | 0,3 | 0,3 |
| Smith + PI | 0,1 | 0,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| Smith + PID | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,1 |
| PID pela regra SIMC | 0,2 | 0,2 | 0,2 | 0,2 | 0,2 | 0,2 | 0,2 |

## Tempo morto real diferente do modelo, L = 240 s, IAE

| Controlador | 0,50 | 0,75 | 0,90 | 1,00 | 1,10 | 1,25 | 1,50 |
|---|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 272.728 | 462.954 | 518.734 | 573.719 | 581.535 | 663.980 | 699.588 |
| Smith com os ganhos sem tempo morto | 185.058 | 116.962 | 42.166 | 37.742 | 38.815 | 74.139 | 203.420 |
| PID | 50.262 | 52.148 | 54.109 | 56.778 | 60.381 | 66.596 | 79.191 |
| Smith + PI | 49.654 | 49.897 | 50.606 | 51.621 | 54.329 | 60.355 | 73.316 |
| Smith + PID | 43.501 | 45.369 | 47.363 | 49.465 | 53.021 | 59.574 | 72.811 |
| PID pela regra SIMC | 49.783 | 52.302 | 55.718 | 59.047 | 62.898 | 69.244 | 83.469 |

## Tempo morto real diferente do modelo, L = 240 s, oscilação no fim (°C)

| Controlador | 0,50 | 0,75 | 0,90 | 1,00 | 1,10 | 1,25 | 1,50 |
|---|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 122,5 | 219,5 | 263,7 | 289,4 | 313,0 | 345,5 | 393,8 |
| Smith com os ganhos sem tempo morto | 59,3 | 46,1 | 0,1 | 0,0 | 0,0 | 14,8 | 49,8 |
| PID | 0,1 | 0,1 | 0,1 | 0,1 | 0,1 | 0,1 | 0,2 |
| Smith + PI | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| Smith + PID | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,1 |
| PID pela regra SIMC | 0,1 | 0,1 | 0,1 | 0,1 | 0,1 | 0,1 | 0,1 |

## Tempo morto real diferente do modelo, L = 960 s, IAE

| Controlador | 0,50 | 0,75 | 0,90 | 1,00 | 1,10 | 1,25 | 1,50 |
|---|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 1.712.245 | 2.141.500 | 2.329.093 | 2.377.863 | 2.451.825 | 2.690.574 | 2.720.999 |
| Smith com os ganhos sem tempo morto | 1.187.257 | 748.569 | 311.298 | 111.747 | 334.657 | 765.696 | 1.166.135 |
| PID | 158.246 | 158.303 | 160.043 | 171.896 | 188.886 | 216.645 | 273.036 |
| Smith + PI | 172.438 | 172.571 | 172.615 | 172.631 | 172.640 | 194.202 | 247.416 |
| Smith + PID | 152.885 | 152.950 | 152.967 | 152.972 | 163.179 | 191.329 | 249.193 |
| PID pela regra SIMC | 192.583 | 192.713 | 192.744 | 201.874 | 216.416 | 242.726 | 296.686 |

## Tempo morto real diferente do modelo, L = 960 s, oscilação no fim (°C)

| Controlador | 0,50 | 0,75 | 0,90 | 1,00 | 1,10 | 1,25 | 1,50 |
|---|---|---|---|---|---|---|---|
| PID sem refazer a sintonia | 464,2 | 548,6 | 590,3 | 575,6 | 617,4 | 646,1 | 539,9 |
| Smith com os ganhos sem tempo morto | 335,0 | 140,6 | 59,8 | 0,0 | 98,3 | 229,1 | 338,0 |
| PID | 0,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,3 |
| Smith + PI | 0,2 | 0,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,3 |
| Smith + PID | 0,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,4 |
| PID pela regra SIMC | 0,2 | 0,1 | 0,0 | 0,0 | 0,0 | 0,1 | 1,1 |

## 200 fornos, ±25 % em tudo

| L (s) | Controlador | IAE mediano | IAE no percentil 95 | sobressinal acima de 10 °C | oscilando no fim (mais de 10 °C) |
|---|---|---|---|---|---|
| 60 | PID sem refazer a sintonia | 62.954 | 112.050 | 200 | 134 |
| 60 | Smith com os ganhos sem tempo morto | 16.776 | 20.973 | 96 | 0 |
| 60 | PID | 22.475 | 28.373 | 13 | 0 |
| 60 | Smith + PI | 23.485 | 28.041 | 20 | 0 |
| 60 | Smith + PID | 19.066 | 23.168 | 20 | 0 |
| 60 | PID pela regra SIMC | 24.781 | 29.674 | 139 | 0 |
| 240 | PID sem refazer a sintonia | 564.756 | 719.495 | 200 | 200 |
| 240 | Smith com os ganhos sem tempo morto | 47.230 | 125.299 | 164 | 34 |
| 240 | PID | 59.755 | 75.424 | 59 | 0 |
| 240 | Smith + PI | 57.559 | 69.410 | 36 | 0 |
| 240 | Smith + PID | 51.959 | 67.386 | 58 | 0 |
| 240 | PID pela regra SIMC | 61.376 | 77.916 | 82 | 0 |
| 960 | PID sem refazer a sintonia | 2.404.362 | 2.821.093 | 200 | 200 |
| 960 | Smith com os ganhos sem tempo morto | 396.055 | 823.140 | 198 | 168 |
| 960 | PID | 186.156 | 237.807 | 70 | 0 |
| 960 | Smith + PI | 185.265 | 211.488 | 35 | 0 |
| 960 | Smith + PID | 171.420 | 210.865 | 51 | 0 |
| 960 | PID pela regra SIMC | 219.648 | 267.606 | 60 | 0 |
