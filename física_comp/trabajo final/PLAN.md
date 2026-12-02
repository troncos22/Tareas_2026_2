# Trabajo final: condensador cilíndrico en recinto a potencial cero

Plan de trabajo. Alcance elegido:

- **Parte I**: electrostática.
- **Parte II, rama B**: partículas cargadas.
- **Parte III**: rendimiento.

Lo marcado *(opcional)* se hace solo si sobra tiempo.

---

## 0. Convenciones

**Geometría.**
- Dos tubos delgados de radios $R_1 < R_2$ y altura $H$, centrados en el recinto. Con la malla en $z \in [0, L]$, el centro queda en $z = L/2$.
- Recinto de radio $R_3$ y altura $L > H$; la pared y las tapas están a 0 V.
- El tubo interior está a $-V$ y el exterior a $+V$, con $\Delta V = 2V$.
- Ejemplo de valores base, en unidades de $R_2$: $R_1 = 0.4$, $R_3 = 2$, $H = 4$, $L = 6$.

**Malla.**
- Usar un paso único $h$ en $r$ y en $z$.
- Elegir $h$ de modo que $R_1$, $R_2$ y $\pm H/2$ caigan sobre nodos. Por ejemplo, $h = 0.02$ sirve, y también $h/2$ y $h/4$, lo que permite hacer Richardson.

**Unidades adimensionales** (como la "convención de unidades" de la clase 14):

| Magnitud | Escala |
|---|---|
| Longitud | $R_2$ |
| Potencial | $\Delta V$ |
| Tiempo | $t_0 = R_2/\sqrt{\lvert q\rvert\Delta V/m}$ |
| Campo magnético | $B_0 = \sqrt{m\Delta V/\lvert q\rvert}\,/R_2$ |

Con estas escalas, la ecuación de movimiento queda $d\tilde{\mathbf v}/d\tilde t = s\,(\tilde{\mathbf E} + \tilde{\mathbf v}\times\tilde{\mathbf B})$, con $s = \operatorname{signo}(q)$. La masa y la carga desaparecen de las ecuaciones.

---

## 1. Parte I: electrostática

### 1.1 Solver SOR en (r, z) (extiende la Tarea 03)

**Discretización en nodos interiores ($r_i = ih$, $i \ge 1$):**

$$\phi_{i,j} = \tfrac14\Big[(1+\tfrac{h}{2r_i})\,\phi_{i+1,j} + (1-\tfrac{h}{2r_i})\,\phi_{i-1,j} + \phi_{i,j+1} + \phi_{i,j-1}\Big]$$

**Sobre el eje ($r = 0$):** por simetría, $\nabla^2\phi \to 2\,\partial_r^2\phi + \partial_z^2\phi$, lo que da

$$\phi_{0,j} = \tfrac16\big[4\phi_{1,j} + \phi_{0,j+1} + \phi_{0,j-1}\big]$$

Hay que deducir ambas expresiones a mano; esa deducción es material de la defensa.

**Algoritmo.**
- SOR: $\phi \leftarrow (1-\omega)\,\phi + \omega\,\phi_{GS}$.
- Los nodos de los tubos ($r = R_1$ o $R_2$, con $\lvert z\rvert \le H/2$) y los de las paredes quedan fijos.
- Criterio de parada: residuo relativo bajo una tolerancia.

**Test 1, sin conductores** (pone a prueba el tratamiento del eje). Usar el recinto vacío, con la pared lateral a $V_0$ y las tapas a 0, con $z \in [0, L]$:

$$\phi = \sum_{n\ \text{impar}} \frac{4V_0}{n\pi}\,\frac{I_0(n\pi r/L)}{I_0(n\pi R_3/L)}\,\sin\frac{n\pi z}{L}$$

**Test 2, con conductores.** En la zona central ($\lvert z\rvert \ll H/2$), entre los tubos, la solución debe parecerse a la del coaxial infinito, $\phi = -V + 2V\,\ln(r/R_1)/\ln(R_2/R_1)$.

**Estudios.**
- Iteraciones en función de $\omega$ para varios N; encontrar el $\omega$ óptimo.
- Convergencia en $h$ (con $h$, $h/2$, $h/4$) y extrapolación de Richardson para $C$. Medir el orden observado y explicar por qué es menor que 2: las puntas de los tubos son singulares.

