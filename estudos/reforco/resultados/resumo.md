# Resultados do treino por reforço

Simulação. Gerado por `testar.py`. O PID publicado vale 1.

### 48 ensaios de escolha

| Controlador | J | Erro na referência | Erro com carga | Sobressinal máx. (%) | Atividade |
|---|---|---|---|---|---|
| PID publicado | 1.000 | 1.000 | 1.000 | 10.9 | 1.000 |
| Rede publicada (clone) | 1.000 | 1.000 | 1.000 | 10.9 | 1.002 |
| PID, otimizador | 1.121 | 1.094 | 1.149 | 5.0 | 1.000 |
| PID, reforço | 1.130 | 1.102 | 1.159 | 4.9 | 0.984 |
| Rede, clone + reforço | 0.901 | 1.051 | 0.750 | 5.0 | 0.769 |
| Rede, reforço do zero | 0.861 | 0.981 | 0.742 | 4.9 | 0.883 |
| PID completo, otimizador | 0.746 | 0.858 | 0.634 | 5.0 | 1.000 |
| PID completo, reforço | 0.752 | 0.884 | 0.620 | 5.0 | 0.996 |
| Rede completa, só clone | 0.746 | 0.858 | 0.634 | 5.0 | 1.000 |
| Rede completa, clone + reforço | 0.690 | 0.797 | 0.584 | 4.3 | 0.990 |
| Rede completa, reforço do zero | 0.718 | 0.846 | 0.590 | 3.1 | 0.992 |
| PID, otimizador, 2ª rodada | 1.122 | 1.094 | 1.149 | 5.0 | 0.998 |
| Rede, clone + reforço, 2ª rodada | 0.886 | 1.022 | 0.749 | 4.1 | 0.739 |
| Rede, reforço do zero, 2ª rodada | 0.849 | 0.960 | 0.738 | 5.0 | 0.873 |
| PID completo, otimizador, 2ª rodada | 0.754 | 0.858 | 0.650 | 5.0 | 0.965 |
| Rede completa, só clone, 2ª rodada | 0.755 | 0.859 | 0.650 | 5.0 | 0.964 |
| Rede completa, clone + reforço, 2ª rodada | 0.721 | 0.791 | 0.651 | 4.8 | 0.892 |
| Rede completa, reforço do zero, 2ª rodada | 0.705 | 0.782 | 0.627 | 4.8 | 0.935 |
| Rede completa, clone + reforço, 3ª rodada | 0.718 | 0.806 | 0.630 | 4.3 | 0.943 |
| Rede completa, reforço do zero, 3ª rodada | 0.703 | 0.785 | 0.621 | 4.9 | 0.942 |
| PID completo do estudo do fuzzy | 0.737 | 0.828 | 0.646 | 5.0 | 1.000 |
| Fuzzy do estudo anterior | 0.688 | 0.759 | 0.616 | 4.9 | 0.999 |
| PID completo incremental, 2ª rodada | 0.744 | 0.827 | 0.661 | 5.0 | 0.959 |
| Fuzzy reajustado, 2ª rodada | 0.720 | 0.781 | 0.659 | 4.9 | 0.931 |

### Motor nominal, 20 sementes novas de ruído, referências de 30, 67 e 90 %

| Controlador | J | Erro na referência | Erro com carga | Sobressinal máx. (%) | Atividade |
|---|---|---|---|---|---|
| PID publicado | 1.000 | 1.000 | 1.000 | 0.8 | 1.000 |
| Rede publicada (clone) | 1.008 | 1.000 | 1.016 | 0.8 | 1.020 |
| PID, otimizador | 1.228 | 1.171 | 1.286 | 0.1 | 1.001 |
| PID, reforço | 1.235 | 1.177 | 1.294 | 0.1 | 0.985 |
| Rede, clone + reforço | 0.896 | 1.066 | 0.726 | 1.0 | 0.660 |
| Rede, reforço do zero | 0.859 | 1.015 | 0.702 | 0.9 | 1.078 |
| PID completo, otimizador | 0.759 | 0.904 | 0.614 | 1.8 | 0.967 |
| PID completo, reforço | 0.778 | 0.936 | 0.621 | 1.9 | 0.963 |
| Rede completa, só clone | 0.759 | 0.904 | 0.614 | 1.8 | 0.967 |
| Rede completa, clone + reforço | 0.711 | 0.837 | 0.585 | 1.8 | 0.948 |
| Rede completa, reforço do zero | 0.756 | 0.906 | 0.606 | 1.8 | 0.931 |
| PID, otimizador, 2ª rodada | 1.227 | 1.170 | 1.285 | 0.1 | 0.999 |
| Rede, clone + reforço, 2ª rodada | 0.867 | 1.023 | 0.711 | 1.4 | 0.691 |
| Rede, reforço do zero, 2ª rodada | 0.840 | 0.984 | 0.696 | 1.1 | 0.915 |
| PID completo, otimizador, 2ª rodada | 0.766 | 0.906 | 0.626 | 1.7 | 0.937 |
| Rede completa, só clone, 2ª rodada | 0.766 | 0.906 | 0.626 | 1.7 | 0.934 |
| Rede completa, clone + reforço, 2ª rodada | 0.747 | 0.830 | 0.665 | 1.6 | 0.764 |
| Rede completa, reforço do zero, 2ª rodada | 0.725 | 0.831 | 0.619 | 1.5 | 0.884 |
| Rede completa, clone + reforço, 3ª rodada | 0.745 | 0.868 | 0.622 | 1.6 | 0.924 |
| Rede completa, reforço do zero, 3ª rodada | 0.734 | 0.847 | 0.621 | 1.5 | 0.851 |
| PID completo do estudo do fuzzy | 0.779 | 0.872 | 0.687 | 1.7 | 0.968 |
| Fuzzy do estudo anterior | 0.771 | 0.843 | 0.699 | 1.6 | 0.966 |
| PID completo incremental, 2ª rodada | 0.781 | 0.873 | 0.689 | 1.7 | 0.927 |
| Fuzzy reajustado, 2ª rodada | 0.769 | 0.847 | 0.691 | 1.7 | 0.900 |

