"""Las seis varillas del anillo son iguales: el puerto 2 simulado debe coincidir con el puerto 1 girado 60 grados.  python simetria.py a1 a2"""
import sys
import numpy as np


def simetria(a1, a2):
    a, b = np.load(a1)['s_col'], np.load(a2)['s_col']
    return max(float(abs(b[f] - np.r_[a[f][0], [a[f][1 + (j - 1) % 6] for j in range(6)]]).max()) for f in range(len(a)))


if __name__ == '__main__':
    print('diferencia maxima entre varillas %.3f' % simetria(*sys.argv[1:3]))
