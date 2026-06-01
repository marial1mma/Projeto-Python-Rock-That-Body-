import os, sys, re, shutil, difflib, colorsys, argparse, threading, requests
import numpy as np
import sounddevice as sd
import soundfile as sf

# En Windows, habilita el procesamiento de secuencias de color ANSI.
if os.name == "nt":
    os.system("")

AUDIO_FILE   = "Rock That Body.mp3" #nombre de la cancion
START_TIME   = 15
BLOCKSIZE    = 2048
LYRIC_OFFSET = -1.7
LRC_FOLDER   = os.path.expanduser("~/lyrics")

# Permite pasar la cancion y ajustes por linea de comandos.
_parser = argparse.ArgumentParser(
    description="Rock That Body - reproductor de musica en terminal")
_parser.add_argument("file", nargs="?", default=AUDIO_FILE,
                     help="ruta al archivo de audio (.mp3, .wav...)")
_parser.add_argument("--start", type=float, default=START_TIME,
                     help="segundo en el que empieza la reproduccion")
_parser.add_argument("--offset", type=float, default=LYRIC_OFFSET,
                     help="ajuste (s) para sincronizar las letras")
_args = _parser.parse_args()
AUDIO_FILE   = _args.file
START_TIME   = _args.start
LYRIC_OFFSET = _args.offset

def fetch_lrc_from_lrclib(title: str, artist: str = "") -> str | None:
    try:
        r = requests.get(
            "https://lrclib.net/api/search",
            params={"q": f"{title} {artist}".strip()},
            timeout=10,
        )
        r.raise_for_status()
        for item in r.json():
            if item.get("syncedLyrics"):
                return item["syncedLyrics"]
    except Exception as e:
        print("LRCLIB fetch failed:", e)
    return None

def fetch_lrc_from_netease(title: str, artist: str = "") -> str | None:
    """Fetch lyrics from NetEase Music API"""
    try:
        search_url = "https://music.163.com/api/search/get/web"
        search_params = {
            "s": f"{title} {artist}".strip(),
            "type": 1,
            "offset": 0,
            "total": True,
            "limit": 10
        }
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        r = requests.get(search_url, params=search_params, headers=headers, timeout=10)
        r.raise_for_status()
        data = r.json()
        
        if data.get("result", {}).get("songs"):
            song_id = data["result"]["songs"][0]["id"]
            lyric_url = f"https://music.163.com/api/song/lyric"
            lyric_params = {"id": song_id, "lv": 1, "tv": 1}
            r2 = requests.get(lyric_url, params=lyric_params, headers=headers, timeout=10)
            r2.raise_for_status()
            lyric_data = r2.json()
            if lyric_data.get("lrc", {}).get("lyric"):
                return lyric_data["lrc"]["lyric"]
    except Exception as e:
        print("NetEase fetch failed:", e)
    return None

def find_closest_lrc(song_title: str, folder: str) -> str | None:
    if not os.path.isdir(folder):
        return None
    bases = [os.path.splitext(f)[0] for f in os.listdir(folder) 
             if f.lower().endswith(".lrc")]
    closest = difflib.get_close_matches(song_title, bases, n=1, cutoff=0.4)
    return os.path.join(folder, closest[0] + ".lrc") if closest else None

def parse_lrc_text(text: str):
    pattern = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\](.*)")
    out = []
    for line in text.splitlines():
        m = pattern.match(line.strip())
        if m:
            mins, secs, txt = m.groups()
            t = int(mins)*60 + float(secs) + LYRIC_OFFSET
            out.append((max(0.0, t), txt.strip()))
    return sorted(out)