### Sem ruído

| Controlador | J | Erro na referência | Erro com carga | Sobressinal máx. (%) | Atividade |
|---|---|---|---|---|---|
| PID publicado | 1.000 | 1.000 | 1.000 | 0.1 | 1.000 |
| Rede publicada (clone) | 1.012 | 1.000 | 1.023 | 0.1 | 0.999 |
| PID, otimizador | 1.272 | 1.182 | 1.363 | 0.0 | 0.988 |
| PID, reforço | 1.280 | 1.189 | 1.371 | 0.0 | 0.974 |
| Rede, clone + reforço | 0.870 | 1.080 | 0.660 | 0.0 | 1.251 |
| Rede, reforço do zero | 0.819 | 1.005 | 0.633 | 0.0 | 1.251 |
| PID completo, otimizador | 0.710 | 0.903 | 0.516 | 0.6 | 1.390 |
| PID completo, reforço | 0.730 | 0.942 | 0.519 | 0.4 | 1.350 |
| Rede completa, só clone | 0.710 | 0.903 | 0.516 | 0.6 | 1.391 |
| Rede completa, clone + reforço | 0.659 | 0.840 | 0.477 | 0.4 | 1.496 |
| Rede completa, reforço do zero | 0.700 | 0.908 | 0.493 | 0.1 | 1.506 |
| PID, otimizador, 2ª rodada | 1.272 | 1.183 | 1.362 | 0.0 | 0.987 |
| Rede, clone + reforço, 2ª rodada | 0.827 | 1.034 | 0.619 | 0.0 | 1.246 |
| Rede, reforço do zero, 2ª rodada | 0.804 | 0.985 | 0.623 | 0.0 | 1.222 |
| PID completo, otimizador, 2ª rodada | 0.717 | 0.908 | 0.526 | 0.5 | 1.434 |
| Rede completa, só clone, 2ª rodada | 0.717 | 0.908 | 0.525 | 0.5 | 1.435 |
| Rede completa, clone + reforço, 2ª rodada | 0.708 | 0.829 | 0.586 | 1.1 | 1.617 |
| Rede completa, reforço do zero, 2ª rodada | 0.676 | 0.836 | 0.516 | 0.5 | 1.540 |
| Rede completa, clone + reforço, 3ª rodada | 0.696 | 0.870 | 0.523 | 0.3 | 1.656 |
| Rede completa, reforço do zero, 3ª rodada | 0.685 | 0.852 | 0.519 | 0.4 | 1.523 |
| PID completo do estudo do fuzzy | 0.704 | 0.869 | 0.539 | 0.5 | 1.337 |
| Fuzzy do estudo anterior | 0.717 | 0.864 | 0.569 | 0.1 | 1.380 |
| PID completo incremental, 2ª rodada | 0.708 | 0.871 | 0.544 | 0.4 | 1.293 |
| Fuzzy reajustado, 2ª rodada | 0.717 | 0.876 | 0.558 | 0.0 | 1.270 |

### Ruído 4 vezes maior

