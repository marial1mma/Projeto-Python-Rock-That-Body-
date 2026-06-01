# 🎵 Rock That Body

Reproductor de música para la **terminal** con letras sincronizadas (`.lrc`), un
personaje ASCII que baila al ritmo y efectos visuales con color RGB.

## Características

- 🎤 Letras sincronizadas con la canción.
- 🌐 Búsqueda automática de letras en línea con *fallback*:
  **LRCLIB → NetEase Music → archivos `.lrc` locales** (`~/lyrics`).
- 💃 Personaje ASCII animado que baila al ritmo.
- 🌈 Transiciones de color, barra de progreso y visualización de *beat*.

## Requisitos

- Python 3.10 o superior.
- Las dependencias de [`requirements.txt`](requirements.txt).

En **Windows** se recomienda usar la *Windows Terminal* (soporta color RGB y
emojis). En la consola `cmd.exe` clásica los colores pueden no verse bien.

## Instalación

```bash
pip install -r requirements.txt
```

> `soundfile` requiere la librería `libsndfile`. En Windows viene incluida con el
> paquete de PyPI; en Linux instala `libsndfile1` (`sudo apt install libsndfile1`).

## Uso

```bash
python RockThatBody.py "Rock That Body.mp3"
```

Opciones disponibles:

| Opción            | Descripción                                  | Por defecto |
|-------------------|----------------------------------------------|-------------|
| `archivo`         | Ruta al archivo de audio (`.mp3`, `.wav`…)   | requerido   |
| `--start`         | Segundo en el que empieza la reproducción    | `0`         |
| `--offset`        | Ajuste (s) para sincronizar las letras       | `0`         |

Pulsa `Ctrl+C` para detener la reproducción.

## Letras

Si la canción no se encuentra en línea, coloca un archivo `.lrc` con el mismo
nombre (o parecido) en la carpeta `~/lyrics`.
