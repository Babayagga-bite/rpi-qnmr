# Tutorial: controlar el computador cuántico con una Raspberry Pi Zero W

La Zero W sustituye al PC como *host*: ejecuta los scripts de Python y habla
con la Pico por USB. El trabajo en tiempo real lo sigue haciendo la Pico.

## Material

- Raspberry Pi Zero W + microSD de 16 GB + fuente de 5 V / 2 A
- Adaptador OTG micro-USB → USB-A hembra
- Cable micro-USB → Pico
- Tu PC (solo para preparar la tarjeta y copiar el proyecto)

## 1. Sistema operativo

La Zero W es ARMv6: usa **Raspberry Pi OS Lite 32 bits**.

1. Abre Raspberry Pi Imager en el PC.
2. Elige *Raspberry Pi OS Lite (32-bit)*.
3. En los ajustes (rueda dentada) configura: hostname `qnmr`, WiFi de casa,
   usuario y contraseña, y habilita SSH.
4. Graba, inserta la tarjeta y enciende.

## 2. Conectarte por SSH

```bash
ssh usuario@qnmr.local
```

## 3. Software en la Zero W

```bash
sudo apt update && sudo apt install -y python3-venv python3-pip
python3 -m venv ~/qnmr
source ~/qnmr/bin/activate
pip install pyserial numpy
```

## 4. Copiar el proyecto

Desde tu PC:

```bash
scp -r rpi-qnmr usuario@qnmr.local:~/
```

## 5. Conectar la Pico

```
Zero W (OTG) → USB-A hembra → cable micro-USB → Pico
```

Comprueba:

```bash
dmesg | tail
ls /dev/ttyACM*
```

Debe aparecer `/dev/ttyACM0`.

## 6. Ejecutar

```bash
cd ~/rpi-qnmr/host
source ~/qnmr/bin/activate
python3 control.py
```

Y los experimentos:

```bash
python3 experiments.py spectrum
python3 experiments.py rabi --avg 16
```

## Notas de rendimiento (Zero W)

- 512 MB de RAM y ARMv6: numpy funciona pero sin aceleración. Una FFT de
  4096 puntos tarda decenas de ms; no es problema.
- Promedia con `--avg 8` o `16`; con muchas repeticiones tarda minutos.
- Para dejar un experimento largo corriendo tras cerrar el SSH, usa `tmux`:

```bash
sudo apt install -y tmux
tmux new -s qnmr
# dentro: python3 experiments.py rabi --avg 64
# Ctrl+B luego D para salir de la sesión
tmux attach -t qnmr
```

- No conectes la Zero a un monitor: todo se hace por SSH desde el PC o el móvil.

## Flujo de trabajo completo

```
PC ──(WiFi/SSH)── Zero W ──(USB)── Pico ──(RF)── sonda + imán + muestra
         │                            │
         └─ edita y lanza scripts     └─ tiempo real: pulsos y ADC
```