| Controlador | J | Erro na referência | Erro com carga | Sobressinal máx. (%) | Atividade |
|---|---|---|---|---|---|
| PID publicado | 1.000 | 1.000 | 1.000 | 2.9 | 1.000 |
| Rede publicada (clone) | 1.003 | 0.991 | 1.015 | 3.7 | 0.849 |
| PID, otimizador | 1.143 | 1.142 | 1.143 | 2.1 | 1.003 |
| PID, reforço | 1.144 | 1.145 | 1.143 | 2.1 | 0.988 |
| Rede, clone + reforço | 0.946 | 1.035 | 0.857 | 4.8 | 0.572 |
| Rede, reforço do zero | 0.970 | 1.036 | 0.905 | 4.4 | 1.272 |
| PID completo, otimizador | 0.861 | 0.924 | 0.799 | 6.8 | 0.901 |
| PID completo, reforço | 0.869 | 0.945 | 0.794 | 6.3 | 0.897 |
| Rede completa, só clone | 0.861 | 0.924 | 0.797 | 6.8 | 0.903 |
| Rede completa, clone + reforço | 0.822 | 0.864 | 0.780 | 7.3 | 0.955 |
| Rede completa, reforço do zero | 0.843 | 0.904 | 0.782 | 6.3 | 0.874 |
| PID, otimizador, 2ª rodada | 1.142 | 1.141 | 1.143 | 2.1 | 1.002 |
| Rede, clone + reforço, 2ª rodada | 0.956 | 1.015 | 0.897 | 6.2 | 0.544 |
| Rede, reforço do zero, 2ª rodada | 0.983 | 1.005 | 0.962 | 4.9 | 1.315 |
| PID completo, otimizador, 2ª rodada | 0.864 | 0.926 | 0.802 | 6.6 | 0.872 |
| Rede completa, só clone, 2ª rodada | 0.864 | 0.926 | 0.801 | 6.6 | 0.870 |
| Rede completa, clone + reforço, 2ª rodada | 0.812 | 0.845 | 0.778 | 6.5 | 0.724 |
| Rede completa, reforço do zero, 2ª rodada | 0.810 | 0.838 | 0.782 | 6.1 | 0.813 |
| Rede completa, clone + reforço, 3ª rodada | 0.838 | 0.886 | 0.791 | 6.2 | 0.845 |
| Rede completa, reforço do zero, 3ª rodada | 0.817 | 0.853 | 0.781 | 6.1 | 0.808 |
| PID completo do estudo do fuzzy | 1.287 | 0.927 | 1.646 | 6.9 | 0.955 |
| Fuzzy do estudo anterior | 1.251 | 0.858 | 1.644 | 13.2 | 0.939 |
| PID completo incremental, 2ª rodada | 1.252 | 0.925 | 1.580 | 6.9 | 0.916 |
| Fuzzy reajustado, 2ª rodada | 1.187 | 0.882 | 1.491 | 20.9 | 0.879 |

### Medição quantizada em 2 % e 1 amostra de atraso

| Controlador | J | Erro na referência | Erro com carga | Sobressinal máx. (%) | Atividade |
|---|---|---|---|---|---|
| PID publicado | 1.000 | 1.000 | 1.000 | 0.8 | 1.000 |
| Rede publicada (clone) | 1.008 | 1.000 | 1.017 | 0.8 | 1.019 |
| PID, otimizador | 1.220 | 1.162 | 1.277 | 0.1 | 1.000 |
| PID, reforço | 1.224 | 1.167 | 1.281 | 0.1 | 0.986 |
| Rede, clone + reforço | 0.913 | 1.066 | 0.760 | 1.4 | 0.694 |
| Rede, reforço do zero | 0.874 | 1.014 | 0.733 | 1.1 | 1.133 |
| PID completo, otimizador | 0.780 | 0.906 | 0.654 | 1.9 | 1.028 |
| PID completo, reforço | 0.793 | 0.937 | 0.649 | 1.8 | 1.023 |
| Rede completa, só clone | 0.781 | 0.906 | 0.656 | 1.9 | 1.027 |
| Rede completa, clone + reforço | 0.727 | 0.841 | 0.614 | 1.8 | 1.015 |
| Rede completa, reforço do zero | 0.771 | 0.907 | 0.635 | 1.7 | 0.989 |
| PID, otimizador, 2ª rodada | 1.218 | 1.162 | 1.274 | 0.1 | 0.999 |
| Rede, clone + reforço, 2ª rodada | 0.887 | 1.023 | 0.752 | 1.8 | 0.719 |
| Rede, reforço do zero, 2ª rodada | 0.860 | 0.984 | 0.736 | 1.5 | 0.996 |
| PID completo, otimizador, 2ª rodada | 0.785 | 0.907 | 0.663 | 2.0 | 0.996 |
| Rede completa, só clone, 2ª rodada | 0.786 | 0.907 | 0.666 | 2.0 | 0.991 |
| Rede completa, clone + reforço, 2ª rodada | 0.765 | 0.832 | 0.697 | 1.7 | 0.806 |
| Rede completa, reforço do zero, 2ª rodada | 0.742 | 0.833 | 0.650 | 1.6 | 0.936 |
| Rede completa, clone + reforço, 3ª rodada | 0.762 | 0.870 | 0.653 | 1.7 | 0.976 |
| Rede completa, reforço do zero, 3ª rodada | 0.749 | 0.848 | 0.650 | 1.6 | 0.903 |
| PID completo do estudo do fuzzy | 0.806 | 0.875 | 0.737 | 2.0 | 1.034 |
| Fuzzy do estudo anterior | 0.796 | 0.845 | 0.747 | 1.7 | 1.025 |
| PID completo incremental, 2ª rodada | 0.807 | 0.876 | 0.738 | 1.8 | 0.987 |
| Fuzzy reajustado, 2ª rodada | 0.792 | 0.847 | 0.738 | 1.8 | 0.959 |