### 1.2 Segundo método: caminata aleatoria sesgada (extiende la Tarea 04)

**Probabilidades.** Se leen directamente de la discretización anterior:
- Fuera del eje: $p_{r\pm} = (1 \pm h/2r)/4$ y $p_{z\pm} = 1/4$.
- Sobre el eje: $p_{r+} = 2/3$ y $p_{z\pm} = 1/6$.

La deriva radial hacia afuera es la proyección de una caminata 3D isótropa.

**Procedimiento.**
- El caminante se absorbe al llegar a un nodo de conductor o de pared, y registra su potencial.
- Comparar con SOR punto a punto. El error estadístico va como $1/\sqrt M$.
- Paralelizar con multiprocessing y numba, como en la T04.
- *(Opcional)* walk-on-spheres en 3D, sin malla.

### 1.3 Magnitudes físicas

**Cargas por Gauss.** $Q = \varepsilon_0\oint \mathbf E\cdot\mathbf n\,dA$, con caras a mitad de celda (forma de volúmenes finitos). Así la carga no depende de la caja y la reciprocidad es exacta (hecho en H2).
- **Conductor 1 (tubo interior):** un cilindro de radio $r_b \in (R_1, R_2)$ y altura $2z_c$, con $z_c \in (H/2, L/2)$.
- **Conductor 2 (tubo exterior):** una caja anular con $r_a \in (R_1, R_2)$, $r_b \in (R_2, R_3)$ y la misma altura.
- El elemento de área es $2\pi r\,dz$ en las caras laterales y $2\pi r\,dr$ en las tapas.

**Matriz de capacitancias** (el recinto es la referencia): $Q_i = \sum_j C_{ij}\,\phi_j$.
- Se obtiene resolviendo dos casos: $(\phi_1, \phi_2) = (1, 0)$ y $(0, 1)$.
- Test: $C_{12} = C_{21}$ (reciprocidad).
- **Fuente con punto medio a tierra:** $\phi = (-V, +V)$, de donde $C_\text{ef} = -Q_1/\Delta V$. Graficar $C_\text{ef}(H/R_2)$ y compararla con $2\pi\varepsilon_0 H/\ln(R_2/R_1)$ para obtener $\Delta C$.
- **Fuente flotante:** imponer $\phi_2 - \phi_1 = \Delta V$ y $Q_1 + Q_2 = 0$, y despejar los potenciales. En el límite de tubos largos sale $\phi_2 \to 0$ y $\phi_1 \to -\Delta V$.

**Energía, por tres caminos que deben coincidir:**
1. $U = \tfrac12\sum_i Q_i\,\phi_i$.
2. $U = \tfrac12\varepsilon_0\int\lvert\mathbf E\rvert^2\,dV$, con trapecio o Simpson sobre la malla.
3. Monte Carlo con muestreo por importancia (clase 13), en la región entre tubos:
   - Muestrear $q(r, z) = \frac{1}{r\ln(R_2/R_1)}\cdot\frac1H$, es decir $r = R_1(R_2/R_1)^u$ con $u \sim U(0,1)$.
   - El cociente $f/q = \pi\varepsilon_0 H\ln(R_2/R_1)\,r^2\lvert\mathbf E\rvert^2$ es constante en el caso ideal, así que la varianza es cero; solo aportan los bordes.
   - Comparar con el Monte Carlo uniforme.

**Densidad de carga en las puntas.**
- Calcular $\sigma = \varepsilon_0 E_n$ en cada cara del tubo, con derivadas de un solo lado (clase 2).
- Ajustar $\log\sigma$ contra $\log d$ cerca del borde; se espera una pendiente de $-1/2$.

**Diseño contra ruptura** *(opcional)*. Buscar la razón $R_2/R_1$ que maximiza $U$ a $E_\text{max}$ fijo, con bordes incluidos, usando secante o Newton (clase 3). Sin bordes, los óptimos son $e$ (máximo voltaje) y $\sqrt e$ (máxima energía).

---

## 2. Parte II, rama B: partículas en el campo calculado

### 2.1 Integrador de Boris

Es el leapfrog KDK de la clase 14 generalizado a campo magnético. Con $\mathbf t = s\,\mathbf B\,\Delta t/2$:

