# Testes sugeridos nos comentários do post

Simulação no modelo didático CTMS, com os ganhos e pesos de `results/ctms` (sintonia não muda).

    python simulations/comentarios/testes_comentarios.py

Saídas em `results/comentarios/` (`resultados.md` e `disturbios.png`).

1. Derivativa sob ruído. O otimizador já tinha levado o Kd a ~3e-5, então o PID sintonizado se comporta como PI. Rodar com Kd = 0 dá o mesmo resultado.
2. Distúrbio com espectro rico. Torque de carga em PRBS e em soma de senoides (0,2 a 5 Hz), mesma amplitude do degrau. A rede, treinada só com degrau, continua colada no PID (diferença abaixo de 0,1 %), porque recebe os mesmos estados do PID. O Fuzzy PI tem desvio RMS 10 a 20 % maior e mexe a tensão cerca de 50 % a mais.
3. Bancada mais dura. Ruído 4x, medição quantizada em 2 % da referência e 1 amostra de atraso. O desvio máximo do Fuzzy dobra em relação ao PID.

Continua sendo simulação. A comparação definitiva é na bancada ou em HIL.