### 1.000 motores e sequências sorteados

| Controlador | Razão de IAE para o PID publicado (IC 95 %) | Ganha em | Atividade | Partidas acima de 5 % |
|---|---|---|---|---|
| PID publicado | 1.000 (1.000 a 1.000) | 0 | 1.000 | 145 |
| Rede publicada (clone) | 0.982 (0.981 a 0.983) | 912 | 1.007 | 145 |
| PID, otimizador | 1.104 (1.100 a 1.109) | 98 | 1.000 | 23 |
| PID, reforço | 1.112 (1.108 a 1.116) | 82 | 0.984 | 24 |
| Rede, clone + reforço | 0.871 (0.866 a 0.876) | 929 | 0.861 | 7 |
| Rede, reforço do zero | 0.881 (0.876 a 0.886) | 942 | 0.987 | 25 |
| PID completo, otimizador | 0.822 (0.817 a 0.828) | 977 | 1.037 | 13 |
| PID completo, reforço | 0.837 (0.831 a 0.843) | 965 | 1.047 | 10 |
| Rede completa, só clone | 0.948 (0.939 a 0.956) | 571 | 1.014 | 13 |
| Rede completa, clone + reforço | 0.906 (0.896 a 0.914) | 676 | 1.064 | 13 |
| Rede completa, reforço do zero | 0.905 (0.900 a 0.910) | 887 | 0.999 | 7 |
| PID, otimizador, 2ª rodada | 1.105 (1.101 a 1.109) | 97 | 0.998 | 24 |
| Rede, clone + reforço, 2ª rodada | 0.853 (0.847 a 0.859) | 944 | 0.844 | 10 |
| Rede, reforço do zero, 2ª rodada | 0.823 (0.818 a 0.828) | 993 | 0.983 | 19 |
| PID completo, otimizador, 2ª rodada | 0.828 (0.823 a 0.833) | 976 | 0.994 | 13 |
| Rede completa, só clone, 2ª rodada | 0.828 (0.823 a 0.833) | 976 | 0.994 | 13 |
| Rede completa, clone + reforço, 2ª rodada | 0.730 (0.726 a 0.735) | 1000 | 0.969 | 12 |
| Rede completa, reforço do zero, 2ª rodada | 0.734 (0.730 a 0.738) | 1000 | 0.993 | 23 |
| Rede completa, clone + reforço, 3ª rodada | 0.785 (0.781 a 0.789) | 1000 | 0.992 | 14 |
| Rede completa, reforço do zero, 3ª rodada | 0.765 (0.761 a 0.768) | 1000 | 0.991 | 23 |
| PID completo do estudo do fuzzy | 0.794 (0.788 a 0.800) | 987 | 1.044 | 28 |
| Fuzzy do estudo anterior | 0.777 (0.772 a 0.782) | 1000 | 1.084 | 47 |
| PID completo incremental, 2ª rodada | 0.801 (0.795 a 0.806) | 990 | 0.994 | 29 |
| Fuzzy reajustado, 2ª rodada | 0.773 (0.769 a 0.777) | 1000 | 0.988 | 40 |

### 1.000 motores novos, só partida do zero e carga

| Controlador | Razão para o PID publicado | Razão para o PID completo | Ganha do PID completo em |
|---|---|---|---|
| PID publicado | 1.000 | 1.230 | 116 |
| Rede publicada (clone) | 1.000 | 1.231 | 116 |
| PID, otimizador | 1.131 | 1.391 | 25 |
| PID, reforço | 1.137 | 1.400 | 23 |
| Rede, clone + reforço | 0.995 | 1.224 | 4 |
| Rede, reforço do zero | 0.943 | 1.160 | 371 |
| PID completo, otimizador | 0.813 | 1.000 | 0 |
| PID completo, reforço | 0.836 | 1.028 | 305 |
| Rede completa, só clone | 0.813 | 1.000 | 356 |
| Rede completa, clone + reforço | 0.759 | 0.934 | 904 |
| Rede completa, reforço do zero | 0.806 | 0.991 | 631 |
| PID, otimizador, 2ª rodada | 1.131 | 1.392 | 26 |
| Rede, clone + reforço, 2ª rodada | 0.963 | 1.185 | 13 |
| Rede, reforço do zero, 2ª rodada | 0.917 | 1.128 | 247 |
| PID completo, otimizador, 2ª rodada | 0.815 | 1.003 | 564 |
| Rede completa, só clone, 2ª rodada | 0.815 | 1.003 | 565 |
| Rede completa, clone + reforço, 2ª rodada | 0.760 | 0.935 | 858 |
| Rede completa, reforço do zero, 2ª rodada | 0.754 | 0.928 | 837 |
| Rede completa, clone + reforço, 3ª rodada | 0.775 | 0.953 | 778 |
| Rede completa, reforço do zero, 3ª rodada | 0.761 | 0.937 | 833 |
| PID completo do estudo do fuzzy | 0.785 | 0.966 | 943 |
| Fuzzy do estudo anterior | 0.735 | 0.904 | 931 |
| PID completo incremental, 2ª rodada | 0.789 | 0.971 | 792 |
| Fuzzy reajustado, 2ª rodada | 0.754 | 0.927 | 785 |