1. Medio impulso eléctrico: $\mathbf v^- = \mathbf v^n + s\,\mathbf E\,\Delta t/2$.
2. Rotación magnética:
   - $\mathbf v' = \mathbf v^- + \mathbf v^-\times\mathbf t$
   - $\mathbf v^+ = \mathbf v^- + \mathbf v'\times\dfrac{2\mathbf t}{1+t^2}$
3. Otro medio impulso eléctrico: $\mathbf v^{n+1} = \mathbf v^+ + s\,\mathbf E\,\Delta t/2$.
4. Posición: $\mathbf x^{n+1} = \mathbf x^n + \mathbf v^{n+1}\Delta t$.

**Detalles de implementación.**
- Con $\mathbf B = 0$ se recupera exactamente el KDK de la clase 14.
- Integrar en coordenadas **cartesianas 3D**, con $E_x = E_r\,x/r$ y $E_y = E_r\,y/r$, para evitar las singularidades de las ecuaciones en cilíndricas.
- **Paso de tiempo:** $\omega_c\Delta t \lesssim 0.1$ (en unidades adimensionales $\omega_c = \tilde B$) y además $\lvert\mathbf v\rvert\Delta t < h/2$.
- Mover muchas partículas a la vez con arreglos, igual que la vectorización del N-body.

### 2.2 Campo en la posición de la partícula

**Interpolación.**
- Interpolar $\phi$ con un spline bicúbico (`scipy.interpolate.RectBivariateSpline`) y tomar $\mathbf E = -\nabla(\text{spline})$. Así la fuerza es exactamente conservativa y el error de energía queda acotado.
- Interpolar $\mathbf E$ de forma bilineal desde la malla no produce un gradiente, y puede dar una deriva secular de la energía. Comparar ambas opciones es un resultado en sí mismo.

**Cuidado con los tubos.** Cada tubo es una lámina con carga, así que $\phi$ tiene un quiebre ahí y un spline global oscila cerca de él. Para mitigarlo, usar una malla fina o interpolar por subregiones.

**Absorción.** Después de cada paso, revisar si el segmento recorrido cruzó $r = R_1$ o $R_2$ con $\lvert z\rvert \le H/2$, o si salió del recinto. Registrar dónde terminó cada partícula.

### 2.3 Tests de validación (primero con el campo analítico)

1. **Campo B uniforme, $\mathbf E = 0$:** verificar el radio y el período de Larmor, y medir el error de fase de Boris en función de $\omega_c\Delta t$.
2. **Coaxial ideal, $\mathbf B = 0$, ion positivo:**
   - Toda órbita circular tiene la misma rapidez, $\tilde v^2 = 1/\ln(R_2/R_1)$, sin importar el radio.
   - Una órbita perturbada oscila radialmente con $\kappa = \sqrt2\,\Omega$. Equivalentemente, se reenfoca cada $180°/\sqrt2 \approx 127.3°$, como en el deflector de 127°.
3. **Conservación:** la energía y el momento angular canónico, $p_\theta = m r^2\dot\theta + q r A_\theta$ con $A_\theta = Br/2$. Ambos deben oscilar acotados, sin deriva.
4. **Campo numérico contra campo analítico** en la zona central: las trayectorias deben coincidir.

### 2.4 Experimento 1: magnetrón (electrones, $s = -1$)

**Montaje.** El tubo interior a $-V$ es el cátodo y el exterior a $+V$ es el ánodo. Se agrega un $\mathbf B$ axial uniforme y los electrones parten del reposo desde $r = R_1$.

**Corte de Hull.**
- Deducirlo a partir de la conservación de $p_\theta$ y de la energía.
- Resultado esperado: $B_H/B_0 = 2\sqrt2/(1 - (R_1/R_2)^2)$.
- No depende del perfil $\phi(r)$, solo de $\Delta V$. Por eso es un test exigente para el campo numérico.

**Resultados a obtener.**
- Fracción colectada en función de $B/B_H$:
  - Para emisión en $z = 0$, se espera un escalón en 1.
  - Para emisión cerca de las puntas, ver adónde van los electrones. Las tapas (0 V) están sobre el potencial del cátodo, así que hay pérdidas axiales. Los magnetrones reales usan "end hats" al potencial del cátodo justamente para evitarlas.
- Emisión térmica *(Monte Carlo, clase 13)*:
  - La velocidad normal sigue una distribución de Rayleigh (flujo maxwelliano) y la tangencial una gaussiana. Se muestrean por transformada inversa o rechazo.
  - El corte se suaviza; estimar el ancho en función de $kT/(e\Delta V)$.

