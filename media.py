import os, glob, builtins
from panda3d.core import Filename
from PIL import Image
from ursina import Entity, Text, Texture, camera, color, time, destroy
from intro import make_theme, art
from world import rgb

class Radio:
    def __init__(self):
        self.tracks = [make_theme()]+sorted(glob.glob(os.path.abspath("assets/music/*.wav")))
        self.i, self.sound = 0, None
        self.load()
    def load(self):
        if self.sound: self.sound.stop()
        self.sound = builtins.base.loader.loadSfx(Filename.from_os_specific(self.tracks[self.i]))
        self.sound.setLoop(True); self.sound.setVolume(.55); self.sound.play()
    def next(self):
        self.i = (self.i+1)%len(self.tracks); self.load()
        return os.path.splitext(os.path.basename(self.tracks[self.i]))[0].replace("_"," ").upper()
    def play(self): self.sound.play()
    def stop(self): self.sound.stop()
    def status(self): return self.sound.status()

class Loading(Entity):
    TIPS = ["Grab a ride. The city is yours.","Five stars? Put distance between you and them.","Every mile south has a price."]
    def __init__(self, done):
        super().__init__(parent=camera.ui, z=-20)
        self.done, self.t = done, 0
        Entity(parent=self, model="quad", scale=(4,2), color=color.black)
        self.slides = [Entity(parent=self, model="quad", scale=(16/9,1), x=i*2, z=-.1,
                       texture=Texture(art(f"assets/loading/slide{i+1}.jpg"))) for i in range(3)]
        Entity(parent=self, model="quad", scale=(4,.16), y=-.43, z=-.2, color=rgb(0,0,0,180))
        self.tip = Text(parent=self, origin=(0,0), y=-.39, z=-.3)
        self.bar = Entity(parent=self, model="quad", origin=(-.5,0), position=(-.6,-.45,-.3), scale=(.001,.015), color=rgb(255,60,170))
    def update(self):
        self.t += min(time.dt,.05)
        page = min(int(self.t/3),2)
        for i,s in enumerate(self.slides):
            s.x += ((i-page)*2-s.x)*min(1,7*time.dt)
        self.tip.text = "LOADING...  "+self.TIPS[page]
        self.bar.scale_x = max(.001,1.2*min(self.t/9,1))
        if self.t>9 and self.done:
            fn, self.done = self.done, None
            fn(); destroy(self)