### Par a par nos mesmos 1.000

| Razão de IAE | Média geométrica (IC 95 %) | O primeiro ganha em |
|---|---|---|
| Rede completa, clone + reforço, 3ª rodada / Rede publicada (clone) | 0.799 (0.795 a 0.803) | 999 |
| Rede completa, clone + reforço, 3ª rodada / Rede completa, só clone, 2ª rodada | 0.948 (0.946 a 0.950) | 928 |
| Rede completa, clone + reforço, 3ª rodada / PID completo, otimizador, 2ª rodada | 0.948 (0.946 a 0.950) | 928 |
| Rede completa, clone + reforço, 3ª rodada / PID completo incremental, 2ª rodada | 0.980 (0.978 a 0.983) | 710 |
| Rede completa, clone + reforço, 3ª rodada / Fuzzy reajustado, 2ª rodada | 1.015 (1.012 a 1.017) | 366 |
| Rede completa, clone + reforço, 3ª rodada / Fuzzy do estudo anterior | 1.010 (1.007 a 1.014) | 388 |
| Rede completa, clone + reforço, 3ª rodada / Rede completa, clone + reforço, 2ª rodada | 1.075 (1.071 a 1.079) | 125 |
| Rede completa, clone + reforço, 3ª rodada / Rede completa, reforço do zero, 3ª rodada | 1.027 (1.026 a 1.028) | 61 |
| Rede, clone + reforço, 2ª rodada / Rede publicada (clone) | 0.868 (0.862 a 0.874) | 885 |
| Rede, clone + reforço, 2ª rodada / PID, otimizador, 2ª rodada | 0.772 (0.765 a 0.778) | 983 |
| Rede, clone + reforço, 2ª rodada / PID completo, otimizador, 2ª rodada | 1.030 (1.026 a 1.033) | 297 |
| Rede, clone + reforço, 2ª rodada / Rede, reforço do zero, 2ª rodada | 1.036 (1.034 a 1.038) | 107 |
| Rede completa, clone + reforço, 2ª rodada / Rede publicada (clone) | 0.744 (0.739 a 0.749) | 1000 |
| Rede completa, clone + reforço, 2ª rodada / Rede completa, só clone, 2ª rodada | 0.882 (0.879 a 0.885) | 986 |
| Rede completa, clone + reforço, 2ª rodada / PID completo, otimizador, 2ª rodada | 0.882 (0.879 a 0.885) | 986 |
| Rede completa, clone + reforço, 2ª rodada / Rede completa, reforço do zero, 2ª rodada | 0.995 (0.993 a 0.998) | 486 |
| Rede completa, clone + reforço, 2ª rodada / PID completo incremental, 2ª rodada | 0.912 (0.909 a 0.915) | 963 |
| Rede completa, clone + reforço, 2ª rodada / Fuzzy reajustado, 2ª rodada | 0.944 (0.942 a 0.947) | 880 |
| Fuzzy reajustado, 2ª rodada / PID completo incremental, 2ª rodada | 0.966 (0.963 a 0.969) | 745 |
| Rede completa, clone + reforço, 2ª rodada / Fuzzy do estudo anterior | 0.940 (0.936 a 0.944) | 796 |
| Rede completa, clone + reforço, 2ª rodada / PID completo do estudo do fuzzy | 0.920 (0.917 a 0.923) | 950 |
| Rede completa, clone + reforço, 2ª rodada / Rede completa, clone + reforço | 0.807 (0.801 a 0.812) | 953 |
| Rede, clone + reforço / Rede publicada (clone) | 0.887 (0.881 a 0.893) | 871 |
| Rede, clone + reforço / PID, otimizador | 0.789 (0.782 a 0.795) | 984 |
| Rede, clone + reforço / PID completo, otimizador | 1.059 (1.056 a 1.063) | 105 |
| Rede completa, clone + reforço / Rede completa, só clone | 0.955 (0.953 a 0.958) | 829 |
| Rede completa, clone + reforço / PID completo, otimizador | 1.101 (1.094 a 1.109) | 207 |
| Rede completa, clone + reforço / PID completo do estudo do fuzzy | 1.140 (1.132 a 1.148) | 145 |
| Rede completa, clone + reforço / Fuzzy do estudo anterior | 1.166 (1.158 a 1.174) | 112 |
| Rede, clone + reforço / Rede, reforço do zero | 0.989 (0.985 a 0.993) | 581 |
| Rede completa, clone + reforço / Rede completa, reforço do zero | 1.001 (0.994 a 1.008) | 409 |
| PID completo, reforço / PID completo, otimizador | 1.018 (1.016 a 1.020) | 228 |

