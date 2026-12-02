# H1: SOR en (r, z) sin conductores

**Objetivo:** validar el solver en cilíndricas, sobre todo el tratamiento del eje, antes de agregar los tubos en H2.

**Listo cuando:**
- El test A converge con orden 2 y reproduce los valores de control.
- El test B muestra los dos comportamientos descritos.
- El $\omega$ óptimo medido coincide con el teórico.

---

## 1. En papel, antes de programar

1. **Ecuación interior.** Discretizar $\frac1r\partial_r(r\,\partial_r\phi) + \partial_z^2\phi = 0$ con diferencias centrales y paso $h$, y despejar $\phi_{i,j}$. Resultado esperado en PLAN.md §1.1.
2. **Ecuación del eje.**
   - Usar la simetría $\phi(-h, z) = \phi(h, z)$ y la regla de L'Hôpital: $\frac1r\partial_r\phi \to \partial_r^2\phi$ cuando $r \to 0$.
   - Resultado esperado: $\phi_{0,j} = (4\phi_{1,j} + \phi_{0,j+1} + \phi_{0,j-1})/6$.
3. **$\omega$ óptimo teórico** (la extensión a cilíndricas de lo visto para el cuadrado):
   - El radio espectral de Jacobi es $\rho_J \approx 1 - h^2\lambda_1/4$, donde $\lambda_1 = (j_{01}/R_3)^2 + (\pi/L)^2$ es el menor autovalor de $-\nabla^2$ en el cilindro.
   - $j_{01} \approx 2.4048$ es el primer cero de $J_0$.
   - Con eso, $\omega_\text{opt} = 2/\big(1 + \sqrt{1-\rho_J^2}\big)$.

## 2. Implementación

**Parámetros.**
- $R_3 = 2$ y $L = 6$.
- Usar $z \in [0, L]$; el centro del futuro condensador queda en $z = L/2$, con los tubos entre $z = 1$ y $z = 5$.
- Probar $h \in \{0.1,\ 0.05,\ 0.025,\ 0.0125\}$. Todos esos pasos dejan sobre nodos los valores que se necesitan en H2 ($R_1 = 0.4$, $R_2 = 1$ y las puntas de los tubos).

**Arreglos.**
- Usar `phi` de forma `(Nr+1, Nz+1)`, donde el índice `i` corresponde a $r = ih$ y `j` a $z = jh$.
- Usar además una máscara booleana `fijo`, con los nodos de pared y tapas. En H2 solo hay que marcar los nodos de los tubos, sin tocar el bucle.

**Coeficientes.** Precalcular $a_\pm = (1 \pm h/2r_i)/4$ por fila. Ojo con `i = 1`: ahí $a_- = 1/8$ y $a_+ = 3/8$.

**Barrido.**
- Un bucle lexicográfico en Python puro es lento: con $h = 0.0125$ son unas $8\times10^7$ actualizaciones.
- Conviene escribir primero la versión simple, que se defiende más fácil, y después acelerarla con `numba`.
- Usar el venv `~/Documentos/códigos/.venv`, que ya tiene numpy 2.4.6, scipy, matplotlib, ipykernel y `numba` 0.68.1. El Python del sistema no acepta `pip install` (PEP 668).
- La versión rojo-negro vectorizada queda para la Parte III. Su $\omega_\text{opt}$ es el mismo que el del barrido lexicográfico.

**Criterio de parada.**
- Usar el residuo relativo: $\max\lvert\phi_{GS} - \phi\rvert / \max\lvert\phi\rvert$ sobre los nodos libres.
- La tolerancia debe quedar varios órdenes por debajo del error de discretización, que en la malla más fina es $\approx 10^{-6}$. Con `tol = 1e-11` alcanza.
- Si no, el estudio de convergencia mide error de iteración y no de discretización. Es el mismo dilema truncamiento/redondeo de la clase 2.

## 3. Tests

### Test A: un solo modo (frontera suave)

- **Condiciones:** pared en $r = R_3$ con $\phi = \sin(\pi z/L)$; tapas a 0.
- **Solución exacta:** $\phi = \dfrac{I_0(\pi r/L)}{I_0(\pi R_3/L)}\,\sin(\pi z/L)$.
- **Qué medir:** el error máximo en función de $h$, en un gráfico log-log con una recta de pendiente 2 como referencia.

