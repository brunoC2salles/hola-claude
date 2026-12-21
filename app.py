"""Hola Claude: abre el modo de voz de claude.ai con una frase o un atajo."""
import contextlib
import difflib
import json
import os
import queue
import subprocess
import sys
import threading
import time
import unicodedata
import webbrowser
from pathlib import Path

import pyautogui
import pystray
import sounddevice as sd
from PIL import Image, ImageDraw
from pynput import keyboard
from vosk import KaldiRecognizer, Model

MAC = sys.platform == "darwin"
URL = "https://claude.ai/new"
HOTKEY = "<ctrl>+<shift>+<space>"
DEFAULT_PHRASES = ("hola claudio", "hola claude", "hola cloud")
COOLDOWN = 20
RATE = 16000

if MAC:
    DATA = Path.home() / "Library/Application Support/hola-claude"
else:
    DATA = Path(os.environ.get("APPDATA", str(Path.home()))) / "hola-claude"
DATA.mkdir(parents=True, exist_ok=True)
BUTTON = DATA / "boton.png"
LOG = DATA / "log.txt"
PHRASES = DATA / "palabra.txt"
RESOURCES = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))

busy = threading.Lock()
paused = threading.Event()
last_launch = 0.0
icon = None


def log(text):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%F %T')} {text}\n")


def notify(text):
    log(text)
    try:
        if MAC:
            script = f'display notification {json.dumps(text, ensure_ascii=False)} with title "Hola Claude"'
            subprocess.run(["osascript", "-e", script], check=False)
        else:
            icon.notify(text, "Hola Claude")
    except Exception as e:
        log(f"notify: {e}")


def screen_scale():
    """Relación entre píxeles de captura y coordenadas del ratón (pantallas Retina)."""
    return pyautogui.screenshot().width / pyautogui.size().width


def calibrate():
    with busy:
        notify("Pon el ratón sobre el botón de voz. Tienes 6 segundos.")
        time.sleep(6)
        x, y = pyautogui.position()
        notify("Ahora aparta el ratón del botón.")
        time.sleep(4)
        scale = screen_scale()
        half = int(20 * scale)
        px, py = int(x * scale), int(y * scale)
        shot = pyautogui.screenshot()
        shot.crop((px - half, py - half, px + half, py + half)).save(BUTTON)
        notify("Botón guardado.")


def click_voice_button(timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        try:
            box = pyautogui.locateOnScreen(str(BUTTON), confidence=0.8, grayscale=True)
        except pyautogui.ImageNotFoundException:
            box = None
        if box:
            center = pyautogui.center(box)
            scale = screen_scale()
            pyautogui.click(center.x / scale, center.y / scale)
            return True
        time.sleep(0.7)
    return False


def launch():
    global last_launch
    if not busy.acquire(blocking=False):
        return
    try:
        if time.time() - last_launch < COOLDOWN:
            return
        last_launch = time.time()
        webbrowser.open(URL)
        if not BUTTON.exists():
            notify("Falta calibrar el botón de voz (menú del icono).")
            return
        time.sleep(3)
        if not click_voice_button():
            notify("No encuentro el botón de voz. Vuelve a calibrar.")
    except Exception as e:
        notify(f"Error al abrir: {e}")
    finally:
        busy.release()


def launch_async(*_):
    threading.Thread(target=launch, daemon=True).start()


def normalize(text):
    """Minúsculas, sin acentos ni puntuación."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c if c.isalnum() else " " for c in text if not unicodedata.combining(c))
    return " ".join(text.split())


def ensure_phrases_file():
    if not PHRASES.exists():
        PHRASES.write_text("\n".join(DEFAULT_PHRASES) + "\n", encoding="utf-8")


def load_phrases():
    """Una frase por línea. Se lee cada vez, así no hace falta reiniciar."""
    try:
        lines = PHRASES.read_text(encoding="utf-8-sig", errors="ignore").splitlines()
    except OSError:
        lines = []
    return [p for p in map(normalize, lines) if p] or list(DEFAULT_PHRASES)


def is_wake_phrase(text, phrases):
    words = normalize(text).split()
    for phrase in phrases:
        size = len(phrase.split())
        for i in range(len(words) - size + 1):
            heard = " ".join(words[i:i + size])
            if difflib.SequenceMatcher(None, heard, phrase).ratio() >= 0.8:
                return True
    return False


def listen():
    try:
        recognizer = KaldiRecognizer(Model(str(RESOURCES / "model")), RATE)
        audio = queue.Queue()

        def on_audio(data, frames, t, status):
            audio.put(bytes(data))

        with sd.RawInputStream(samplerate=RATE, blocksize=4000, dtype="int16",
                               channels=1, callback=on_audio):
            while True:
                data = audio.get()
                if paused.is_set() or not recognizer.AcceptWaveform(data):
                    continue
                text = json.loads(recognizer.Result()).get("text", "")
                phrases = load_phrases()
                starts = {p.split()[0] for p in phrases}
                if starts & set(normalize(text).split()):
                    log(f"oido: {text}")
                if is_wake_phrase(text, phrases):
                    launch_async()
    except Exception as e:
        notify(f"No puedo usar el micrófono: {e}")


def start_hotkey():
    if MAC:
        # pynput consulta la distribución del teclado desde otro hilo y macOS
        # cierra la app. Se consulta una vez aquí, en el hilo principal.
        from pynput._util import darwin
        from pynput.keyboard import _darwin
        with darwin.keycode_context() as context:
            cached = context

        @contextlib.contextmanager
        def cached_context():
            yield cached

        darwin.keycode_context = cached_context
        _darwin.keycode_context = cached_context
    keyboard.GlobalHotKeys({HOTKEY: launch_async}).start()


def toggle_pause(*_):
    if paused.is_set():
        paused.clear()
    else:
        paused.set()


def open_folder(*_):
    if MAC:
        subprocess.run(["open", str(DATA)], check=False)
    else:
        os.startfile(DATA)


def edit_phrases(*_):
    ensure_phrases_file()
    if MAC:
        subprocess.run(["open", "-t", str(PHRASES)], check=False)
    else:
        os.startfile(PHRASES)


def make_image():
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((4, 4, 60, 60), fill=(217, 119, 87))
    draw.rounded_rectangle((25, 16, 39, 42), radius=7, fill="white")
    draw.line((32, 42, 32, 50), fill="white", width=4)
    return image


def main():
    global icon
    ensure_phrases_file()
    menu = pystray.Menu(
        pystray.MenuItem("Abrir modo de voz", launch_async),
        pystray.MenuItem("Calibrar botón de voz",
                         lambda *_: threading.Thread(target=calibrate, daemon=True).start()),
        pystray.MenuItem("Cambiar palabra de activación", edit_phrases),
        pystray.MenuItem("Pausar escucha", toggle_pause, checked=lambda _: paused.is_set()),
        pystray.MenuItem("Abrir carpeta", open_folder),
        pystray.MenuItem("Salir", lambda *_: icon.stop()),
    )
    icon = pystray.Icon("hola-claude", make_image(), "Hola Claude", menu)
    start_hotkey()
    threading.Thread(target=listen, daemon=True).start()
    icon.run()


if __name__ == "__main__":
    main()
