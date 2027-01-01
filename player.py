import math, random
from ursina import Entity, Vec3, camera, color, held_keys, mouse, time, lerp, clamp
import world, shapes
from world import rgb
from textures import tex

HAIR = {"Brown Crop":rgb(100,60,35), "Black Bob":rgb(25,20,30), "Blonde Fade":rgb(230,195,90),
        "Pink Spikes":rgb(255,60,160), "Blue Cap":rgb(40,90,220)}
OUTFITS = {"Floral":(rgb(240,90,70),rgb(60,80,120)), "Neon":(rgb(255,40,170),rgb(30,30,40)),
           "Vice Suit":(rgb(240,240,245),rgb(225,225,235)), "Night Ops":(rgb(35,35,45),rgb(25,25,30))}
WATCH = {"Gold":rgb(255,200,30), "Silver":rgb(200,210,225), "Ruby":rgb(220,20,60)}

class Character(Entity):
    def __init__(self, name, look, pos):
        super().__init__(position=(pos[0],0,pos[1]))
        self.name, self.look = name, look
        self.body = Entity(parent=self)
        Entity(parent=self, model="circle", rotation_x=90, y=.07, scale=1, color=rgb(0,0,0,90))
        def part(parent,pos,scale,col=color.white,t="fabric",model="cube"):
            return Entity(parent=parent,model=shapes.taper() if model=="cube" else model,double_sided=True,position=pos,scale=scale,color=col,texture=tex(t))
        skin = rgb(190,135,100) if name=="Chris" else rgb(225,170,135)
        self.hips = part(self.body,(0,.95,0),(.45,.2,.28))
        self.torso = part(self.body,(0,1.35,0),(.55 if name=="Chris" else .46,.65,.3))
        self.head = part(self.body,(0,1.92,0),.38,skin,"skin","sphere")
        self.hair = [part(self.body,(0,2.08,-.02),(.4,.16,.4),t="hair"),
                     part(self.body,(0,1.92,-.17),(.4,.34,.1),t="hair")]
        self.legs, self.arms, self.shins, self.sleeves = [], [], [], []
        for s in (-1,1):
            leg = Entity(parent=self.body, position=(s*.13,.92,0))
            self.shins.append(part(leg,(0,-.42,0),(.18,.82,.2)))
            part(leg,(0,-.86,.06),(.2,.12,.32),rgb(40,40,45))
            arm = Entity(parent=self.body, position=(s*.37,1.62,0))
            self.sleeves.append(part(arm,(0,-.2,0),(.15,.42,.17)))
            part(arm,(0,-.55,0),(.12,.3,.13),skin,"skin"); part(arm,(0,-.75,0),.13,skin,"skin")
            self.legs.append(leg); self.arms.append(arm)
        self.watch = part(self.arms[0],(0,-.66,0),(.16,.08,.17),t="watch")
        self.phase = 0
        self.broken, self.wet, self.impact = False, 0, 0
        self.apply_look()

    def apply_look(self):
        top, pants = OUTFITS[self.look["outfit"]]
        for e in [self.torso]+self.sleeves: e.color = top
        for e in [self.hips]+self.shins: e.color = pants
        style = self.look["hair"]
        for e in self.hair: e.color = HAIR[style]
        self.hair[0].scale = (.3,.34,.3) if "Spikes" in style else (.44,.14,.55 if "Cap" in style else .42)
        self.hair[1].enabled = style not in ("Blonde Fade","Blue Cap")
        self.watch.color = WATCH[self.look["watch"]]

    def animate(self, speed, pose=None):
        self.phase += time.dt*speed*1.7
        swing = math.sin(self.phase)*min(speed*7,55)
        for i,s in enumerate((1,-1)):
            self.legs[i].rotation_x, self.arms[i].rotation_x = swing*s, -swing*s*.8
        self.body.rotation_x, self.body.y = min(speed,9), math.sin(self.phase)*.02 if speed>.2 else math.sin(self.phase+self.idle())*.01
        if pose=="slide":
            self.body.rotation_x, self.body.y = -55, -.25
            for leg in self.legs: leg.rotation_x = -40
        if pose=="vault":
            self.body.rotation_x = 45
            for leg in self.legs: leg.rotation_z = 45
        else:
            for leg in self.legs: leg.rotation_z = 0

    def idle(self):
        self.phase += time.dt*2
        return 0

def turn(cur, target, k):
    return cur + ((target-cur+180)%360-180)*min(1,k)