### Cada semente contra o PID de mesmas entradas

| Política | Semente | Custo no início | Custo no fim | Razão de IAE no teste | Ganha em (de 1.000) |
|---|---|---|---|---|---|
| Rede, clone + reforço | 1 | 6.91 | 0.901 | 0.789 | 984 |
| Rede, clone + reforço | 2 | 6.91 | 0.903 | 0.792 | 979 |
| Rede, clone + reforço | 3 | 6.91 | 0.957 | 0.830 | 979 |
| Rede, clone + reforço | 4 | 6.91 | 0.950 | 0.817 | 979 |
| Rede, clone + reforço | 5 | 6.91 | 0.941 | 0.814 | 970 |
| Rede, clone + reforço | 6 | 6.91 | 0.929 | 0.812 | 976 |
| Rede, clone + reforço | 7 | 6.91 | 0.910 | 0.808 | 957 |
| Rede, clone + reforço | 8 | 6.91 | 0.966 | 0.836 | 973 |
| Rede, reforço do zero | 1 | 896.78 | 1.561 | 0.826 | 998 |
| Rede, reforço do zero | 2 | 204.38 | 0.895 | 0.774 | 1000 |
| Rede, reforço do zero | 3 | 1176.07 | 0.885 | 0.835 | 887 |
| Rede, reforço do zero | 4 | 188.51 | 0.863 | 0.754 | 1000 |
| Rede, reforço do zero | 5 | 286.41 | 0.877 | 0.768 | 1000 |
| Rede, reforço do zero | 6 | 889.32 | 0.861 | 0.797 | 992 |
| Rede, reforço do zero | 7 | 621.05 | 0.875 | 0.772 | 1000 |
| Rede, reforço do zero | 8 | 567.32 | 0.889 | 0.797 | 991 |
| Rede completa, clone + reforço | 1 | 0.76 | 0.750 | 1.132 | 150 |
| Rede completa, clone + reforço | 2 | 0.75 | 0.728 | 1.067 | 191 |
| Rede completa, clone + reforço | 3 | 0.77 | 0.723 | 1.020 | 436 |
| Rede completa, clone + reforço | 4 | 0.77 | 0.726 | 1.080 | 370 |
| Rede completa, clone + reforço | 5 | 0.75 | 0.690 | 1.101 | 207 |
| Rede completa, clone + reforço | 6 | 0.75 | 0.724 | 0.976 | 633 |
| Rede completa, clone + reforço | 7 | 0.84 | 0.735 | 1.193 | 290 |
| Rede completa, clone + reforço | 8 | 0.75 | 0.710 | 1.034 | 316 |
| Rede completa, reforço do zero | 1 | 246.78 | 0.766 | 1.369 | 5 |
| Rede completa, reforço do zero | 2 | 795.21 | 0.730 | 1.262 | 2 |
| Rede completa, reforço do zero | 3 | 673.41 | 0.718 | 1.100 | 46 |
| Rede completa, reforço do zero | 4 | 218.13 | 0.741 | 1.163 | 2 |
| Rede completa, reforço do zero | 5 | 918.15 | 0.750 | 1.083 | 86 |
| Rede completa, reforço do zero | 6 | 522.29 | 0.772 | 1.188 | 2 |
| Rede completa, reforço do zero | 7 | 104.87 | 0.732 | 1.096 | 59 |
| Rede completa, reforço do zero | 8 | 894.27 | 0.811 | 1.352 | 0 |
| PID, reforço | 1 | nan | 1.131 | 1.006 | 104 |
| PID, reforço | 2 | nan | 1.130 | 1.007 | 135 |
| PID, reforço | 3 | nan | 1.133 | 1.011 | 108 |
| PID completo, reforço | 1 | nan | 0.752 | 1.018 | 228 |
| PID completo, reforço | 2 | nan | 0.755 | 1.023 | 213 |
| PID completo, reforço | 3 | nan | 0.755 | 1.022 | 235 |
| Rede, clone + reforço, 2ª rodada | 1 | 4.06 | 0.879 | 0.772 | 983 |
| Rede, clone + reforço, 2ª rodada | 2 | 4.06 | 0.901 | 0.777 | 982 |
| Rede, clone + reforço, 2ª rodada | 3 | 4.06 | 0.887 | 0.778 | 988 |
| Rede, reforço do zero, 2ª rodada | 1 | 461.28 | 0.879 | 0.767 | 1000 |
| Rede, reforço do zero, 2ª rodada | 2 | 114.61 | 0.871 | 0.760 | 1000 |
| Rede, reforço do zero, 2ª rodada | 3 | 611.06 | 0.843 | 0.745 | 1000 |
| Rede completa, clone + reforço, 2ª rodada | 1 | 0.80 | 0.732 | 0.882 | 986 |
| Rede completa, clone + reforço, 2ª rodada | 2 | 0.81 | 0.745 | 0.903 | 989 |
| Rede completa, clone + reforço, 2ª rodada | 3 | 0.80 | 0.752 | 0.908 | 981 |
| Rede completa, reforço do zero, 2ª rodada | 1 | 123.14 | 0.789 | 0.971 | 797 |
| Rede completa, reforço do zero, 2ª rodada | 2 | 398.74 | 0.807 | 0.992 | 560 |
| Rede completa, reforço do zero, 2ª rodada | 3 | 349.38 | 0.725 | 0.886 | 992 |
| Rede completa, clone + reforço, 3ª rodada | 1 | 0.80 | 0.761 | 0.944 | 994 |
| Rede completa, clone + reforço, 3ª rodada | 2 | 1.12 | 0.758 | 0.948 | 928 |
| Rede completa, clone + reforço, 3ª rodada | 3 | 2.80 | 0.764 | 0.936 | 977 |
| Rede completa, reforço do zero, 3ª rodada | 1 | 136.87 | 0.908 | 1.192 | 0 |
| Rede completa, reforço do zero, 3ª rodada | 2 | 508.70 | 0.800 | 0.999 | 546 |
| Rede completa, reforço do zero, 3ª rodada | 3 | 458.87 | 0.740 | 0.923 | 973 |

