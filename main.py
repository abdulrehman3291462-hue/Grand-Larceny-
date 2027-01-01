import os, sys, math, random
BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
os.chdir(BASE)
from panda3d.core import loadPrcFileData, Filename
ICON = os.path.join(BASE,"assets","game_icon.ico")
if os.path.exists(ICON):
    loadPrcFileData("", "icon-filename "+Filename.from_os_specific(ICON).get_fullpath())
from ursina import *
import world, save_system, asset_paths
from world import rgb
from player import Character, Controller, HAIR, OUTFITS, WATCH
from story_data import MISSIONS, SIDE
from ui import HUD, Menu
from vehicles import spawn_all, boom
from police import Police
from intro import Intro
from media import Radio, Loading
from gfx import Gfx
from services import Services, ROLE
from functools import partial
from weapons import Arsenal, GUNS
from city import City
from life import Life
from body import Body

app = Ursina(title="GRAND LARCENY: SOUTHBOUND", development_mode=False, borderless=False)
window.color = rgb(255,150,140)
window.exit_button.enabled = False
window.fps_counter.enabled = True

class Game(Entity):
    def __init__(self):
        super().__init__()
        world.build()
        self.data = save_system.load()
        self.chars = {n:Character(n,self.data["look"][n],self.data["pos"][n]) for n in ("Chris","Elena")}
        self.ctl = Controller(self.chars[self.data["active"]])
        self.hud, self.menu = HUD(), Menu()
        self.beacon = Entity(model="cube", scale=(1.2,30,1.2), color=rgb(255,215,0,90), unlit=True)
        self.mission = self.side = self.switch = None
        self.step, self.health, self.left, self.orbit, self.title = 0, 100, 0, 0, True
        self.foes = []
        self.cars, self.ride, self.cops, self.reload = spawn_all(), None, Police(), 0
        self.music = Radio()
        self.arsenal, self.city = Arsenal(self), City()
        self.life = Life(self)
        self.body = Body(self)
        self.gfx = Gfx(self)
        self.services = Services(self)
        Intro(self.title_menu)

    def title_menu(self):
        self.menu.show("", [("Continue",self.start),("New game",self.confirm_new),("Controls",self.controls),
            ("Music on / off",self.toggle_music),("Quit",application.quit)], 90)
        for i,b in enumerate(self.menu.items[2:]): b.y, b.scale_x = -.02-i*.07, .42
        for text,y,size,col in (("GRAND LARCENY",.36,3,color.white), ("GLS",.24,6,rgb(255,60,170)),
                ("SOUTHBOUND",.12,2.4,rgb(255,200,40)), ("EVERY MILE SOUTH HAS A PRICE",.06,1,color.white)):
            self.menu.items.append(Text(text=text, origin=(0,0), y=y, scale=size, color=col, z=-1))

    def controls(self):
        lines = ["WASD move / drive, Shift sprint / boost","Space jump, Ctrl slide",
            "E use or enter vehicle","Left-click attack, 1-8 weapons","C switch, Tab phone, M music"]
        self.menu.show("CONTROLS", [(t,Func(print)) for t in lines]+[("Back",self.title_menu)])

    def toggle_music(self):
        self.music.stop() if self.music.status()==2 else self.music.play()

    def confirm_new(self):
        self.menu.show("Erase your save?", [("Yes, start over",self.new_game),("Back",self.title_menu)])

    def new_game(self):
        self.data = save_system.default()
        for n,c in self.chars.items():
            x,z = self.data["pos"][n]; c.position = (x,0,z); c.look = self.data["look"][n]; c.apply_look()
        self.ctl.set(self.chars["Chris"]); self.arsenal.now = "Fists"; self.arsenal.show()
        self.life.reset(); self.save(); self.start()

    def leave(self, force=False):
        self.services.get_off()
        v, h = self.ride, self.ctl.hero
        if not v: return
        v.speed, v.fall, v.vel, v.rotation_x, v.rotation_z = 0, 0, Vec3(0,0,0), 0, 0
        self.ride, h.enabled, self.ctl.vy = None, True, 0
        for off in (2.5,-2.5,0):
            if not world.blocked(v.x+off,v.z,v.y): break
        h.position = (v.x+off,max(0,v.y),v.z)

    def enter_or_exit(self):
        if self.ride: self.leave(); return True
        h = self.ctl.hero
        for v in self.cars:
            if distance_xz(h.position,v.position)<3.5 and abs(h.y-v.y)<2.5:
                if (v.locked or v.driver) and not self.life.steal(v): return True
                self.ride = v
                if v.model_name: self.hud.say(v.model_name)
                h.enabled = v.kind=="bike"
                if v.kind in ("tank","plane"): self.cops.crime()
                if not v.model_name: self.hud.say({"plane":"W throttle, Space climb, Ctrl dive","tank":"Left-click to FIRE"}.get(v.kind,"Drive! E to get out"))
                return True

    def drive(self):
        v, h = self.ride, self.ctl.hero
        if v.drive(): self.health -= 4 if h.name=='Chris' else 8; boom(v.position)
        v.follow(self.ctl)
        h.position, h.rotation_y = v.position+Vec3(0,.15,0), v.rotation_y
        if h.enabled: h.animate(0)
        self.reload -= time.dt
        for foe in self.foes[:]:
            if abs(v.speed)>6 and v.y<2 and distance_xz(v.position,foe.position)<2.8:
                self.foes.remove(foe); boom(foe.position); destroy(foe)

    def fire(self):
        v = self.ride
        if self.reload>0: return
        self.reload = .8; self.cops.crime()
        f = v.forward()
        self.cops.shell(v.position,f)
        for foe in self.foes[:]:
            d = foe.position-v.position
            if d.length()<30 and d.normalized().dot(f)>.85:
                boom(foe.position); self.foes.remove(foe); destroy(foe)

    def start(self):
        self.menu.close(); mouse.locked = False
        self.title = True
        Loading(self.begin)

    def begin(self):
        self.title, mouse.locked = False, True
        self.hud.say("The city is yours. Gold beacon = story. Tab for phone.")

    def save(self):
        for n,c in self.chars.items():
            if not world.blocked(c.x,c.z) and not world.water(c.x,c.z): self.data["pos"][n] = [c.x,c.z]
        self.data["active"] = self.ctl.hero.name
        save_system.save(self.data)

    # ---------- menus ----------
    def phone(self):
        d = self.data
        self.menu.show("SMARTPHONE", [("Switch character",self.do_switch), ("Missions / waypoints",self.jobs),
            ("Wardrobe",lambda: self.shop("Wardrobe")), ("Save game",lambda: (self.save(), self.hud.say("Saved"))),
            ("Cancel active job",lambda: (self.fail("Job cancelled"), self.menu.close())),
            ("Travel to another map",self.gfx.travel_menu), ("Call contacts",self.services.contacts),
            ("Close",self.menu.close), ("Save and quit",lambda: (self.save(), application.quit()))])

    def jobs(self):
        n = self.data["mission"]
        entries = [(f"Story {n}: {MISSIONS[n-1][0]}" if n<=6 else "Story complete", self.begin_story)]
        entries += [(f"{k}  (${v[0]})", Func(self.begin_side,k)) for k,v in SIDE.items()]
        entries += [("Taxi fares",partial(self.services.start_job,"taxi")), ("Cargo transport",partial(self.services.start_job,"cargo"))]
        self.menu.show("JOBS", entries+[("Back",self.phone)])

    def begin_story(self):
        if self.data["mission"]<=6:
            self.clear(); self.mission = MISSIONS[self.data["mission"]-1]; self.step = 0; self.wanted(self.mission[2][0][4])
        self.menu.close()

    def begin_side(self, k):
        self.clear(); self.side, self.step, self.left = k, 0, SIDE[k][1]
        self.menu.close()

    def shop(self, name):
        if name=="Iron Palm Armory":
            entries = [(f"{n}  ${v[0]}"+(f"  (+{v[1]} ammo)" if v[1] else ""), Func(self.buy_gun,n))
                       for n,v in GUNS.items() if n!="Fists"]
            return self.menu.show(name, entries+[("Close",self.menu.close)])
        look = self.ctl.hero.look
        stock = {"Southbound Cuts":[("hair",k,0 if k in ("Brown Crop","Black Bob") else 150) for k in HAIR],
                 "Drip & Threads":[("outfit",k,400) for k in OUTFITS]+[("watch",k,600) for k in WATCH]}
        stock["Wardrobe"] = [i for v in list(stock.values()) for i in v if i[1] in self.data["owned"]]
        if name=="24/7 Market":
            entries = [("Medkit $100",Func(self.supply,"medkits",100)), ("Stamina drink $50",Func(self.supply,"drinks",50)),
                       ("Heist gear $1000 (+25% story pay)",Func(self.supply,"gear",1000)),
                       ("Jerry can $60",Func(self.supply,"cans",60)), ("Lockpick kit $500",Func(self.supply,"picks",500))]
        else:
            entries = [(f"{k} - {'owned' if k in self.data['owned'] else '$'+str(p)}", Func(self.buy,slot,k,p,look))
                       for slot,k,p in stock[name]]
        self.menu.show(name, entries[:11]+[("Close",self.menu.close)])

    def pay(self, price):
        if self.data["cash"]<price: self.hud.say("Not enough cash"); return False
        self.data["cash"] -= price; return True

    def buy(self, slot, key, price, look):
        if key not in self.data["owned"]:
            if not self.pay(price): return
            self.data["owned"].append(key)
        look[slot] = key; self.ctl.hero.apply_look(); self.save(); self.hud.say("Equipped "+key)

    def buy_gun(self, n):
        price, pack = GUNS[n][:2]
        if not pack and n in self.data["guns"]: return self.hud.say("Already owned")
        if not self.pay(price): return
        self.data["guns"][n] = self.data["guns"].get(n,0)+pack
        self.arsenal.now = n; self.arsenal.show(); self.save(); self.hud.say("Got "+n)

    def supply(self, key, price):
        if key in ("gear","picks") and self.data[key]: return
        if self.pay(price):
            self.data[key] = True if key in ("gear","picks") else self.data[key]+1
            self.save(); self.hud.say("Purchased")

    # ---------- switching ----------
    def do_switch(self):
        self.menu.close()
        if self.switch: return
        self.leave(True)
        other = self.chars["Elena" if self.ctl.hero.name=="Chris" else "Chris"]
        start = Vec3(*camera.position)
        self.ctl.hero.animate(0); self.ctl.set(other); self.arsenal.show()
        self.switch = [0, start, Vec3(*start), self.ctl.camera_target(other)]

    def run_switch(self):
        s = self.switch; s[0] += time.dt/2.4; t = min(s[0],1)
        a, b = s[1], s[3]
        high_a, high_b = Vec3(a.x,65,a.z), Vec3(b.x,65,b.z)
        if t<.3: camera.position, camera.rotation_x = lerp(a,high_a,t/.3), lerp(self.ctl.pitch,89,t/.3)
        elif t<.7: camera.position, camera.rotation_x = lerp(high_a,high_b,(t-.3)/.4), 89
        else: camera.position, camera.rotation_x = lerp(high_b,b,(t-.7)/.3), lerp(89,self.ctl.pitch,(t-.7)/.3)
        if t>=1: self.switch = None

    # ---------- jobs ----------
    def clear(self):
        self.mission = self.side = None
        for e in self.foes: destroy(e)
        self.foes = []

    def fail(self, why):
        self.clear(); self.hud.say(why)

    def target(self):
        if self.side: return (None,*SIDE[self.side][2][self.step],self.side,"")
        if self.mission: return self.mission[2][self.step]
        n = self.data["mission"]
        if n<=6:
            who,x,z,*_ = MISSIONS[n-1][2][0]
            return (None,x,z,f"Story {n}: {MISSIONS[n-1][0]} - press E at the beacon","idle")

    def spawn(self, count):
        h = self.ctl.hero
        for i in range(count):
            a = i*6.28/count
            foe = Entity(position=(h.x+math.sin(a)*14, 0, h.z+math.cos(a)*14))
            Entity(parent=foe, model="cube", y=.9, scale=(.6,1.1,.4), color=rgb(150,20,20))
            Entity(parent=foe, model="sphere", y=1.7, scale=.4, color=rgb(190,140,110))
            self.foes.append(foe)

    def wanted(self, flag):
        for w in flag.split():
            if w.isdigit(): self.cops.raise_to(int(w))

    def advance(self):
        self.step += 1
        total = len(SIDE[self.side][2]) if self.side else len(self.mission[2])
        for e in self.foes: destroy(e)
        self.foes = []
        if self.step<total:
            flag = self.target()[4]
            if "chase" in flag or "ambush" in flag: self.spawn(3 if "chase" in flag else 6)
            self.wanted(flag)
            return
        if self.side:
            pay = SIDE[self.side][0]; self.data["contracts"] += 1
        else:
            pay = int(self.mission[1]*(1.25 if self.data["gear"] else 1))
            self.data["mission"] += 1
        self.data["cash"] += pay
        done = self.mission and self.data["mission"]==7
        self.clear(); self.cops.clear(); self.save(); self.hud.say(f"COMPLETE  +${pay}")
        if done:
            self.menu.show("THE GLS SCORE", [(t,Func(print)) for t in ("Chris - the Driver","Elena - the Planner",
                "Made with Ursina","Thanks for playing")]+[("Back to the city",self.menu.close)])

    # ---------- loop ----------
    def interact(self):
        h = self.ctl.hero
        for name,(x,z) in world.SHOPS.items():
            if distance_xz(h.position,Vec3(x,0,z))<4:
                if self.mission and name=="Drip & Threads" and self.step==1 and self.data["mission"]==1: self.advance()
                return self.shop(name)
        t = self.target()
        if t and t[4]=="idle" and distance_xz(h.position,Vec3(t[1],0,t[2]))<5: self.begin_story()

    def input(self, key):
        key = key.split("+")[-1]
        if self.title or self.switch: return
        if key=="tab": self.menu.close() if self.menu.open else self.phone()
        elif key=="escape": self.menu.close() if self.menu.open else self.phone()
        if self.menu.open: return
        h, d = self.ctl.hero, self.data
        if self.services.riding and key not in ("e","c","m","n","p"): return
        if key=="q": return self.services.ability()
        if key=="c": self.do_switch()
        elif key=="v": self.ctl.side *= -1
        elif key=="f": self.ctl.flash.enabled = not self.ctl.flash.enabled
        elif key=="p": self.gfx.toggle()
        elif key=="n": self.hud.say("RADIO: "+self.music.next())
        elif key=="space" and not self.ride: self.ctl.jump()
        elif key=="e": self.services.interact() or self.enter_or_exit() or self.life.interact() or self.body.interact() or self.interact()
        elif key in ("r","g","x"): self.life.input(key)
        elif key=="m": self.music.stop() if self.music.status()==2 else self.music.play()
        elif key=="h" and d["medkits"] and self.health<100: d["medkits"] -= 1; self.health = 100
        elif key=="j" and d["drinks"]: d["drinks"] -= 1; self.ctl.stamina = 100
        elif key=="left mouse down" and self.ride:
            if self.ride.kind=="tank": self.fire()
            elif self.ride.kind!="plane" and self.arsenal.now in ("Viper Pistol","Hornet SMG"): self.arsenal.fire()
        elif key=="left mouse down":
            self.arsenal.fire()
        elif key in "12345678" and len(key)==1: self.arsenal.select(int(key)-1)

    def update(self):
        self.gfx.update()
        if self.title:
            self.orbit += time.dt*.15
            camera.position = (math.sin(self.orbit)*85, 35, math.cos(self.orbit)*85)
            camera.look_at(Vec3(0,3,0)); return
        if self.switch: return self.run_switch()
        if self.menu.open: return
        if self.services.riding: self.services.ride_update()
        elif self.ride: self.drive()
        else: self.ctl.update()
        h, d = self.ctl.hero, self.data
        armor = {"tank":.15,"car":.5,"plane":.5,"heli":.5,"boat":.6}.get(self.ride.kind,1) if self.ride else 1
        self.health -= self.cops.update(h)*armor*time.dt
        self.city.update(self)
        self.life.update()
        self.body.update()
        self.services.update()
        if not self.ride or self.arsenal.now in ("Viper Pistol","Hornet SMG"): self.arsenal.update()
        else: self.arsenal.wait -= time.dt
        for foe in self.foes:
            v = Vec3(h.x-foe.x,0,h.z-foe.z)
            if v.length()>1.3:
                n = foe.position+v.normalized()*4.5*time.dt
                if not world.blocked(n.x,n.z,0,.2): foe.position = n
            else: self.health -= 9*time.dt
        if self.health<=0:
            self.leave(True); self.cops.clear(); self.health, h.broken = 100, False; h.position = self.life.respawn()
            self.fail("You got knocked out. Try again.")
        if not self.foes and not self.cops.stars: self.health = min(100,self.health+3*time.dt)
        if self.side:
            self.left -= time.dt
            if self.left<=0: self.fail("Out of time")
        t = self.target()
        self.beacon.enabled = bool(t)
        compass = ""
        if t:
            who,x,z,text,flag = t
            self.beacon.position = (x,15,z)
            dx, dz = x-h.x, z-h.z
            a = (math.degrees(math.atan2(dx,dz))-self.ctl.yaw+180)%360-180
            compass = "AHEAD" if abs(a)<30 else "BEHIND" if abs(a)>140 else "RIGHT >>" if a>0 else "<< LEFT"
            extra = f"  {int(self.left)}s" if self.side else ""
            self.hud.goal.text = f"{text}{extra}\n{compass}  {int(math.hypot(dx,dz))}m"
            if flag!="idle" and math.hypot(dx,dz)<3.5 and who in (None,h.name) and all(self.ride and self.ride.kind==w for w in flag.split() if w in ("car","bike","tank","plane")):
                if "ambush" not in flag or not self.foes: self.advance()
        else: self.hud.goal.text = "Free Roam"
        self.hud.info.text = (f"{h.name.upper()} ({ROLE[h.name]})  [C] switch\n${d['cash']}\nHealth {int(self.health)}  Stamina {int(self.ctl.stamina)}"
                              f"\nMedkits {d['medkits']}  Drinks {d['drinks']}\n{self.arsenal.now}  {self.arsenal.ammo() or ''}")
        self.hud.timer -= time.dt
        if self.hud.timer<=0: self.hud.msg.text = ""

asset_paths.report(save_system.DIR)
game = Game()
app.run()
