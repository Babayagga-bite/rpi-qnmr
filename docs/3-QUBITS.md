# Los 3 qubits

Con 3 qubits el espacio de estados tiene 8 amplitudes complejas
(|000>, |001>, ..., |111>): 16 números reales. Sigue siendo simulable
exactamente en cualquier PC, pero aparecen fenómenos que con 2 qubits son
imposibles: entrelazamiento de 3 partes, teletransporte y corrección de
errores.

## Qué hay implementado

| Circuito | Comando | Qué demuestra |
|---|---|---|
| **GHZ** | `python algorithms.py ghz` | (|000>+|111>)/√2: entrelazamiento de 3 partes |
| **Teletransporte** | `python algorithms.py teleport` | un estado viaja de un qubit a otro sin moverse físicamente |
| **Código de repetición** | `python algorithms.py repcode` | el código corrector de errores más pequeño |

## GHZ

```
H(q0) · CNOT(q0,q1) · CNOT(q1,q2)
```

El estado resultante no se puede escribir como producto de los tres qubits:
mide q0 y sabrás q1 y q2, aunque no los hayas mirado. Es el análogo de 3
partes del estado de Bell.

## Teletransporte

```
prepara Ry(θ)|0> en q0
H(q1) · CNOT(q1,q2)        par de Bell Alice-Bob
CNOT(q0,q1) · H(q0)        "medida" de Bell diferida
CNOT(q1,q2)               corrección X controlada
H(q2) · CNOT(q0,q2) · H(q2)  corrección Z controlada
Ry(-θ)|q2>                 verificación: debe quedar |0>
```

La medida intermedia se evita (medida diferida): las correcciones clásicas
se convierten en compuertas controladas. Verificado en el simulador **ideal**
(matemática de compuertas): probabilidad de q2 = |0> tras la verificación =
1,000. La validación en hardware queda pendiente de montar el banco.

## Código de repetición

El código bit-flip más pequeño:

1. Codificación: `CNOT(0,1) · CNOT(0,2)` → α|000> + β|111>.
2. Error: `X(q)` en cualquier qubit.
3. Decodificación: `CNOT(0,1) · CNOT(0,2)` → el síndrome queda en la lectura.

La corrección completa necesita un Toffoli con 2 ancillas (5 qubits), por eso
en 3 qubits se demuestra la codificación y la extracción del síndrome.

## Hardware para 3 qubits

- La placa actual sirve sin cambios: la TX conmuta frecuencia entre pulsos.
- La sonda necesita triple sintonía (o tres bobinas).
- La muestra, una molécula con 3 espines acoplados y separados en frecuencia
  (ver la sección «Escalar a 3 qubits» del README).
- La señal pseudo-pura se reduce a la mitad: promedia ×4 más.

## Límites

- Todo sigue siendo simulable clásicamente: no hay ventaja computacional.
- La decoherencia y la pérdida de señal crecen con cada qubit.
- La tomografía completa de 3 qubits requiere 27 bases de medición.