**Limitación.** Son partículas de prueba, sin carga espacial (ver 2.6).

### 2.5 Experimento 2: trampa de iones alrededor del tubo interior (iones, $s = +1$)

**Montaje.**
- Los iones positivos orbitan el tubo interior, que está a $-V$.
- El confinamiento axial viene del campo de borde: el tubo interior está a $-V$ y las tapas a 0.
- Lejos de las puntas, el movimiento radial y el axial son separables, y las órbitas son regulares. Cerca de las puntas dejan de serlo.

**Mediciones.**
- **Sección de Poincaré:** registrar $(r, v_r)$ cada vez que la órbita cruza $z = 0$ con $v_z > 0$. Recorrer energías axiales crecientes y distinguir curvas cerradas de nubes de puntos.
- **Sensibilidad a condiciones iniciales (clase 4):** seguir la separación de dos órbitas vecinas con renormalización (método de Benettin) para estimar un exponente de Lyapunov.
- **FFT de $r(t)$ y $z(t)$ (clase 11):** las órbitas regulares dan picos discretos ($\Omega$, $\kappa$ y la frecuencia axial); las caóticas dan un espectro ancho.
- **Contraste con el Orbitrap:** su potencial se diseña separable, con movimiento axial armónico, para que la frecuencia axial no dependa de la energía y mida $q/m$.

### 2.6 PIC *(opcional)*

Muchos electrones cuya carga se deposita en la malla, con Poisson resuelto en cada paso. Permite estudiar la corriente limitada por carga espacial y compararla con Langmuir–Blodgett.

---

## 3. Parte III: rendimiento (clases 1 y 10)

- **SOR rojo-negro:** Gauss–Seidel tal cual es secuencial. Vectorizarlo en NumPy y en CuPy.
- **float32 contra float64:** el $\varepsilon_m$ pone un piso al residuo alcanzable (clase 1).
- **Paralelismo con `multiprocessing.Pool`:** usarlo para los caminantes y para los barridos ($B/B_H$, $H/R_2$), que son paralelismo trivial. Medir speedup y compararlo con la ley de Amdahl.

---

## 4. Hitos

| # | Contenido | Listo cuando… |
|---|---|---|
| H1 | SOR en (r, z) sin conductores | Coincide con la serie de Bessel; error que baja con $h$ |
| H2 | Conductores, $C_{ij}$, $\Delta C(H/R_2)$, Richardson | $C_{12}=C_{21}$; la zona central coincide con el coaxial infinito |
| H3 | Caminata sesgada en paralelo | Coincide con SOR dentro de $\sim 1/\sqrt M$ |
| H4 | Energía por tres caminos; $\sigma$ en las puntas | Los tres valores de $U$ coinciden; pendiente $\approx -1/2$ |
| H5 | Boris con el campo analítico | Pasan los tests 2.3 (1)–(3) |
| H6 | Interpolación del campo numérico | Test 2.3 (4); energía acotada |
| H7 | Magnetrón | $B_H$ numérico ≈ Hull en $z = 0$; mapa de pérdidas por las puntas |
| H8 | Trampa: Poincaré, Lyapunov, FFT | Regular y caótico distinguibles con ambos diagnósticos |
| H9 | Rendimiento | Gráfico de speedup y comparación con Amdahl |
| H10 | Redacción y guía de defensa | Todo reproducible desde cero en el notebook |

H1, H2, H5 y H7 son el mínimo para tener un trabajo completo. H3, H4 y H8 son el "más allá" principal.

---

## 5. Preguntas probables en la defensa

- ¿De dónde sale el 4/6 en la ecuación del eje?
- ¿Por qué el caminante en cilíndricas tiene deriva hacia afuera?
- ¿Qué orden de convergencia obtuviste para $C$ y por qué no es 2?
- ¿Por qué $q(r) \propto 1/r$ anula la varianza?
- ¿Por qué el corte de Hull no depende del perfil $\phi(r)$?
- ¿Por qué Boris conserva exactamente la energía en un campo B puro?
- ¿Por qué interpolar $\phi$ con spline y no $\mathbf E$ de forma bilineal?
- ¿Qué hace caótica a la trampa, y por qué el Orbitrap no lo es?