### Erro por trecho, PID completo incremental da 2ª rodada = 1 (peso de cada trecho: 43%, 29%, 22%, 7%)

| Controlador | Partida | Subidas | Descidas | Mudanças de carga |
|---|---|---|---|---|
| PID completo incremental, 2ª rodada | 1.00 | 1.00 | 1.00 | 1.00 |
| PID completo, otimizador, 2ª rodada | 1.03 | 1.03 | 1.05 | 0.99 |
| Rede completa, clone + reforço | 0.97 | 0.95 | 1.64 | 1.79 |
| Rede, clone + reforço, 2ª rodada | 1.10 | 0.98 | 0.97 | 1.45 |
| Rede completa, clone + reforço, 2ª rodada | 0.94 | 0.92 | 0.83 | 1.00 |
| Rede completa, clone + reforço, 3ª rodada | 0.96 | 1.00 | 0.98 | 0.98 |
| Rede completa, reforço do zero, 3ª rodada | 0.94 | 0.95 | 0.97 | 0.98 |
| Fuzzy reajustado, 2ª rodada | 0.93 | 0.98 | 1.01 | 0.99 |

### Quanto passa do alvo depois da partida, em % da velocidade máxima

| Controlador | Subidas, média / 95 % / máx. | Descidas, média / 95 % / máx. |
|---|---|---|
| PID publicado | 0.5 / 2.4 / 7.1 | 0.6 / 2.6 / 8.0 |
| PID completo incremental, 2ª rodada | 0.2 / 0.8 / 2.4 | 0.4 / 1.4 / 5.7 |
| PID completo, otimizador, 2ª rodada | 0.2 / 0.7 / 2.3 | 0.3 / 1.1 / 4.4 |
| Rede, clone + reforço, 2ª rodada | 1.0 / 3.9 / 10.5 | 4.9 / 12.9 / 19.6 |
| Rede completa, clone + reforço, 2ª rodada | 0.9 / 2.7 / 5.5 | 2.0 / 6.3 / 12.6 |
| Rede completa, clone + reforço, 3ª rodada | 0.1 / 0.6 / 2.8 | 0.2 / 0.7 / 3.8 |
| Rede completa, reforço do zero, 3ª rodada | 0.2 / 1.1 / 4.6 | 0.2 / 0.8 / 2.7 |
| Fuzzy reajustado, 2ª rodada | 0.2 / 0.7 / 2.4 | 1.8 / 13.1 / 17.5 |

### Ganhos locais da rede completa da 3ª rodada, em regime

| Ponto | Na referência | Kp | Ki | Kd |
|---|---|---|---|---|
| 0.3 | 23.3 | 36.7 | 64.9 | 4.0 |
| 0.67 | 23.3 | 36.7 | 64.5 | 4.0 |
| 0.9 | 23.3 | 36.7 | 64.5 | 4.0 |
| PID completo | 18.2 | 39.3 | 84.7 | 4.1 |

### Iterações até igualar o PID ótimo de mesmas entradas

| Política | Custo do PID | Por semente |
|---|---|---|
| Rede, clone + reforço | 1.121 | 20 10 20 10 10 20 20 10 |
| Rede, reforço do zero | 1.121 | nunca 210 130 160 120 190 140 140 |
| Rede completa, clone + reforço | 0.746 | nunca 450 260 370 180 260 400 170 |
| Rede completa, reforço do zero | 0.746 | nunca 460 380 500 nunca nunca 460 nunca |
| Rede, clone + reforço, 2ª rodada | 1.120 | 10 10 10 |
| Rede, reforço do zero, 2ª rodada | 1.120 | 210 200 130 |
| Rede completa, clone + reforço, 2ª rodada | 0.798 | 40 30 10 |
| Rede completa, reforço do zero, 2ª rodada | 0.798 | 410 nunca 330 |
| Rede completa, clone + reforço, 3ª rodada | 0.798 | 60 150 160 |
| Rede completa, reforço do zero, 3ª rodada | 0.798 | nunca nunca 410 |

