# step = (who or None, x, z, objective, flags: chase ambush car bike tank plane, 1-5 = wanted stars)
MISSIONS = [
 ("Ocean Drive Inferno", 1500, [("Chris",-24,-38,"Grab the pink sports car","car"),
    ("Chris",30,20,"Race to Elena's safehouse","car"), ("Chris",-55,-62,"Rival crew! Lose them on the boardwalk","chase 2 car")]),
 ("Neon Wiretap", 2500, [("Elena",22,10,"Take the blue bike","bike"), ("Elena",-27,39,"Speed to the Neon Strip ladder","1"),
    ("Elena",-20,46,"Plant the tracker","2"), ("Elena",30,20,"ALARM! Escape home","3 chase")]),
 ("South Port Warzone", 4000, [("Chris",55,40,"Steal the army tank","tank"),
    ("Chris",60,58,"Smash the cash van convoy","3 tank ambush"), ("Chris",-30,-43,"Haul the cash home","chase 4")]),
 ("Penthouse Freefall", 4000, [("Elena",20,47,"Slip inside the penthouse",""), ("Elena",20,51,"Swipe the vault codes","3"),
    ("Elena",-20,68,"Sprint to the plane","plane 4 chase"), ("Elena",0,-70,"Fly over the pier","plane 4")]),
 ("The Southbound Vault", 10000, [("Chris",-10,28,"Chris: secure the perimeter",""),
    ("Elena",0,36,"Press C. Elena: crack the vault","3"), ("Chris",10,28,"Press C. Chris: hold the exit","ambush 4"),
    ("Elena",0,0,"Press C. Elena: run the take downtown","chase 5"), ("Elena",-36,-36,"Grab the red bike","bike 5")]),
 ("After Hours Mayhem", 15000, [(None,55,40,"Take the tank","tank 5"), (None,0,-55,"Blast through to the pier","tank 5 chase"),
    (None,0,-70,"Cartel ambush! Destroy them all","ambush 5"), (None,-30,-43,"Split the payout","")]),
]
# name: (reward, seconds, checkpoints)
SIDE = {
 "Street Race": (400, 45, [(-30,-50),(30,-50),(30,-5),(-30,-5)]),
 "Courier Run": (300, 40, [(0,-23),(55,58)]),
 "Stash Hunt": (600, 120, [(-72,70),(72,-30),(-53,12)]),
}