def parse_lrc(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return parse_lrc_text(f.read())

class DancingCharacter:
    def __init__(self):
        self.dance_frames = [
            # Frame 1 - Arms up celebration
            """
      ✨ \\o/ ✨
         |
        / \\
            """,
            # Frame 2 - Classic pose
            """
        🎵 o 🎵
          /|\\
          / \\
            """,
            # Frame 3 - Side lean
            """
         💫 o
           \\|/
            |\\
            """,
            # Frame 4 - Left lean
            """
       ⭐ \\o
          |\\
         / \\
            """,
            # Frame 5 - Right lean
            """
          o/ 🌟
          |
         / \\
            """,
            # Frame 6 - Funky pose
            """
        🎶 o
          /|
         / \\\\
            """,
            # Frame 7 - Jump pose
            """
        ✨ \\o/ ✨
           /|\\
           ^ ^
            """,
            # Frame 8 - Disco pose
            """
       🕺 o 💃
         <|>
         / \\
            """,
        ]
        self.current_frame = 0
        self.dancing = False
        self.beat_counter = 0
        
    def get_current_frame(self):
        if not self.dancing:
            return self.dance_frames[0]
        frame = self.dance_frames[self.current_frame]
        self.current_frame = (self.current_frame + 1) % len(self.dance_frames)
        self.beat_counter += 1
        return frame
    
    def start_dancing(self):
        self.dancing = True
    
    def stop_dancing(self):
        self.dancing = False

# Initialize dancer
dancer = DancingCharacter()

# Get song info
base = os.path.splitext(os.path.basename(AUDIO_FILE))[0]
artist_guess, title_guess = ("", base)
if "-" in base:
    artist_guess, title_guess = [x.strip() for x in base.split("-", 1)]

lrc_text = None

# Try LRCLIB first
lrc_text = fetch_lrc_from_lrclib(title_guess, artist_guess)
if lrc_text:
    print("✓ Found lyrics on LRCLIB")
else:
    print("✗ LRCLIB: No lyrics found")
    # Try NetEase as backup
    lrc_text = fetch_lrc_from_netease(title_guess, artist_guess)
    if lrc_text:
        print("✓ Found lyrics on NetEase Music")
    else:
        print("✗ NetEase: No lyrics found")

if lrc_text:
    lyrics = parse_lrc_text(lrc_text)
    print("Synced lyrics loaded successfully!")
else:
    # Try local files as last resort
    match = find_closest_lrc(title_guess, LRC_FOLDER)
    if match:
        lyrics = parse_lrc(match)
        print(f"Using closest local match: {match}")
    else:
        lyrics = []
        print("No lyrics found online or locally.")
        print("Try:")
        print("1. Check the song name format")
        print("2. Download .lrc file manually to ~/lyrics folder")
        print("3. Adjust AUDIO_FILE name to match online databases")
try:
    data, samplerate = sf.read(AUDIO_FILE, dtype="float32")
except Exception as e:
    print(f"Error: no se pudo abrir el audio '{AUDIO_FILE}': {e}")
    sys.exit(1)

if data.ndim > 1:
    data = np.mean(data, axis=1)
peak = np.max(np.abs(data))
if peak > 0:
    data = data / peak

start_idx = int(START_TIME * samplerate)
lyric_index = 0

for i, (t, _) in enumerate(lyrics):
    if t >= START_TIME:
        lyric_index = max(0, i - 1)
        break

def hsv_to_rgb(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return int(r * 255), int(g * 255), int(b * 255)

def colorize(text, r,g,b):
    return f"\033[38;2;{r};{g};{b}m{text}\033[0m"

def dim_color(text, r, g, b, factor=0.4):
    rr = int(r*factor); gg = int(g*factor); bb = int(b*factor)
    return f"\033[38;2;{rr};{gg};{bb}m{text}\033[0m"

try:
    from wcwidth import wcswidth as _wcswidth
except ImportError:
    _wcswidth = None

def _display_width(text):
    """Ancho real en columnas (los emojis ocupan 2); cae a len() si no hay wcwidth."""
    if _wcswidth is not None:
        w = _wcswidth(text)
        if w >= 0:
            return w
    return len(text)

def center_text(text, width):
    """Centra el texto considerando el ancho real de emojis/caracteres anchos."""
    text_width = _display_width(text)
    if text_width >= width:
        return text
    padding = (width - text_width) // 2
    return " " * padding + text + " " * (width - text_width - padding)

def create_dancing_display(play_time, r, g, b):
    """Create the dancing character display with enhanced visual effects"""
    dance_frame = dancer.get_current_frame()
    lines = []
    
    # Animated title with sparkles
    sparkles = ["✨", "⭐", "🌟", "💫", "✨"]
    sparkle = sparkles[int(play_time * 2) % len(sparkles)]
    title = f"{sparkle} DANCING TO THE BEAT {sparkle}"
    lines.append(colorize(title, r, g, b))
    lines.append("")
    
    # Add beat visualization
    beat_intensity = abs(np.sin(play_time * 4))  # Fast beat
    if beat_intensity > 0.7:
        beat_line = "🔥 " + "█" * int(beat_intensity * 20) + " 🔥"
        lines.append(colorize(beat_line, 255, int(g * beat_intensity), int(b * beat_intensity)))
        lines.append("")
    
    # Add colored dancing character with glow effect
    for line in dance_frame.split('\n'):
        if line.strip():
            # Add glow effect around character
            glow_r = min(255, r + 50)
            glow_g = min(255, g + 50) 
            glow_b = min(255, b + 50)
            colored_line = colorize(line, glow_r, glow_g, glow_b)
            lines.append(colored_line)
    
    # Add floor effects
    floor_effects = ["~" * 15, "≈" * 15, "∼" * 15]
    floor = floor_effects[int(play_time) % len(floor_effects)]
    lines.append(dim_color(f"     {floor}", r, g, b, 0.5))
    
    return lines

def create_lyric_box(text, r, g, b, is_current=False, pulse_time=0):
    """Create a fancy box around lyrics"""
    if not text.strip():
        return ""
    
    width = len(text) + 4
    
    if is_current:
        # Animated border for current lyric
        borders = ["╔═╗", "╓─╖", "┌─┐", "╭─╮"]
        border_set = borders[int(pulse_time * 2) % len(borders)]
        top = border_set[0] + "═" * (width - 2) + border_set[2]
        middle = "║ " + text + " ║"
        bottom = "╚" + "═" * (width - 2) + "╝"
        
        return f"{colorize(top, r, g, b)}\n{colorize(middle, r, g, b)}\n{colorize(bottom, r, g, b)}"
    else:
        # Simple border for other lyrics
        return f"│ {text} │"

def render_lyrics_with_dancer(idx, r, g, b, play_time):
    """Render lyrics with enhanced visual effects and animated dancer"""
    lines = []
    term_width = min(100, shutil.get_terminal_size().columns)
    
    # Get dancer display
    dancer_lines = create_dancing_display(play_time, r, g, b)
    
    # Create lyrics section with enhanced styling
    lyric_lines = []
    
    # Add decorative header for lyrics section
    header_sparkles = ["✨", "🎤", "🎵", "🎶", "💫"]
    header_sparkle = header_sparkles[int(play_time * 3) % len(header_sparkles)]
    lyric_header = f"{header_sparkle} LYRICS {header_sparkle}"
    lyric_lines.append(colorize(lyric_header, r, g, b))
    lyric_lines.append("")
    
    # Previous line (dimmed with subtle effects)
    if idx > 0:
        prev_text = lyrics[idx-1][1]
        if prev_text.strip():
            prev_styled = f"  {prev_text}"
            lyric_lines.append(dim_color(prev_styled, r, g, b, 0.4))
    
    # Current line (highlighted with box and effects)
    if idx < len(lyrics):
        current_text = lyrics[idx][1]
        if current_text.strip():
            # Add pulsing effect and special characters
            pulse_intensity = 0.8 + 0.4 * abs(np.sin(play_time * 4))
            
            # Rotating music notes
            notes = ["♪", "♫", "♬", "♩", "♭", "♮", "♯"]
            note = notes[int(play_time * 2) % len(notes)]
            
            effect_text = f"{note} {current_text.upper()} {note}"
            
            # Create fancy box
            box_width = len(effect_text) + 4
            top_border = "╔" + "═" * (box_width - 2) + "╗"
            middle_border = f"║ {effect_text} ║"
            bottom_border = "╚" + "═" * (box_width - 2) + "╝"
            
            # Make current line super bright with pulse
            bright_r = min(255, int(r * pulse_intensity))
            bright_g = min(255, int(g * pulse_intensity))
            bright_b = min(255, int(b * pulse_intensity))
            
            lyric_lines.append(colorize(top_border, bright_r, bright_g, bright_b))
            lyric_lines.append(colorize(middle_border, bright_r, bright_g, bright_b))
            lyric_lines.append(colorize(bottom_border, bright_r, bright_g, bright_b))
        else:
            lyric_lines.append("")
        lyric_lines.append("")  # Spacing
    
    # Next lines (preview with fade effect)
    for n in range(1, 4):  # Show more upcoming lines
        if idx + n < len(lyrics):
            next_text = lyrics[idx + n][1]
            if next_text.strip():
                fade_factor = 0.6 - (n * 0.1)  # Gradual fade
                preview_text = f"  → {next_text}"
                lyric_lines.append(dim_color(preview_text, r, g, b, fade_factor))
            else:
                lyric_lines.append("")
    
    # Add beat visualization at bottom of lyrics
    beat_intensity = abs(np.sin(play_time * 6))
    if beat_intensity > 0.5:
        beat_bars = "▁▂▃▄▅▆▇█" * int(beat_intensity * 3)
        lyric_lines.append("")
        lyric_lines.append(colorize(f"  {beat_bars}", r, int(g * beat_intensity), b))
    
    # Combine dancer and lyrics with better spacing
    combined_lines = []
    max_lines = max(len(dancer_lines), len(lyric_lines))
    
    # Add top border
    border_line = "═" * (term_width - 10)
    combined_lines.append(colorize(f"╔{border_line}╗", r, g, b))
    combined_lines.append("")
    
    for i in range(max_lines):
        dancer_part = dancer_lines[i] if i < len(dancer_lines) else " " * 30
        lyric_part = lyric_lines[i] if i < len(lyric_lines) else ""
        spacing = "  │  "  # Visual separator
        combined_line = dancer_part + spacing + lyric_part
        combined_lines.append(combined_line)
    
    # Add bottom border
    combined_lines.append("")
    combined_lines.append(colorize(f"╚{border_line}╝", r, g, b))
    
    return "\n".join(combined_lines)

def create_progress_bar(current_time, total_time, width=50):
    """Create an enhanced progress bar with visual effects"""
    if total_time <= 0:
        return ""
    
    progress = min(1.0, current_time / total_time)
    filled = int(progress * width)
    
    # Create animated progress bar with different characters
    progress_chars = ["█", "▓", "▒", "░"]
    bar_filled = "█" * filled
    bar_empty = "░" * (width - filled)
    
    # Add pulsing effect to the progress indicator
    pulse_char = "▶" if int(current_time * 2) % 2 == 0 else "►"
    
    # Format time with better styling
    current_min, current_sec = divmod(int(current_time), 60)
    total_min, total_sec = divmod(int(total_time), 60)
    time_str = f"{current_min:02d}:{current_sec:02d} / {total_min:02d}:{total_sec:02d}"
    
    # Create percentage
    percentage = f"{int(progress * 100)}%"
    
    # Combine everything with decorative elements
    progress_line = f"╠{bar_filled}{pulse_char if filled < width else ''}{bar_empty}╣ {time_str} ({percentage})"
    
    return progress_line

def callback(outdata, frames, time_info, status):
    global start_idx, lyric_index
    
    if status: 
        print(status, file=sys.stderr)
    
    chunk = data[start_idx:start_idx+frames]
    if len(chunk) < frames:
        outdata[:len(chunk),0] = chunk
        outdata[len(chunk):] = 0
        raise sd.CallbackStop
    else:
        outdata[:,0] = chunk
    start_idx += frames


def draw_once():
    """Construye y dibuja un frame de la interfaz a partir del estado actual.
    Se ejecuta en el hilo de render, no en el callback de audio."""
    global lyric_index
    play_time = start_idx / samplerate

    if lyrics:
        while lyric_index + 1 < len(lyrics) and play_time >= lyrics[lyric_index + 1][0]:
            lyric_index += 1

    # More dynamic color transitions
    hue = (play_time * 0.1) % 1.0  # Smooth color transition
    saturation = 0.7 + 0.3 * np.sin(play_time * 0.5)  # Pulsing saturation
    r,g,b = hsv_to_rgb(hue, saturation, 0.9)
    
    screen = []
    term_width = min(120, shutil.get_terminal_size().columns)
    
    # Create fancy header with animated elements
    header_sparkles = ["✨", "🌟", "⭐", "💫", "✨"]
    sparkle = header_sparkles[int(play_time * 3) % len(header_sparkles)]
    
    # Top border
    top_border = "╔" + "═" * (term_width - 20) + "╗"
    screen.append(colorize(top_border, r, g, b))
    
    # Title with enhanced styling
    title_text = f"{sparkle} {title_guess.upper()} - {artist_guess.upper()} {sparkle}"
    centered_title = center_text(title_text, term_width - 4)
    screen.append(colorize(f"║ {centered_title} ║", r, g, b))
    
    # Subtitle with music note animation
    music_notes = ["♪♫♪", "♫♪♫", "♪♬♪", "♬♪♬"]
    note_pattern = music_notes[int(play_time * 2) % len(music_notes)]
    subtitle = f"{note_pattern} ROCK THAT BODY PLAYER {note_pattern}"
    centered_subtitle = center_text(subtitle, term_width - 4)
    screen.append(colorize(f"║ {centered_subtitle} ║", r, g, b))
    
    # Header bottom border
    header_bottom = "╠" + "═" * (term_width - 20) + "╣"
    screen.append(colorize(header_bottom, r, g, b))
    
    # Progress bar with enhanced styling
    total_time = len(data) / samplerate
    progress_bar = create_progress_bar(play_time, total_time, term_width - 30)
    screen.append(colorize(progress_bar, r, g, b))
    
    # Volume/beat indicator
    beat_intensity = abs(np.sin(play_time * 8))  # Fast beat detection
    volume_bars = "▁▂▃▄▅▆▇█" * int(beat_intensity * 5)
    if volume_bars:
        volume_line = f"🔊 {volume_bars} 🔊"
        centered_volume = center_text(volume_line, term_width - 4)
        screen.append(colorize(f"║ {centered_volume} ║", int(r * beat_intensity), g, b))
    
    # Separator
    separator = "╠" + "─" * (term_width - 20) + "╣"
    screen.append(colorize(separator, r, g, b))
    screen.append("")
    
    if lyrics:
        # Show dancer with lyrics
        screen.append(render_lyrics_with_dancer(lyric_index, r, g, b, play_time))
    else:
        # Show just the dancer if no lyrics with enhanced display
        screen.append("")
        dancer_display = create_dancing_display(play_time, r, g, b)
        screen.extend(dancer_display)
        
        # Add some demo text if no lyrics
        demo_messages = [
            "🎵 No lyrics found - Just enjoy the beat! 🎵",
            "💃 Dance like nobody's watching! 🕺",
            "🎶 Feel the rhythm in your soul! 🎶",
            "🔥 Rock that body! 🔥"
        ]
        demo_msg = demo_messages[int(play_time / 2) % len(demo_messages)]
        screen.append("")
        screen.append(colorize(center_text(demo_msg, term_width), r, g, b))
    
    # Footer
    screen.append("")
    footer_border = "╚" + "═" * (term_width - 20) + "╝"
    screen.append(colorize(footer_border, r, g, b))
    
    sys.stdout.write("\033[H\033[J" + "\n".join(screen))
    sys.stdout.flush()


def render_loop(stop_event):
    """Bucle de dibujo en un hilo aparte (~30 fps) para no bloquear el audio."""
    dancer.start_dancing()
    while not stop_event.is_set():
        draw_once()
        stop_event.wait(1 / 30)


# Start the music player
print(f"🎵 Starting playback: {AUDIO_FILE}")
print("Press Ctrl+C to stop")

_stop_render = threading.Event()
_render_thread = threading.Thread(target=render_loop, args=(_stop_render,), daemon=True)

try:
    _render_thread.start()
    with sd.OutputStream(channels=1, samplerate=samplerate,
                        callback=callback, blocksize=BLOCKSIZE, latency="low"):
        sd.sleep(int((len(data) - start_idx) / samplerate * 1000))
except KeyboardInterrupt:
    print("\n🎵 Playback stopped by user")
finally:
    _stop_render.set()
    _render_thread.join(timeout=1)
    dancer.stop_dancing()
    print("🎵 Thanks for listening!")