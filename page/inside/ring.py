import math,json,sys
be=math.radians(43.04532)
def P(p,d,t):
    p=math.radians(p); x=-7.8-d*math.cos(be)+t*math.sin(be); r=1.6+d*math.sin(be)+t*math.cos(be); return [round(x,4),round(-math.sin(p)*r,4),round(math.cos(p)*r,4)]
def cam(eye,at,fov,size=.4,roll=None):
    p=math.radians(eye[0] if roll is None else roll); return {'u':9,'eye':P(*eye),'at':P(*at),'up':[0,-math.sin(p),math.cos(p)],'fov':fov,'size':size}
