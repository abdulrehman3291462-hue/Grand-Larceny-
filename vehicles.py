import time as clock
import math
from ursina import Entity, Vec3, camera, color, held_keys, mouse, time, lerp, clamp, destroy
import world, shapes
from world import rgb

#        top speed, accel, turn, radius, camera distance
SPECS = {"car":(26,14,90,1.3,9), "bike":(32,20,120,.7,7), "tank":(10,8,60,1.8,11), "plane":(38,12,70,1.5,14), "heli":(28,14,75,1.6,14), "boat":(28,14,75,1.5,11)}

# name: body style, colour, top speed, acceleration
MODELS = {"Vortana Reef GT":("sport",(255,90,170),34,18), "Calder Brute":("muscle",(120,40,160),30,19),
 "Marlow Regent":("sedan",(150,100,60),24,11), "Oxhide Mudder":("pickup",(200,60,40),23,11),
 "Summit Warden":("suv",(30,60,50),25,12), "Dulce Slowtide":("low",(40,180,190),21,9),
 "Sunfin Breeze":("open",(250,220,60),29,14), "Haulwell Boxer":("van",(235,235,240),20,8),
 "Tidewater Cab":("sedan",(255,190,0),25,12), "Gator Hopper":("buggy",(90,190,60),27,17),
 "Kestrel Dart":("bike",(30,120,255),36,24), "Ironback Drifter":("bike",(20,20,25),28,16)}
#        width, body height, length, cabin height, cabin length, cabin z, wheel size
STYLES = {"sport":(2.1,.45,4.4,.45,1.6,-.3,.75), "muscle":(2.2,.65,4.6,.5,1.7,-.7,.9),
 "sedan":(2,.6,4.4,.65,2.2,-.2,.8), "pickup":(2.2,.7,5,.85,1.4,.6,1.1), "suv":(2.2,.8,4.4,.85,3,-.5,1),
 "low":(2.1,.45,5,.45,2,-.3,.55), "open":(2,.5,4.3,.25,.15,.5,.75), "van":(2.2,.9,4.8,1.2,3.8,-.4,.8),
 "buggy":(1.8,.35,3,.7,.2,-.6,1.3)}

def box(p,pos,scale,col,model="cube"):
    return Entity(parent=p,model=model,position=pos,scale=scale,color=col)

