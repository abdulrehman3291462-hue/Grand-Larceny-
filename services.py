import math, random, heapq
from functools import lru_cache
from ursina import Entity, Vec3, Text, Func, camera, color, time, destroy, distance_xz
import world, shapes
from world import rgb
from vehicles import Vehicle, box

@lru_cache(maxsize=None)
def wall(i,j): return world.blocked(i*2,j*2,0,1.1)

def path(a, b):
    """A* on a 2 m grid across Southbound Coast. Returns a list of points."""
    start, goal = (round(a.x/2),round(a.z/2)), (round(b.x/2),round(b.z/2))
    queue, came, cost = [(0,start)], {start:None}, {start:0}
    best = start
    far = lambda n: math.hypot(n[0]-goal[0],n[1]-goal[1])
    while queue and len(came)<6000:
        _,cur = heapq.heappop(queue)
        if far(cur)<far(best): best = cur
        if cur==goal: break
        for dx,dz in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            n = (cur[0]+dx,cur[1]+dz)
            c = cost[cur]+math.hypot(dx,dz)
            if wall(*n) or (dx and dz and (wall(cur[0]+dx,cur[1]) or wall(cur[0],cur[1]+dz))): continue
            if c<cost.get(n,1e9):
                cost[n], came[n] = c, cur
                heapq.heappush(queue,(c+far(n),n))
    out = []
    while best and best!=start:
        out.append(Vec3(best[0]*2,0,best[1]*2)); best = came[best]
    return out[::-1]

def follow(e, route, speed):
    """Moves e along route. True when finished."""
    if not route: return True
    v = Vec3(route[0].x-e.x,0,route[0].z-e.z)
    step = speed*min(time.dt,.05)
    if v.length()<=step: e.position = (route[0].x,e.y,route[0].z); route.pop(0)
    else: e.position += v.normalized()*step; e.rotation_y = math.degrees(math.atan2(v.x,v.z))
    return not route

PLACES = {"Chris Safehouse":(-30,-40), "Elena Safehouse":(30,24), "Boardwalk":(0,-62), "South Port":(54,58),
          "Clinic":(-62,-48), "Armory":(-12,-24)}
BENCHES = [(-6,-62),(8,-62),(-26,0),(26,0),(0,14)]
STOPS = [Vec3(-38,0,-8),Vec3(38,0,-8),Vec3(38,0,26),Vec3(-38,0,26)]
ROLE = {"Chris":"Driver", "Elena":"Hacker"}

