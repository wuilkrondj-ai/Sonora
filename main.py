import json
import os
import threading
from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.utils import platform

Window.clearcolor = (0.04, 0.04, 0.05, 1)
EXTENSIONES_AUDIO = (".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac")
CARPETAS_IGNORADAS = {"Android", "obb", ".thumbnails", ".cache", "MIUI"}


def obtener_raiz_almacenamiento():
    if platform == "android":
        for candidato in ("/storage/emulated/0", "/sdcard"):
            if os.path.exists(candidato):
                return candidato
    return "."


def escanear_desde_raiz():
    raiz = obtener_raiz_almacenamiento()
    encontradas = []
    vistas = set()
    for actual, subcarpetas, archivos in os.walk(raiz):
        subcarpetas[:] = [
            c for c in subcarpetas if not c.startswith(".") and c not in CARPETAS_IGNORADAS
        ]
        for nombre in sorted(archivos):
            if nombre.lower().endswith(EXTENSIONES_AUDIO):
                ruta_completa = os.path.join(actual, nombre)
                if ruta_completa in vistas:
                    continue
                vistas.add(ruta_completa)
                titulo = os.path.splitext(nombre)[0].replace("_", " ").strip()
                carpeta = os.path.basename(actual) or "Almacenamiento"
                encontradas.append({
                    "id": f"trk-{len(encontradas) + 1}",
                    "title": titulo,
                    "artist": carpeta,
                    "genre": os.path.splitext(nombre)[1].lstrip(".").upper(),
                    "audioUrl": ruta_completa,
                })
    return encontradas


def cargar_lista_json(ruta="playlist.json"):
    pistas = []
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as archivo:
                datos = json.load(archivo)
                pistas = datos.get("tracks", [])
        except Exception:
            pistas = []
    detectadas = escanear_desde_raiz()
    if detectadas:
        rutas_actuales = {p.get("audioUrl") for p in pistas}
        for nueva in detectadas:
            if nueva["audioUrl"] not in rutas_actuales:
                pistas.append(nueva)
        with open(ruta, "w", encoding="utf-8") as salida:
            json.dump(
                {"version": "1.0", "app": "Sonora", "tracks": pistas},
                salida,
                indent=2,
                ensure_ascii=False,
            )
    return pistas


