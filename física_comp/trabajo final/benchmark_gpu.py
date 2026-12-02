"""Comparación CPU/GPU del SOR rojo-negro del trabajo final (H9).

Resuelve el condensador cilíndrico (tubos a -1/2 y +1/2, recinto a 0) en mallas cada vez
más finas y mide el tiempo por actualización de nodo con:
  - NumPy rojo-negro (CPU), float64 y float32
  - numba lexicográfico (CPU), si numba está instalado
  - CuPy rojo-negro (GPU), float64 y float32, si cupy está instalado
Además resuelve una malla hasta converger en cada dispositivo y compara la carga Q1
con la del notebook.

Uso:
    python benchmark_gpu.py                      # todo, 200 iteraciones por medición
    python benchmark_gpu.py --iter 50 --hmin 0.00625
El resultado queda en resultados_<equipo>.json, para cargarlo en el notebook.
"""
import argparse
import json
import platform
import socket
import time

import numpy as np

try:
    import cupy as cp
except ImportError:
    cp = None
try:
    from numba import njit
except ImportError:
    njit = None

R1, R2, R3, H, L = 0.4, 1.0, 2.0, 4.0, 6.0
LAM_TUBOS = 9.36            # lambda efectivo medido en H2
Q1_NOTEBOOK = {0.00625: -29.85879}   # -C_ef de H2 con h = 0.00625 (numba, tol = 1e-11)


def omega_young(h, lam1=LAM_TUBOS):
    rho_J = 1 - h**2*lam1/4
    return 2/(1 + np.sqrt(1 - rho_J**2))


def indice(x, h):
    k = round(x/h)
    if not np.isclose(k*h, x):
        raise ValueError(f'{x} no cae sobre un nodo con h = {h}')
    return k


def recinto_con_tubos(h, tipo=np.float64):
    """phi inicial, máscara de nodos fijos e índices de los tubos (como en H2)."""
    Nr, Nz = indice(R3, h), indice(L, h)
    phi = np.zeros((Nr + 1, Nz + 1), dtype=tipo)
    fijo = np.zeros(phi.shape, dtype=bool)
    fijo[-1, :] = True
    fijo[:, 0] = True
    fijo[:, -1] = True
    ix = dict(i1=indice(R1, h), i2=indice(R2, h), ja=indice((L - H)/2, h), jb=indice((L + H)/2, h))
    for i, valor in ((ix['i1'], -0.5), (ix['i2'], 0.5)):
        phi[i, ix['ja']:ix['jb'] + 1] = valor
        fijo[i, ix['ja']:ix['jb'] + 1] = True
    return phi, fijo, ix


def sor_rojo_negro(phi, fijo, omega, tol, max_iter, xp=np, cada=25):
    """SOR rojo-negro vectorizado (igual que en H9).

    El residuo se mide cada `cada` iteraciones: en GPU, cada lectura del residuo sincroniza.
    """
    nr, nz = phi.shape
    tipo = phi.dtype
    i = xp.arange(nr)
    a_mas = xp.zeros((nr, 1), dtype=tipo)
    a_menos = xp.zeros((nr, 1), dtype=tipo)
    a_mas[1:, 0] = (1 + 0.5/i[1:])/4
    a_menos[1:, 0] = (1 - 0.5/i[1:])/4
    I, J = xp.meshgrid(i, xp.arange(nz), indexing='ij')
    mascaras = [((~fijo) & ((I + J) % 2 == c)).astype(tipo) for c in (0, 1)]
    escala = float(xp.abs(phi).max())
    omega = tipo.type(omega)
    gs = phi.copy()
    residuo = np.inf
    it = 0
    for it in range(1, max_iter + 1):
        medir = it % cada == 0
        max_corr = 0.0
        for m in mascaras:
            gs[1:-1, 1:-1] = (a_mas[1:-1]*phi[2:, 1:-1] + a_menos[1:-1]*phi[:-2, 1:-1]
                              + 0.25*(phi[1:-1, 2:] + phi[1:-1, :-2]))
            gs[0, 1:-1] = (4*phi[1, 1:-1] + phi[0, 2:] + phi[0, :-2])/6
            corr = (gs - phi)*m
            phi += omega*corr
            if medir:
                max_corr = max(max_corr, float(xp.abs(corr).max()))
        if medir:
            residuo = max_corr/escala
            if residuo < tol:
                break
    return it, residuo


