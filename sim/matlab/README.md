# Contraste en MATLAB

`contraste_antena.m` es un solo archivo. Se sube a MATLAB Online y se ejecuta. Necesita Antenna Toolbox solo para la parte B.

- **Parte A** (MATLAB básico): repite el álgebra de los 4096 estados con los datos de openEMS.
- **Parte B** (Antenna Toolbox): calcula las siete varillas por separado y las compara con NEC-2.

Al final imprime cada comparación con OK o REVISAR. **No se ha ejecutado en MATLAB**: aquí no hay licencia. La parte A se comprobó con una copia en Python. Que coincida apoya los cálculos, pero no reemplaza la medición: la parte A usa los mismos datos de partida.

`genera_m.py` lo crea a partir de `plantilla.m`.