class Controller:
    def __init__(self, hero):
        self.yaw, self.pitch, self.side = 0, 15, 1
        self.flash = Entity(model="circle", rotation_x=90, scale=5, color=rgb(255,245,190,70), enabled=False)
        self.set(hero)

    def set(self, hero):
        self.hero = hero
        self.vel, self.vy, self.dip, self.slide, self.vault = Vec3(0,0,0), 0, 0, 0, None
        self.ctrl_was, self.stamina = False, 100
        self.swimming = False

    def forward(self):
        r = math.radians(self.yaw)
        return Vec3(math.sin(r),0,math.cos(r))

    def jump(self):
        h = self.hero
        if h.broken or self.swimming or self.vault or h.y>world.ground(h.x,h.z,h.y)+.05: return
        r = math.radians(h.rotation_y); f = Vec3(math.sin(r),0,math.cos(r))
        near = h.position+f*1.0
        low = any(abs(near.x-x)<hx+.3 and abs(near.z-z)<hz+.3 and ht<=1.3 for x,z,hx,hz,ht in world.boxes)
        end = h.position+f*2.6
        if low and not world.blocked(end.x,end.z):
            self.vault = [0, Vec3(*h.position), end, .35 if h.name=="Elena" else .5]
        else: self.vy = 7

    def update(self):
        h, dt = self.hero, min(time.dt,.05)
        if mouse.locked:
            self.yaw += mouse.velocity[0]*90
            self.pitch = clamp(self.pitch-mouse.velocity[1]*70,-15,55)
        f = self.forward(); right = Vec3(f.z,0,-f.x)
        wish = f*(held_keys["w"]-held_keys["s"]) + right*(held_keys["d"]-held_keys["a"])
        if wish.length(): wish = wish.normalized()
        sprint = held_keys["shift"] and wish.length()>0 and self.stamina>1 and not h.broken
        ctrl = bool(held_keys["control"])
        if ctrl and not self.ctrl_was and sprint:
            self.slide = .9 if h.name=="Chris" else .65
        self.ctrl_was = ctrl
        self.stamina = clamp(self.stamina+(-12 if sprint else 15)*dt,0,100)
        speed = 9 if sprint else 2.5 if ctrl else 5
        if h.broken: speed = 2.2
        if self.swimming:
            speed = 4.5 if sprint else 2.8; accel = None
            self.stamina = clamp(self.stamina-19*dt,0,100) if wish.length() else self.stamina
        accel = (8 if h.name=="Chris" else 6) if sprint else (9 if h.name=="Chris" else 12)
        pose = None
        if self.vault:
            v = self.vault; v[0] += dt/v[3]; t = min(v[0],1)
            h.position = lerp(v[1],v[2],t); h.y = v[1].y+math.sin(t*math.pi)*1.4; pose = "vault"
            if t>=1: self.vault = None; h.y = v[1].y; self.dip = .15
        else:
            if self.slide>0:
                self.slide -= dt; self.vel *= 1-dt*.8; pose = "slide"
            else: self.vel = lerp(self.vel, wish*speed, min(1,(2 if self.swimming else accel)*dt))
            for axis in (Vec3(1,0,0), Vec3(0,0,1)):
                n = h.position + Vec3(self.vel.x*axis.x,0,self.vel.z*axis.z)*dt
                if not world.blocked(n.x,n.z,h.y): h.position = n
            wet = world.water(h.x,h.z)
            floor = -1.1 if wet else world.ground(h.x,h.z,h.y+.1)
            self.vy -= 20*dt; h.y += self.vy*dt
            self.swimming = wet and h.y<=-.6
            if h.y<=floor:
                if self.vy<-5: self.dip = .3
                if not wet: h.impact = -self.vy
                h.y, self.vy = floor, 0
        flat = math.hypot(self.vel.x,self.vel.z)
        if flat>.3:
            old = h.rotation_y
            h.rotation_y = turn(old, math.degrees(math.atan2(self.vel.x,self.vel.z)), 10*dt)
            h.body.rotation_z = lerp(h.body.rotation_z, clamp((h.rotation_y-old)*-4,-15,15), 8*dt)
        h.animate(flat,pose)
        if self.swimming:
            h.body.rotation_x = 65 if flat>.5 else 15
            for i,a in enumerate(h.arms): a.rotation_x = (h.phase*90+i*180)%360
            h.y = -1.1+math.sin(h.phase*2)*.08
        elif h.broken:
            h.body.rotation_z = math.sin(h.phase)*9; h.legs[0].rotation_x *= .15
        self.dip = lerp(self.dip,0,6*dt)
        self.flash.position = h.position+f*4; self.flash.y = .08
        self.place_camera(dt, sprint)

    def camera_target(self, hero):
        f = self.forward(); right = Vec3(f.z,0,-f.x)
        pivot = hero.position+Vec3(0,1.8-self.dip,0)
        p = math.radians(self.pitch)
        want = pivot - f*(5.5*math.cos(p)) + Vec3(0,5.5*math.sin(p),0) + right*(.8*self.side)
        best = pivot
        for i in range(1,21):      # spring arm: stop before walls
            q = lerp(pivot,want,i/20)
            if world.blocked(q.x,q.z,q.y,.2) or q.y<.3: break
            best = q
        return best

    def place_camera(self, dt, sprint=False):
        camera.position = self.camera_target(self.hero)
        camera.rotation = (self.pitch,self.yaw,0)
        camera.fov = lerp(camera.fov, 90 if sprint else 75, min(1,6*dt))