class Services:
    def __init__(self, game):
        self.g = game
        self.riding, self.cab, self.route, self.job = None, None, [], None
        self.cool, self.nitro = 0, 0
        self.mode, self.walk, self.partner, self.bench = "roam", [], None, None
        for x,z in BENCHES:
            if shapes.load(Entity(position=(x,0,z)), "bench", 2.4): continue
            Entity(model="cube", position=(x,.5,z), scale=(2.4,.15,.8), color=rgb(140,90,50))
            Entity(model="cube", position=(x,1,z-.4), scale=(2.4,.8,.12), color=rgb(140,90,50))
        self.bus = Entity(position=STOPS[0])
        box(self.bus,(0,1.6,0),(2.4,2.4,6),rgb(50,120,220)); box(self.bus,(0,2.1,0),(2.45,.9,5),rgb(190,230,250))
        for s in (-1.2,1.2):
            for z in (-2,2): box(self.bus,(s,.5,z),(.4,1,1),rgb(20,20,25),"sphere")
        self.bus_leg, self.bus_route, self.wait = 1, [], 4
        self.marker = Entity(model="cube", scale=(.8,20,.8), color=rgb(60,255,120,110), enabled=False)
        self.label = Text(position=(-.86,.08), color=color.azure)

    # ----- phone contacts -----
    def contacts(self):
        self.g.menu.show("CONTACTS", [("Taxi",self.call_taxi), ("Police",self.police), ("Ambulance  $200",self.ambulance),
            ("Mechanic (fuel) $100",self.mechanic), ("Partner: roam / sit on bench",self.toggle_partner), ("Back",self.g.phone)])

    def call_taxi(self):
        g = self.g; h = g.ctl.hero
        g.menu.close()
        if g.ride or self.riding or abs(h.x)>80 or world.water(h.x,h.z): return g.hud.say("Taxi can't reach you here")
        if self.cab: return g.hud.say("Taxi is already coming")
        start = min(STOPS, key=lambda p: -distance_xz(p,h.position))
        self.cab = Vehicle("car",start.x,start.z,rgb(255,200,0))
        self.route = path(start,h.position); g.hud.say("Taxi is on the way")

    def destinations(self):
        entries = [(f"{n}  ${self.fare(p)}",Func(self.go,p)) for n,p in PLACES.items()]
        self.g.menu.show("WHERE TO?", entries+[("Cancel",Func(self.cancel_cab))])

    def fare(self, p): return 20+int(distance_xz(self.cab.position,Vec3(p[0],0,p[1])))

    def go(self, p):
        g = self.g
        if not g.pay(self.fare(p)): return
        g.menu.close(); self.riding = self.cab; g.ctl.hero.enabled = False
        self.route = path(self.cab.position,Vec3(p[0],0,p[1]))

    def cancel_cab(self):
        self.g.menu.close(); self.drop_cab()

    def drop_cab(self):
        if self.cab: destroy(self.cab)
        self.cab, self.route = None, []

    def get_off(self):
        if not self.riding: return
        g, v = self.g, self.riding
        h = g.ctl.hero
        for off in (3,-3,0):
            if not world.blocked(v.x+off,v.z): break
        h.position, h.enabled, self.riding = (v.x+off,0,v.z), True, None
        if v is self.cab: self.drop_cab()

    def police(self):
        g = self.g; g.menu.close()
        if g.cops.stars:
            if g.pay(200*g.cops.stars): g.cops.clear(); g.hud.say("Fine paid. Wanted level cleared")
        elif g.mission: g.hud.say("Police: handle your own business")
        else: g.clear(); g.hud.say("Police: the area is safe")

    def ambulance(self):
        g = self.g; g.menu.close()
        if g.pay(200): g.health, g.ctl.hero.broken = 100, False; g.hud.say("Medics patched you up")

    def mechanic(self):
        g = self.g; g.menu.close()
        v = g.ride or min(g.cars, key=lambda c: distance_xz(c.position,g.ctl.hero.position))
        if distance_xz(v.position,g.ctl.hero.position)>12: return g.hud.say("No vehicle nearby")
        if g.pay(100): v.fuel = 100; g.hud.say("Mechanic filled your tank")

    # ----- roles -----
    def ability(self):
        g = self.g
        if self.cool>0: return g.hud.say(f"Ability ready in {int(self.cool)+1}s")
        if g.ctl.hero.name=="Chris":
            if not g.ride: return g.hud.say("Chris: use Nitro inside a vehicle")
            self.nitro, self.cool = 5, 30; g.ride.speed *= 1.4; g.hud.say("NITRO!")
        else:
            if not g.cops.stars: return g.hud.say("Elena: nothing to hack")
            g.cops.stars -= 2; self.cool = 60; g.hud.say("Police radio hacked: -2 stars")
            if g.cops.stars<=0: g.cops.clear()

    # ----- partner -----
    def toggle_partner(self):
        self.mode = "bench" if self.mode=="roam" else "roam"
        self.walk, self.bench = [], None
        self.g.menu.close(); self.g.hud.say("Partner will "+("sit on a bench" if self.mode=="bench" else "roam the city"))

    def live(self, c):
        if c is not self.partner:
            self.partner, self.walk, self.bench = c, [], None
            self.mode = random.choice(("roam","bench"))
        if c.y>.1 or abs(c.x)>80 or world.water(c.x,c.z): return c.animate(0)
        if self.mode=="bench":
            if self.bench is None:
                self.bench = min(BENCHES, key=lambda b: distance_xz(c.position,Vec3(b[0],0,b[1])))
                self.walk = path(c.position,Vec3(self.bench[0],0,self.bench[1]+2))
            if follow(c,self.walk,2.5):
                c.position, c.rotation_y = (self.bench[0],0,self.bench[1]), 0
                c.animate(0); c.body.y = -.35
                for leg in c.legs: leg.rotation_x = -85
                return
        elif not self.walk:
            x,z = random.uniform(-40,40), random.uniform(-50,30)
            if not world.blocked(x,z): self.walk = path(c.position,Vec3(x,0,z))
            return c.animate(0)
        else: follow(c,self.walk,2.5)
        c.animate(2.5)

    # ----- transport jobs -----
    def start_job(self, kind):
        g = self.g; g.menu.close()
        if abs(g.ctl.hero.x)>80: return g.hud.say("Jobs run in Southbound Coast")
        pick = (54,58) if kind=="cargo" else random.choice(list(PLACES.values()))
        drop = random.choice([p for p in PLACES.values() if p!=pick])
        self.job = [kind,0,pick,drop]; g.hud.say("Get a vehicle and follow the green beam")

    def interact(self):
        h = self.g.ctl.hero
        if self.riding: self.get_off(); return True
        if not self.g.ride and distance_xz(h.position,self.bus.position)<5:
            if self.g.pay(10): self.riding, h.enabled = self.bus, False; self.g.hud.say("On the bus. E to get off")
            return True
        return False

    def ride_update(self):
        v = self.riding
        h = self.g.ctl.hero
        h.position = v.position
        camera.position = v.position+Vec3(0,9,-14); camera.rotation = (30,0,0)
        if v is self.cab and follow(v,self.route,18): self.get_off()

    def update(self):
        g, dt = self.g, min(time.dt,.05)
        h = g.ctl.hero
        self.cool -= dt; self.nitro -= dt
        if g.ride: g.ride.boost = (1.15 if h.name=="Chris" else 1)*(1.4 if self.nitro>0 else 1)
        if self.wait>0: self.wait -= dt
        else:
            if not self.bus_route: self.bus_route = path(self.bus.position,STOPS[self.bus_leg])
            if follow(self.bus,self.bus_route,9): self.bus_leg, self.wait = (self.bus_leg+1)%4, 4
        if self.cab and not self.riding and not g.menu.open and follow(self.cab,self.route,16): self.destinations()
        for c in g.chars.values():
            if c is not h: self.live(c)
        self.marker.enabled = bool(self.job)
        text = f"{ROLE[h.name]}  [Q] "+("Nitro" if h.name=="Chris" else "Hack police")
        if self.job:
            kind, stage, pick, drop = self.job
            x,z = drop if stage else pick
            self.marker.position = (x,10,z)
            text += f"\n{kind.upper()}: {'drop off' if stage else 'pick up'} {int(distance_xz(h.position,Vec3(x,0,z)))}m"
            if g.ride and distance_xz(g.ride.position,Vec3(x,0,z))<6:
                if not stage: self.job[1] = 1; g.hud.say("Loaded. Now deliver")
                else:
                    pay = int(math.dist(pick,drop)*3)+100
                    if kind=="taxi" and h.name=="Chris": pay = int(pay*1.5)
                    g.data["cash"] += pay; self.job = None; g.save(); g.hud.say(f"Delivered  +${pay}")
        self.label.text = text
