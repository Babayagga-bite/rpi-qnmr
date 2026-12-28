# Plan para llegar a 3 qubits

Objetivo: pasar del computador NMR de 2 qubits a uno funcional de 3 qubits
(¹H, ³¹P y un tercer espín), con los circuitos de `algorithms.py`
(GHZ, teletransporte y código de repetición) documentados en `3-QUBITS.md`.

Criterio de éxito: preparar el GHZ de 3 qubits y medir una correlación de
3 partes (⟨ZZZ⟩ o el testigo de entrelazado correspondiente) reproducible
más allá de 3σ del ruido. No se usa un umbral de fidelidad: el estado
pseudo-puro solo ocupa una fracción pequeña de la muestra y un umbral bajo
sería engañoso.

## 1. Hardware

La placa (`qnmr-probe`) **no cambia**: la TX conmuta frecuencia entre pulsos
y el MCP3008 muestrea igual. Los cambios son en la sonda y la muestra.

### Sonda de triple sintonía (3 opciones, de fácil a sensible)

| Opción | Diseño | Ventaja | Coste |
|---|---|---|---|
| **A** | Una bobina de banda ancha (2–4 vueltas, baja Q) en 50 Ω | Ninguna conmutación; sirve para las 3 frecuencias | 0 € (reutilizas la bobina) |
| **B** | Una bobina + 3 redes de adaptación conmutadas por relés/PIN | Mejor Q por canal | 30–60 € |
| **C** | 3 bobinas sintonizadas + triplexor (filtros LC) a un solo SMA | Máxima sensibilidad | 40–80 € |

Recomendación: empezar con **A** para validar las 3 frecuencias y pasar a C
solo cuando haya señal.

Frecuencias a 0,5 T: ¹H ≈ 21,3 MHz, ³¹P ≈ 8,6 MHz, ¹⁹F ≈ 20,0 MHz
(ajustar al campo real medido con el primer pico de ¹H).

### Muestra

Requisitos: 3 espines de espín ½, con frecuencias distintas y acoplados entre
sí (J de 1–100 Hz es lo cómodo).

- Opción segura y asequible: molécula enriquecida en ¹³C con 2 protones
  (p. ej. etanol ¹³C₂ o alanina ¹³C).
- Alternativa de abundancia natural: ¹H–³¹P–¹⁹F en un compuesto común.
  **Consulta a un laboratorio de química**: muchos P–F–H son tóxicos.
- Siempre: tubo sellado de 5 mm, ~3 cm de líquido.

## 2. Calendario de calibración

| Semana | Tarea | Criterio de éxito |
|---|---|---|
| 1–2 | Espectro ¹H, Rabi, t90, Ramsey, eco | pico nítido, T₂* medido |
| 3–4 | Segundo canal (³¹P): espectro, t90, CNOT(0,1) | doblete por J visible; Bell con correlaciones > 0,5 |
| 5–6 | Tercer canal (¹⁹F o ¹³C): sintonía, espectro, t90 | tercer pico identificado |
| 7–8 | PPS de 3 qubits (promediado temporal: 8 experimentos) | espectro con un pico dominante por espín |
| 9–10 | GHZ + tomografía (27 bases) | correlaciones de 3 partes estables |
| 11–12 | Teletransporte y código de repetición | verificación del teletransporte en hardware |

## 3. Presupuesto aproximado

| Concepto | Coste |
|---|---|
| Componentes de sintonía y conectores | 30–80 € |
| Muestra (enriquecida si hace falta) | 50–250 € |
| Tubos y consumibles | 15 € |
| **Total** | **~100–350 €** |

## 4. Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| SNR demasiado baja con 3 qubits | más promedios, LNA mejor, bobina con más Q |
| La muestra se degrada o intercambia protones | tubo sellado, muestra estable sin OH/NH |
| Homogeneidad del imán insuficiente | shims, muestra más pequeña |
| Secuencias demasiado largas vs T₂ | optimizar pulsos, usar CNOT solo entre pares necesarios |

## 5. Checklist de compra

- [ ] Bobina de banda ancha (hilo 0,5 mm).
- [ ] Trimmer y capacitores C0G para 3 frecuencias.
- [ ] Adaptadores SMA y tee.
- [ ] Muestra de 3 espines (consultar con el laboratorio de química).
- [ ] Tubo NMR de 5 mm y sellado.

Cuando completes cada hito, actualiza `host/qnmr.py` (`CONFIG`) con las
frecuencias, t90 y J medidos y haz commit: el repo guarda el histórico de
calibración.