if njit is not None:
    @njit
    def sor_rz(phi, fijo, omega, n_iter):
        """SOR lexicográfico de H1 (sin criterio de parada: n_iter fijo)."""
        nr, nz = phi.shape
        a_mas = np.zeros(nr)
        a_menos = np.zeros(nr)
        for i in range(1, nr):
            a_mas[i] = (1.0 + 0.5/i)/4.0
            a_menos[i] = (1.0 - 0.5/i)/4.0
        for _ in range(n_iter):
            for i in range(nr):
                for j in range(nz):
                    if fijo[i, j]:
                        continue
                    if i == 0:
                        g = (4.0*phi[1, j] + phi[0, j + 1] + phi[0, j - 1])/6.0
                    else:
                        g = a_mas[i]*phi[i + 1, j] + a_menos[i]*phi[i - 1, j] + 0.25*(phi[i, j + 1] + phi[i, j - 1])
                    phi[i, j] += omega*(g - phi[i, j])


def carga_interior(phi, h, ix):
    """Q1 por Gauss con caras a mitad de celda (como en H2), eps0 = 1."""
    i1, i2, ja, jb = ix['i1'], ix['i2'], ix['ja'], ix['jb']
    i_out, j_lo, j_hi = (i1 + i2)//2, ja - 1, jb + 1
    r = np.arange(phi.shape[0])*h
    area_z = 2*np.pi*r*h
    area_z[0] = np.pi*h**2/4
    filas, celdas = slice(j_lo, j_hi + 1), slice(0, i_out + 1)
    flujo = -2*np.pi*(r[i_out] + h/2)*np.sum(phi[i_out + 1, filas] - phi[i_out, filas])
    flujo -= np.sum((phi[celdas, j_hi + 1] - phi[celdas, j_hi])*area_z[celdas])/h
    flujo += np.sum((phi[celdas, j_lo] - phi[celdas, j_lo - 1])*area_z[celdas])/h
    return float(flujo)


def sincronizar(xp):
    if xp is not np:
        xp.cuda.Stream.null.synchronize()


def medir_numpy_cupy(h, tipo, xp, n_iter):
    """ns por actualización con n_iter iteraciones fijas (tras 5 de calentamiento)."""
    phi, fijo, _ = recinto_con_tubos(h, tipo)
    n_libres = int((~fijo).sum())
    phi, fijo = xp.asarray(phi), xp.asarray(fijo)
    sor_rojo_negro(phi, fijo, omega_young(h), 0.0, 5, xp=xp, cada=10**9)     # calentamiento
    sincronizar(xp)
    t0 = time.perf_counter()
    sor_rojo_negro(phi, fijo, omega_young(h), 0.0, n_iter, xp=xp, cada=10**9)
    sincronizar(xp)
    return (time.perf_counter() - t0)/(n_iter*n_libres)*1e9, n_libres


def medir_numba(h, n_iter):
    phi, fijo, _ = recinto_con_tubos(h)
    n_libres = int((~fijo).sum())
    sor_rz(phi, fijo, omega_young(h), 1)                                    # compila
    t0 = time.perf_counter()
    sor_rz(phi, fijo, omega_young(h), n_iter)
    return (time.perf_counter() - t0)/(n_iter*n_libres)*1e9, n_libres