class SonoraPlayerApp(App):
    def build(self):
        self.title = "Sonora"
        self.tracks = []
        self.indice = 0
        self.sonido = None
        self.reproduciendo = False

        raiz = BoxLayout(orientation="vertical", padding=24, spacing=16)

        self.lbl_titulo = Label(
            text="Escaneando almacenamiento...",
            font_size="24sp",
            bold=True,
            size_hint_y=None,
            height=54,
        )
        self.lbl_artista = Label(
            text="Buscando música en todo el teléfono",
            font_size="15sp",
            color=(0.7, 0.7, 0.75, 1),
            size_hint_y=None,
            height=30,
        )

        self.barra = Slider(min=0, max=100, value=0, size_hint_y=None, height=44)
        self.barra.bind(on_touch_up=self.al_mover_barra)

        controles = BoxLayout(size_hint_y=None, height=68, spacing=12)
        btn_prev = Button(text="Anterior", background_color=(0.16, 0.16, 0.2, 1))
        self.btn_play = Button(text="Reproducir", background_color=(0.88, 0.11, 0.28, 1))
        btn_next = Button(text="Siguiente", background_color=(0.16, 0.16, 0.2, 1))

        btn_prev.bind(on_press=lambda *_: self.cambiar_pista(-1))
        self.btn_play.bind(on_press=lambda *_: self.alternar_play())
        btn_next.bind(on_press=lambda *_: self.cambiar_pista(1))

        controles.add_widget(btn_prev)
        controles.add_widget(self.btn_play)
        controles.add_widget(btn_next)

        self.btn_lista = Button(
            text="Lista de música (0)",
            size_hint_y=None,
            height=56,
            background_color=(0.14, 0.14, 0.17, 1),
        )
        self.btn_lista.bind(on_press=lambda *_: self.abrir_ventana_lista())

        raiz.add_widget(self.lbl_titulo)
        raiz.add_widget(self.lbl_artista)
        raiz.add_widget(self.barra)
        raiz.add_widget(controles)
        raiz.add_widget(self.btn_lista)

        Clock.schedule_once(lambda *_: self.solicitar_permisos_y_cargar(), 0.2)
        Clock.schedule_interval(self.actualizar_progreso, 0.5)
        return raiz

    def solicitar_permisos_y_cargar(self):
        if platform == "android":
            try:
                from android.permissions import Permission, request_permissions

                permisos = [Permission.READ_EXTERNAL_STORAGE]
                if hasattr(Permission, "READ_MEDIA_AUDIO"):
                    permisos.append(Permission.READ_MEDIA_AUDIO)
                request_permissions(permisos, lambda *_: Clock.schedule_once(lambda *__: self.iniciar_biblioteca(), 0.1))
                return
            except Exception:
                pass
        self.iniciar_biblioteca()

    def iniciar_biblioteca(self):
        def tarea():
            pistas = cargar_lista_json("playlist.json")
            Clock.schedule_once(lambda *_: self._al_terminar_escaneo(pistas), 0)

        threading.Thread(target=tarea, daemon=True).start()

    def _al_terminar_escaneo(self, pistas):
        self.tracks = pistas
        self.btn_lista.text = f"Lista de música ({len(self.tracks)})"
        if self.tracks:
            self.seleccionar_pista(0, auto_play=False)
        else:
            self.lbl_titulo.text = "No se encontró música"
            self.lbl_artista.text = "Copia archivos MP3 en tu teléfono"

    def abrir_ventana_lista(self):
        modal = ModalView(size_hint=(0.94, 0.82), background_color=(0.06, 0.06, 0.08, 0.98))
        contenedor = BoxLayout(orientation="vertical", padding=16, spacing=10)

        cabecera = BoxLayout(size_hint_y=None, height=48, spacing=8)
        cabecera.add_widget(Label(text="Explorador de música", bold=True, font_size="18sp"))
        btn_reescanear = Button(text="Reescanear", size_hint_x=None, width=116, background_color=(0.18, 0.18, 0.22, 1))
        btn_reescanear.bind(on_press=lambda *_: (modal.dismiss(), self.iniciar_biblioteca()))
        btn_cerrar = Button(text="Cerrar", size_hint_x=None, width=90, background_color=(0.88, 0.11, 0.28, 1))
        btn_cerrar.bind(on_press=lambda *_: modal.dismiss())
        cabecera.add_widget(btn_reescanear)
        cabecera.add_widget(btn_cerrar)

        scroll = ScrollView()
        lista_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=8)
        lista_box.bind(minimum_height=lista_box.setter("height"))
        for idx, pista in enumerate(self.tracks):
            titulo = pista.get("title", f"Pista {idx + 1}")
            artista = pista.get("artist", "Teléfono")
            btn = Button(
                text=f"{idx + 1:02d}. {titulo} — {artista}",
                size_hint_y=None,
                height=52,
                background_color=(0.12, 0.12, 0.15, 1),
            )
            btn.bind(on_press=lambda _, i=idx: (self.seleccionar_pista(i, auto_play=True), modal.dismiss()))
            lista_box.add_widget(btn)

        scroll.add_widget(lista_box)
        contenedor.add_widget(cabecera)
        contenedor.add_widget(scroll)
        modal.add_widget(contenedor)
        modal.open()

    def seleccionar_pista(self, idx, auto_play=True):
        if not self.tracks:
            return
        self.indice = idx % len(self.tracks)
        pista = self.tracks[self.indice]
        self.lbl_titulo.text = pista.get("title", "Sin título")
        self.lbl_artista.text = f"{pista.get('artist', '')} · {pista.get('genre', '')}"

        if self.sonido:
            self.sonido.stop()
            self.sonido.unload()
            self.sonido = None

        ruta_audio = pista.get("audioUrl") or pista.get("file") or ""
        if ruta_audio and os.path.exists(ruta_audio):
            self.sonido = SoundLoader.load(ruta_audio)

        self.barra.value = 0
        if auto_play and self.sonido:
            self.sonido.play()
            self.reproduciendo = True
            self.btn_play.text = "Pausar"
        else:
            self.reproduciendo = False
            self.btn_play.text = "Reproducir"

    def alternar_play(self):
        if not self.sonido:
            return
        if self.reproduciendo:
            self.sonido.stop()
            self.reproduciendo = False
            self.btn_play.text = "Reproducir"
        else:
            self.sonido.play()
            self.reproduciendo = True
            self.btn_play.text = "Pausar"

    def cambiar_pista(self, delta):
        if self.tracks:
            self.seleccionar_pista((self.indice + delta) % len(self.tracks), auto_play=True)

    def actualizar_progreso(self, _dt):
        if self.sonido and self.reproduciendo and self.sonido.length > 0:
            pos = self.sonido.get_pos() or 0
            self.barra.value = min(100, (pos / self.sonido.length) * 100)

    def al_mover_barra(self, slider, touch):
        if slider.collide_point(*touch.pos) and self.sonido and self.sonido.length > 0:
            self.sonido.seek((slider.value / 100.0) * self.sonido.length)


if __name__ == "__main__":
    SonoraPlayerApp().run()
