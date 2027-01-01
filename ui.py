from ursina import Entity, Text, Button, camera, color, mouse, destroy
from world import rgb

class HUD:
    def __init__(self):
        self.info = Text(position=(-.86,.47), scale=1.1)
        self.goal = Text(position=(0,.43), origin=(0,0), color=color.yellow)
        self.msg = Text(position=(0,-.3), origin=(0,0), color=color.cyan)
        self.help = Text(position=(0,-.46), origin=(0,0), scale=.75,
            text="WASD move | Shift sprint | Ctrl slide | Space jump/vault | V shoulder | F light | C switch | E use/drive | M music | N radio | P graphics | Q ability | R fuel | G garage | X sell | Heli: Space/Ctrl | H medkit | J drink | Tab phone")
        self.timer = 0
    def say(self, text):
        self.msg.text, self.timer = text, 3

class Menu:
    def __init__(self): self.items = []
    @property
    def open(self): return bool(self.items)
    def show(self, title, entries, dim=190):
        self.close()
        self.items = [Entity(parent=camera.ui, model="quad", scale=(.75,.95), color=rgb(20,10,35,dim), z=1),
                      Text(text=title, origin=(0,0), y=.4, scale=1.4, color=rgb(255,60,170))]
        for i,(label,fn) in enumerate(entries):
            b = Button(text=label, scale=(.65,.052), y=.31-i*.058, color=rgb(70,30,100), z=-1)
            b.on_click = fn
            self.items.append(b)
        mouse.locked = False
    def close(self):
        for e in self.items: destroy(e)
        self.items = []
        mouse.locked = True