class Vehicle(Entity):
    def __init__(self, kind, x, z, col, police=False, model=None):
        super().__init__(position=(x,0,z))
        self.model_name, self.stats = model, None
        style = None
        if model:
            style, c, top, acc = MODELS[model]
            col, self.stats = rgb(*c), (top,acc)
            if style=="bike": kind = "bike"
        self.kind, self.speed = kind, 0
        self.vel, self.fall = Vec3(0,0,0), 0
        if kind!="boat": Entity(parent=self, model="circle", rotation_x=90, y=.08, scale=(3,5) if kind!="bike" else (1,2.6), color=rgb(0,0,0,90))
        self.fuel, self.locked, self.driver = 100, False, False
        dark, glass = rgb(25,25,30), rgb(110,180,220)
        wheels = []
        if kind=="car" and not style: style = "sedan" if police or col[1]>.5 else "sport"
        file = "police" if police and kind=="car" else {"sport":"sedan-sports","muscle":"race","sedan":"sedan",
               "pickup":"truck","suv":"suv","van":"van"}.get(style, kind if not style else style)
        if model=="Tidewater Cab": file = "taxi"
        if shapes.load(self, file, SPECS[kind][3]*3.4):
            if kind=="heli": self.rotor = box(self,(0,2.6,0),(8,.08,.35),dark)
        elif style in STYLES:
            w,bh,l,ch,cl,cz,ws = STYLES[style]
            base = ws*.4
            def mesh(m,c): Entity(parent=self, model=m, color=c, double_sided=True)
            mesh(shapes.body_mesh("wedge" if style in ("sport","muscle","open","low") else "boxy", w,bh+.15,l,base), col)
            if style!="open":
                mesh(shapes.cabin_mesh(w*.92,ch,cl,cz,base+bh*.85), glass)
                box(self,(0,base+bh*.85+ch,cz-.05),(w*.66,.07,cl*.45),col)
            else: mesh(shapes.cabin_mesh(w*.9,.4,.3,cz,base+bh*.85), glass)
            if style=="pickup":
                for side in (-1,1): box(self,(side*w*.42,base+bh+.3,-1.5),(.12,.4,1.9),col)
            if style in ("sport","muscle"): box(self,(0,base+bh+.3,-l*.46),(w*.9,.08,.35),col)
            for side in (-.6,.6):
                box(self,(side,base+bh*.45,l/2),(.45,.14,.06),color.white); box(self,(side,base+bh*.75,-l/2),(.5,.14,.06),color.red)
            for a in (-1,1):
                for b in (-1,1):
                    box(self,(a*w*.47,ws*.5,b*l*.32),(.4,ws,ws),dark,"sphere")
                    box(self,(a*w*.57,ws*.5,b*l*.32),(.12,ws*.55,ws*.55),rgb(200,205,215),"sphere")
        elif kind=="heli":
            box(self,(0,1.3,0),(1.8,1.6,3),col); box(self,(0,1.5,1.3),(1.6,1,.8),glass)
            box(self,(0,1.5,-2.8),(.35,.35,3),col); box(self,(0,2,-4.2),(.1,1.2,.5),col)
            for s in (-.9,.9): box(self,(s,.2,0),(.15,.15,3),dark)
            self.rotor = box(self,(0,2.3,0),(8,.08,.35),dark)
        elif kind=="boat":
            box(self,(0,.3,0),(2.2,.7,4),col); box(self,(0,.3,2.3),(1.4,.6,1),col)
            box(self,(0,.95,.5),(1.8,.6,.1),glass); box(self,(0,.7,-2.1),(.6,.8,.4),dark)
        elif kind=="car":
            box(self,(0,.6,0),(2,.55,4.2),col); box(self,(0,1.1,-.3),(1.8,.55,1.9),glass)
            box(self,(0,1.42,-.3),(1.82,.12,1.7),col)
            wheels = [(a,.4,b) for a in (-1,1) for b in (-1.4,1.4)]
        elif kind=="bike":
            box(self,(0,.65,0),(.3,.4,1.5),col); box(self,(0,1.05,.65),(.9,.1,.1),dark)
            wheels = [(0,.4,-.85),(0,.4,.85)]
        elif kind=="tank":
            box(self,(0,.9,0),(3,1,4.5),col); box(self,(0,1.7,-.3),(1.8,.7,2),col)
            box(self,(0,1.75,2),(.3,.3,3.2),dark)
            for s in (-1.6,1.6): box(self,(s,.5,0),(.6,.9,4.8),dark)
        else:
            box(self,(0,1.3,0),(1.1,1.1,5),col); box(self,(0,1.4,.2),(9,.15,1.3),col)
            box(self,(0,1.6,-2.3),(3,.12,.7),col); box(self,(0,2.2,-2.3),(.12,1.3,.8),col)
            box(self,(0,1.9,1),(.8,.5,1.2),glass)
            wheels = [(-.7,.4,.8),(.7,.4,.8),(0,.4,-2)]
        d = STYLES[style][6] if style in STYLES else (.6 if kind=="plane" else .8)
        for w in wheels: box(self,w,(.35,d,d),dark,"sphere")
        if police:
            box(self,(-.35,1.6,-.3),(.6,.2,.3),color.red); box(self,(.35,1.6,-.3),(.6,.2,.3),color.blue)

    def forward(self):
        r = math.radians(self.rotation_y)
        return Vec3(math.sin(r),0,math.cos(r))

    def fly_or_sail(self):
        dt = min(time.dt,.05)
        boat = self.kind=="boat"
        powered = self.fuel>0
        gas = (held_keys["w"]-held_keys["s"]) if powered else 0
        self.speed = clamp(self.speed+gas*14*dt, -6, 28)*(1-dt*(.6 if not gas else .1))
        self.rotation_y += (held_keys["d"]-held_keys["a"])*(clamp(self.speed/6,-1,1) if boat else 1)*75*dt
        self.fuel = max(0,self.fuel-(abs(self.speed)*.05+(0 if boat else .4))*dt)
        self.vel = lerp(self.vel, self.forward()*self.speed, min(1,(1.2 if boat else 2)*dt))
        n = self.position+self.vel*dt
        y = self.y
        if boat:
            y = math.sin(clock.time()*2+self.x)*.12
            hit = n.z>-82 or n.z<-150 or abs(n.x)>78
        else:
            lift = held_keys["space"]-held_keys["control"] if powered else -1.5
            floor = 0 if world.water(n.x,n.z) else world.ground(n.x,n.z,y+.5)
            self.fall = lerp(self.fall, lift*10, min(1,3*dt))
            y = clamp(y+self.fall*dt, floor, 45)
            hit = world.blocked(n.x,n.z,y,1.6)
            self.rotation_x, self.rotation_z = self.speed*.5 if y>floor else 0, (held_keys["d"]-held_keys["a"])*8
        if hit:
            crash = self.vel.length()>12
            self.vel *= -.3; self.speed *= -.3; self.vel *= -.3; self.y = y
            return crash
        self.position = Vec3(n.x,y,n.z)
        return False

    def drive(self):
        if self.kind in ("heli","boat"): return self.fly_or_sail()
        """Returns True on a crash."""
        dt = min(time.dt,.05)
        top, acc, turn, rad, _ = SPECS[self.kind]
        if self.stats: top, acc = self.stats
        top *= getattr(self,"boost",1)
        gas = held_keys["w"]-held_keys["s"] if self.fuel>0 else 0
        self.fuel = max(0,self.fuel-abs(self.speed)*dt*(.14 if held_keys["shift"] else .08))
        if gas: self.speed += gas*acc*dt
        else: self.speed *= 1-dt*.7
        self.speed = clamp(self.speed,-top*.3,top*(1.3 if held_keys["shift"] else 1))
        steer = held_keys["d"]-held_keys["a"]
        grip = 1 if self.kind=="tank" else clamp(self.speed/8,-1,1)
        self.rotation_y += steer*turn*grip*dt
        if self.kind=="bike": self.rotation_z = lerp(self.rotation_z,steer*22,6*dt)
        y = self.y
        if self.kind=="plane":
            climb = (held_keys["space"] if self.speed>18 else 0) - (held_keys["control"] or self.speed<16)
            y = clamp(y+climb*12*dt,0,45)
            self.rotation_x = -climb*12 if y>0 else 0
        grip = 2.5 if held_keys["space"] else (9 if self.kind=="bike" else 6)
        self.vel = lerp(self.vel, self.forward()*self.speed, min(1,grip*dt))
        n = self.position+self.vel*dt
        outside = abs(world.local(n.x))>78 or abs(n.z)>78
        hit = (abs(world.local(n.x))>160 or abs(n.z)>160 or (outside and y<2)) or (not outside and world.blocked(n.x,n.z,y,rad)) or (y<1 and world.water(n.x,n.z))
        if hit:
            crash = abs(self.speed)>15
            self.speed *= -.3; self.y = y
            return crash
        self.position = Vec3(n.x,y,n.z)
        return False

    def follow(self, ctl):
        dt = min(time.dt,.05)
        if mouse.locked and abs(mouse.velocity[0])+abs(mouse.velocity[1])>.002:
            ctl.yaw += mouse.velocity[0]*90
            ctl.pitch = clamp(ctl.pitch-mouse.velocity[1]*70,0,55)
        else: ctl.yaw += ((self.rotation_y-ctl.yaw+180)%360-180)*min(1,3*dt)
        dist = SPECS[self.kind][4]
        f, p = ctl.forward(), math.radians(ctl.pitch)
        pivot = self.position+Vec3(0,2.2,0)
        want = pivot-f*(dist*math.cos(p))+Vec3(0,dist*math.sin(p),0)
        best = pivot
        for i in range(1,16):
            q = lerp(pivot,want,i/15)
            if abs(world.local(q.x))<78 and abs(q.z)<78 and world.blocked(q.x,q.z,q.y,.2): break
            best = q
        camera.position, camera.rotation = best, (ctl.pitch,ctl.yaw,0)
        camera.fov = lerp(camera.fov, 75+abs(self.speed)*.6, 4*dt)

