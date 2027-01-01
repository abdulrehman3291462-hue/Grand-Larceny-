import math, random
from ursina import Entity, Vec3, Text, Func, color, time, distance_xz
import world
from world import rgb
from vehicles import Vehicle, MODELS

#  name: (x, z, price)   price 0 = already yours
HOMES = {"Chris Safehouse":(-30,-46,0), "Elena Safehouse":(30,18,0), "Palm Villa":(-60,66,5000), "Dock Loft":(33,62,3000)}
PUMPS = [(-45,-12),(45,-12)]
CHOP = (68,-45)
ROUTE = [(-38,-7),(38,-7),(38,26),(-38,26)]

def near(a, x, z, r): return distance_xz(a.position,Vec3(x,0,z))<r
def pad(x,z): return (x,z+7)          # garage parking spot in front of a home

def mark(x,z,label,col):
    Entity(model="cube", position=(x,.05,z), scale=(4,.05,4), color=col)
    holder = Entity(position=(x,3.5,z), billboard=True)
    holder.setShaderOff(20)
    Text(parent=holder, text=label, origin=(0,0), scale=22, color=color.white)

class Life:
    def __init__(self, game):
        self.g, self.job = game, None
        self.label = Text(position=(-.86,.2), scale=1.1, color=color.lime)
        for name,(x,z,price) in HOMES.items():
            if price:
                for dx,dz,w,d in ((0,-4,10,.5),(-5,0,.5,8),(5,0,.5,8)):
                    world.block(x+dx,z+dz,w,4,d,"stucco",rgb(255,220,180))
                world.sign(x,5,z,name,color.lime)
            Entity(model="cube", position=(x+2,.4,z-2), scale=(2,.8,3), color=rgb(60,90,200))   # bed
            mark(*pad(x,z),"GARAGE [G]",rgb(80,80,200,150))
        for x,z in PUMPS:
            mark(x,z,"FUEL [R]",rgb(230,60,60,170))
            for s in (-3,3): world.block(x+s,z,.8,2,.8,col=rgb(220,40,40))
        mark(*CHOP,"CHOP SHOP [X]",rgb(230,160,0,170))
        self.home_spots = {id(v):(v.x,v.z) for v in game.cars}
        self.traffic = []
        for i,c in enumerate(((0,140,200),(200,200,210),(230,120,30),(150,30,60))):
            v = Vehicle("car",*ROUTE[i],rgb(*c)); v.driver, v.leg = True, (i+1)%4
            game.cars.append(v); self.traffic.append(v); self.home_spots[id(v)] = ROUTE[i]
        self.reset()

    def reset(self):
        owned = self.g.data["garage"]
        slots = [pad(x,z) for x,z,p in HOMES.values()]
        for v in self.g.cars:
            v.fuel = random.randint(35,100)
            v.locked = v.model_name is not None and v.model_name not in owned
            if v.model_name in owned:
                x,z = slots[owned.index(v.model_name)%4]; v.position = (x,0,z)

    def home_at(self, h):
        for name,(x,z,price) in HOMES.items():
            if near(h,x,z,4.5) or near(h,*pad(x,z),3.5): return name,x,z,price

    def interact(self):
        h, d = self.g.ctl.hero, self.g.data
        home = self.home_at(h)
        if not home or not near(h,home[1],home[2],4.5): return False
        name,_,_,price = home
        if price and name not in d["houses"]:
            self.g.menu.show(name, [(f"Buy for ${price}",Func(self.buy,name,price)),("Close",self.g.menu.close)])
        else:
            self.g.menu.show(name, [("Sleep (heal, lose wanted, save)",Func(self.sleep,name)),
                ("Wardrobe",Func(self.g.shop,"Wardrobe")),("Close",self.g.menu.close)])
        return True

    def buy(self, name, price):
        if self.g.pay(price):
            self.g.data["houses"].append(name); self.g.save(); self.g.hud.say("Welcome home!")
        self.g.menu.close()

    def sleep(self, name):
        g = self.g
        g.health, g.ctl.stamina, g.data["home"] = 100, 100, name
        g.cops.clear(); g.save(); g.menu.close(); g.hud.say("You slept. Game saved.")

    def respawn(self):
        x,z,_ = HOMES[self.g.data["home"]]
        return (x,0,z+1)

    def steal(self, v):
        """Called when E is pressed on a locked or occupied car. True = can get in now."""
        g = self.g
        if v.driver:
            v.driver = False; g.city.eject(v); g.cops.crime(); g.hud.say("Carjacked!")
            return True
        need = 1.5 if g.data["picks"] else 4
        if g.ctl.hero.name=="Elena": need *= .7
        self.job = [v,0,need]
        return False

    def input(self, key):
        g, v, d = self.g, self.g.ride, self.g.data
        h = g.ctl.hero
        if key=="r":
            car = v or next((c for c in g.cars if distance_xz(c.position,h.position)<4),None)
            if not car: return
            if v and any(near(v,x,z,5) for x,z in PUMPS):
                cost = int((100-v.fuel)*3)
                if g.pay(cost): v.fuel = 100; g.hud.say(f"Tank full  -${cost}")
            elif d["cans"] and car.fuel<100:
                d["cans"] -= 1; car.fuel = min(100,car.fuel+40); g.hud.say("Used a jerry can")
            else: g.hud.say("Drive to a FUEL pad or buy a jerry can")
        elif key=="g":
            home = self.home_at(h)
            if not home or (home[3] and home[0] not in d["houses"]): return g.hud.say("Go to a garage you own")
            if v:
                if not v.model_name: return g.hud.say("Only named cars can be kept")
                if v.model_name not in d["garage"]: d["garage"].append(v.model_name)
                g.save(); g.hud.say(v.model_name+" is now in your garage")
            else:
                entries = [(n,Func(self.fetch,n,pad(home[1],home[2]))) for n in d["garage"]]
                g.menu.show("GARAGE", entries+[("Close",g.menu.close)])
        elif key=="x" and v and v.model_name and near(v,*CHOP,6):
            if v.model_name in d["garage"]: return g.hud.say("You can't sell your own garage car here")
            g.leave(True); d["cash"] += 1500; v.position = (*self.home_spots[id(v)][:1],0,self.home_spots[id(v)][1])
            v.locked = True; g.cops.clear(); g.save(); g.hud.say("Stolen car sold  +$1500")

    def fetch(self, name, spot):
        for c in self.g.cars:
            if c.model_name==name: c.position, c.rotation_y = (spot[0],0,spot[1]), 0
        self.g.menu.close()

    def update(self):
        g, dt = self.g, time.dt
        h = g.ctl.hero
        for v in self.traffic:
            if not v.driver: continue
            x,z = ROUTE[v.leg]; to = Vec3(x-v.x,0,z-v.z)
            if to.length()<1: v.leg = (v.leg+1)%4
            elif distance_xz(v.position,h.position)>4:     # brakes for you
                v.rotation_y = math.degrees(math.atan2(to.x,to.z)); v.position += to.normalized()*8*dt
        text = ""
        if self.job:
            v,done,need = self.job
            if g.ride or distance_xz(v.position,h.position)>4: self.job = None
            else:
                self.job[1] = done = done+dt
                text = f"BREAKING IN... {int(done/need*100)}%"
                if done>=need:
                    v.locked, self.job = False, None
                    if random.random()<(.25 if g.data["picks"] else .7): g.cops.crime(); g.hud.say("CAR ALARM! E to get in")
                    else: g.hud.say("Unlocked quietly. E to get in")
        if g.ride: text = f"FUEL {int(g.ride.fuel)}%" + ("  EMPTY! press R with a can" if g.ride.fuel<=0 else "")
        self.label.text = text