### Fora da faixa do treino: IAE em relação ao PID publicado e erro no último segundo

| Controlador | giro ao contrário (−60 %) | carga de 16 % (treino até 8 %), a 50 % | referência de 4 % (treino a partir de 10 %) |
|---|---|---|---|
| PID publicado | 1.00 / 0.1 % | 1.00 / 0.2 % | 1.00 / 2.1 % |
| Rede publicada (clone) | 2.97 / 59.2 % | 1.00 / 0.2 % | 1.00 / 2.0 % |
| PID, otimizador | 1.15 / 0.7 % | 1.19 / 0.2 % | 1.10 / 1.9 % |
| PID, reforço | 1.14 / 0.7 % | 1.21 / 0.2 % | 1.11 / 1.9 % |
| Rede, clone + reforço | 2.30 / 38.4 % | 0.64 / 0.2 % | 3.29 / 3.0 % |
| Rede, reforço do zero | 1.01 / 1.4 % | 0.59 / 0.3 % | 2.14 / 2.1 % |
| PID completo, otimizador | 0.98 / 0.2 % | 0.54 / 0.3 % | 1.01 / 3.4 % |
| PID completo, reforço | 1.05 / 0.2 % | 0.51 / 0.3 % | 0.95 / 3.2 % |
| Rede completa, só clone | 1.12 / 0.2 % | 0.54 / 0.3 % | 1.01 / 3.4 % |
| Rede completa, clone + reforço | 1.09 / 0.4 % | 0.49 / 0.3 % | 1.17 / 3.7 % |
| Rede completa, reforço do zero | 1.29 / 0.9 % | 0.53 / 0.3 % | 0.95 / 3.1 % |
| PID, otimizador, 2ª rodada | 1.15 / 0.7 % | 1.19 / 0.2 % | 1.10 / 1.9 % |
| Rede, clone + reforço, 2ª rodada | 1.74 / 19.6 % | 0.65 / 0.3 % | 3.45 / 3.2 % |
| Rede, reforço do zero, 2ª rodada | 1.17 / 0.7 % | 0.64 / 0.3 % | 2.92 / 3.2 % |
| PID completo, otimizador, 2ª rodada | 0.95 / 0.2 % | 0.56 / 0.3 % | 1.03 / 3.4 % |
| Rede completa, só clone, 2ª rodada | 0.95 / 0.2 % | 0.56 / 0.3 % | 1.03 / 3.4 % |
| Rede completa, clone + reforço, 2ª rodada | 1.07 / 0.2 % | 0.53 / 0.3 % | 1.54 / 3.3 % |
| Rede completa, reforço do zero, 2ª rodada | 1.07 / 1.4 % | 0.51 / 0.3 % | 1.35 / 3.2 % |
| Rede completa, clone + reforço, 3ª rodada | 1.23 / 0.7 % | 0.52 / 0.3 % | 1.00 / 3.2 % |
| Rede completa, reforço do zero, 3ª rodada | 1.29 / 2.5 % | 0.52 / 0.3 % | 0.85 / 2.8 % |
| PID completo do estudo do fuzzy | 0.94 / 0.2 % | 0.54 / 0.3 % | 1.02 / 3.6 % |
| Fuzzy do estudo anterior | 0.87 / 0.2 % | 0.50 / 0.3 % | 0.99 / 3.4 % |
| PID completo incremental, 2ª rodada | 0.92 / 0.2 % | 0.57 / 0.3 % | 1.04 / 3.6 % |
| Fuzzy reajustado, 2ª rodada | 0.87 / 0.2 % | 0.56 / 0.3 % | 1.06 / 3.5 % |

### Ms local, pior de três referências

| Controlador | Ms |
|---|---|
| PID publicado | 1.18 |
| Rede publicada (clone) | 1.18 |
| PID, otimizador | 1.16 |
| PID, reforço | 1.16 |
| Rede, clone + reforço | 1.51 |
| Rede, reforço do zero | 1.48 |
| PID completo, otimizador | 1.47 |
| PID completo, reforço | 1.42 |
| Rede completa, só clone | 1.47 |
| Rede completa, clone + reforço | 1.42 |
| Rede completa, reforço do zero | 1.47 |
| PID, otimizador, 2ª rodada | 1.16 |
| Rede, clone + reforço, 2ª rodada | 1.53 |
| Rede, reforço do zero, 2ª rodada | 1.54 |
| PID completo, otimizador, 2ª rodada | 1.47 |
| Rede completa, só clone, 2ª rodada | 1.47 |
| Rede completa, clone + reforço, 2ª rodada | 1.49 |
| Rede completa, reforço do zero, 2ª rodada | 1.43 |
| Rede completa, clone + reforço, 3ª rodada | 1.43 |
| Rede completa, reforço do zero, 3ª rodada | 1.43 |