### Test B: pared constante (serie de Bessel de PLAN.md §1.1)

- **Condiciones:** la pared está a 1 y las tapas a 0, así que el borde es discontinuo en las esquinas.
- **Qué se espera ver:**
  - El error máximo global **no baja** con $h$; se queda en las esquinas.
  - Lejos de las esquinas, por ejemplo en $r \le 0.8R_3$ y $0.1L \le z \le 0.9L$, sí baja con orden 2.
- **Overflow (clase 1):** $I_0(x)$ desborda a `inf` para $x \gtrsim 713$, es decir desde $n \approx 681$ con estos parámetros. Usar la versión escalada:

  $$\frac{I_0(x)}{I_0(X)} = \frac{\texttt{i0e}(x)}{\texttt{i0e}(X)}\,e^{x-X}$$

  con `scipy.special.i0e`.
- **Convergencia de la serie:** cerca de la pared converge lento (fenómeno de Gibbs). Usar unos 2000 términos impares, o comparar solo lejos de $r = R_3$.

### Test C: el eje "ingenuo"

- Reemplazar la ecuación del eje por $\phi_{0,j} = \phi_{1,j}$ y repetir el test A.
- Sigue convergiendo con orden ≈ 1.8, pero el error es **15 a 20 veces mayor** y se concentra en el eje.
- Sirve para justificar en la defensa por qué la ecuación del eje importa.

## 4. Estudios

- **Iteraciones en función de $\omega$** (con `tol = 1e-8`) para $h = 0.1$ y $0.05$. El mínimo debe caer en el $\omega_\text{opt}$ teórico.
- **Gauss–Seidel contra SOR:** al reducir $h$ a la mitad, las iteraciones de Gauss–Seidel ($\omega = 1$) se multiplican por ~3.6 (escalan como $h^{-2}$) y las de SOR óptimo por ~1.9 (escalan como $h^{-1}$).
- **Mapa de $\phi(r, z)$:** reflejarlo a $r < 0$ para mostrar el corte completo del cilindro.

## 5. Valores de control

Salen de una implementación de referencia aparte (SOR rojo-negro en NumPy). Las iteraciones dependen del orden del barrido y de cómo se mide el residuo, así que tómalas como orden de magnitud. Los errores y los valores de $\phi$, en cambio, no dependen del orden del barrido: deberían coincidir en 3 o 4 cifras si convergiste bien.

**Test A** (`tol = 1e-11`). Valor exacto: $\phi(0, L/2) = 1/I_0(\pi/3) = 0.7730793$.

| $h$ | $\omega_\text{opt}$ teórico | iteraciones | error máx. | orden | $\phi(0, L/2)$ |
|---|---|---|---|---|---|
| 0.1 | 1.8304 | ~150 | 9.06e-5 | – | 0.773170 |
| 0.05 | 1.9114 | ~290 | 2.27e-5 | 2.00 | 0.773102 |
| 0.025 | 1.9547 | ~570 | 5.67e-6 | 2.00 | 0.773085 |
| 0.0125 | 1.9771 | ~1090 | 1.42e-6 | 2.00 | 0.773081 |

**Test B.** Valor exacto: $\phi(0, L/2) = 0.913687$.

| $h$ | error máx. global | error lejos de las esquinas | $\phi(0, L/2)$ |
|---|---|---|---|
| 0.1 | 7.6e-3 | 7.45e-4 | 0.913433 |
| 0.05 | 7.4e-3 | 1.96e-4 | 0.913624 |
| 0.025 | 7.3e-3 | 4.94e-5 | 0.913672 |

**Test C** (eje ingenuo), error máximo:

| $h$ | 0.1 | 0.05 | 0.025 | 0.0125 |
|---|---|---|---|---|
| error máx. | 1.34e-3 | 3.82e-4 | 1.07e-4 | 2.96e-5 |

**Barrido de $\omega$** (test A, `tol = 1e-8`), iteraciones según $\omega$:

| $h$ | $\omega = 1$ (GS) | 1.5 | 1.7 | 1.8 | $\omega_\text{opt}$ |
|---|---|---|---|---|---|
| 0.1 | 1630 | 560 | 300 | 170 | 110 (en 1.83) |
| 0.05 | 5860 | 2050 | 1120 | 710 | 210 (en 1.911) |