def info_equipo():
    info = {'nombre': socket.gethostname(), 'cpu': platform.processor() or platform.machine(),
            'python': platform.python_version(), 'numpy': np.__version__,
            'numba': None, 'cupy': None, 'gpu': None}
    try:
        with open('/proc/cpuinfo') as f:
            info['cpu'] = next(l.split(':', 1)[1].strip() for l in f if l.startswith('model name'))
    except (OSError, StopIteration):
        pass
    if platform.system() == 'Windows':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as k:
                info['cpu'] = winreg.QueryValueEx(k, 'ProcessorNameString')[0].strip()
        except OSError:
            pass
    if njit is not None:
        import numba
        info['numba'] = numba.__version__
    if cp is not None:
        info['cupy'] = cp.__version__
        props = cp.cuda.runtime.getDeviceProperties(0)
        info['gpu'] = props['name'].decode() if isinstance(props['name'], bytes) else props['name']
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--iter', type=int, default=200, help='iteraciones por medición de tiempo')
    parser.add_argument('--hmin', type=float, default=0.0015625, help='paso de malla más fino')
    parser.add_argument('--salida', default=None, help='archivo JSON de salida')
    args = parser.parse_args()

    equipo = info_equipo()
    print(f"equipo: {equipo['nombre']} | CPU: {equipo['cpu']} | GPU: {equipo['gpu'] or 'no disponible'}")
    pasos = [h for h in (0.0125, 0.00625, 0.003125, 0.0015625) if h >= args.hmin - 1e-12]

    metodos = [('NumPy rojo-negro', 'cpu', np.float64), ('NumPy rojo-negro', 'cpu', np.float32)]
    if cp is not None:
        metodos += [('CuPy rojo-negro', 'gpu', np.float64), ('CuPy rojo-negro', 'gpu', np.float32)]
    tiempos = []
    print(f"\n{'método':>18} {'tipo':>8} {'h':>10} {'nodos':>9} {'ns/actualización':>17}")
    for h in pasos:
        if njit is not None:
            ns, n = medir_numba(h, args.iter)
            tiempos.append(dict(metodo='numba lexicográfico', dispositivo='cpu', tipo='float64', h=h, nodos=n, ns=ns))
            print(f"{'numba lexicográfico':>18} {'float64':>8} {h:10.7f} {n:9d} {ns:17.2f}")
        for nombre, disp, tipo in metodos:
            ns, n = medir_numpy_cupy(h, tipo, cp if disp == 'gpu' else np, args.iter)
            tiempos.append(dict(metodo=nombre, dispositivo=disp, tipo=np.dtype(tipo).name, h=h, nodos=n, ns=ns))
            print(f'{nombre:>18} {np.dtype(tipo).name:>8} {h:10.7f} {n:9d} {ns:17.2f}')

    # una malla resuelta hasta converger: la carga debe coincidir con la del notebook
    h = 0.00625
    convergencia = []
    print(f"\nconvergencia con h = {h} (Q1 del notebook: {Q1_NOTEBOOK[h]})")
    for disp, xp in (('cpu', np),) + ((('gpu', cp),) if cp is not None else ()):
        phi, fijo, ix = recinto_con_tubos(h)
        phi, fijo = xp.asarray(phi), xp.asarray(fijo)
        sincronizar(xp)
        t0 = time.perf_counter()
        n_it, residuo = sor_rojo_negro(phi, fijo, omega_young(h), 1e-10, 100_000, xp=xp)
        sincronizar(xp)
        t = time.perf_counter() - t0
        phi_np = phi if xp is np else cp.asnumpy(phi)
        Q1 = carga_interior(phi_np, h, ix)
        convergencia.append(dict(dispositivo=disp, h=h, iteraciones=n_it, residuo=residuo, segundos=t, Q1=Q1))
        print(f'  {disp}: {n_it} iteraciones, {t:.2f} s, residuo {residuo:.1e}, Q1 = {Q1:.5f}')

    salida = args.salida or f"resultados_{equipo['nombre']}.json"
    with open(salida, 'w', encoding='utf-8') as f:
        json.dump(dict(equipo=equipo, iteraciones_por_medicion=args.iter, tiempos=tiempos,
                       convergencia=convergencia), f, indent=2, ensure_ascii=False)
    print(f'\nresultados guardados en {salida}')


if __name__ == '__main__':
    main()