def boom(pos):
    e = Entity(model="sphere", position=pos+Vec3(0,1,0), scale=1, color=rgb(255,140,20,200))
    e.animate_scale(8,.4); destroy(e,delay=.45)

def spawn_all():
    fleet = [Vehicle("car",-24,-38,rgb(255,90,170)), Vehicle("bike",-36,-36,rgb(230,40,40)),
            Vehicle("car",37.8,28,rgb(150,100,60)), Vehicle("bike",22,10,rgb(40,120,255)),
            Vehicle("car",-8,-12,rgb(240,240,240)), Vehicle("tank",55,40,rgb(85,110,60)),
            Vehicle("plane",-20,68,rgb(230,230,240))]
    fleet[-1].rotation_y = 90
    spots = [(-45,-45),(-15,-40),(15,-40),(45,-45),(-53,-12),(53,-12),(-53,37),(53,37),(-30,60),(10,62),(28,-12),(-35,12)]
    for name,(x,z) in zip(MODELS,spots):
        fleet.append(Vehicle("car",x,z,color.white,model=name))
    fleet += [Vehicle("heli",0,-45,rgb(220,60,60)), Vehicle("boat",6,-84,color.white),
              Vehicle("boat",-25,-88,rgb(255,120,40)), Vehicle("boat",35,-92,rgb(60,120,230))]
    return fleet
