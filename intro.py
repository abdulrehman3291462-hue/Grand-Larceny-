import os, wave, builtins
import numpy as np
from PIL import Image
from panda3d.core import Filename
from ursina import Entity, Text, Texture, camera, color, time, destroy, application
from save_system import DIR

def art(path):
    try: return Image.open(path).convert("RGBA")
    except Exception: return Image.new("RGBA", (16,9), (30,15,45,255))

def make_theme():
    """Original synthwave loop, generated once."""
    path = os.path.join(DIR, "gls_theme.wav")
    if os.path.exists(path): return path
    os.makedirs(DIR, exist_ok=True)
    sr, beat = 22050, 60/112
    n = int(sr*beat); t = np.arange(n)/sr
    note = lambda m: 440*2**((m-69)/12)
    saw = lambda f: 2*((t*f)%1)-1
    rng, out = np.random.default_rng(1), []
    for root, third in [(45,3),(41,4),(48,4),(43,4)]*2:
        for b in range(4):
            s = sum(np.sin(2*np.pi*note(root+12+i)*t) for i in (0,third,7))*.08
            s += saw(note(root-12+(12 if b%2 else 0)))*np.exp(-t*4)*.22
            half = n//2
            for j,i in enumerate((24,31)):
                m = note(root+i+(third if b==3 else 0))
                s[j*half:j*half+half] += np.sign(np.sin(2*np.pi*m*t[:half]))*np.exp(-t[:half]*9)*.09
            s += np.sin(2*np.pi*(50*t+2*(1-np.exp(-t*30))))*np.exp(-t*12)*.45
            if b%2: s += rng.uniform(-1,1,n)*np.exp(-t*22)*.2
            out.append(s)
    data = (np.clip(np.concatenate(out),-1,1)*26000).astype(np.int16)
    with wave.open(path,"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(data.tobytes())
    return path

def play_theme():
    s = builtins.base.loader.loadSfx(Filename.from_os_specific(make_theme()))
    s.setLoop(True); s.setVolume(.55); s.play()
    return s

class Intro(Entity):
    def __init__(self, done):
        super().__init__(parent=camera.ui, z=-20)
        self.done, self.t = done, 0
        self.bg = Entity(parent=self, model="quad", scale=(4,2), color=color.black)
        self.words = Text(parent=self, text="OCHRE GAMES\n\nPRESENTS", origin=(0,0), scale=2.2, z=-.1)
        self.art = Entity(parent=self, model="quad", scale=(16/9,1), z=-.2, enabled=False,
                          texture=Texture(art("assets/splash.jpg")))
    def update(self):
        self.t += min(time.dt,.1)
        if self.t>2.8: self.art.enabled, self.words.enabled = True, False
        if self.t>8: self.finish()
    def input(self, key):
        if key in ("space","enter","escape","left mouse down") and self.t>.3:
            if self.t<2.8: self.t = 2.8
            elif self.t>3.3: self.finish()
    def finish(self):
        if self.done:
            fn, self.done = self.done, None
            fn(); destroy(self)
