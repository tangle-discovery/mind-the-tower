# joins pictures into one sheet: python sheet.py out.jpg height a.jpg b.jpg ...
import sys; from PIL import Image
h=int(sys.argv[2]); ims=[Image.open(f).convert('RGB') for f in sys.argv[3:]]; ims=[m.resize((round(m.width*h/m.height),h),Image.LANCZOS) for m in ims]
o=Image.new('RGB',(sum(m.width for m in ims)+4*(len(ims)-1),h),(90,90,90)); x=0
for m in ims: o.paste(m,(x,0)); x+=m.width+4
o.save(sys.argv[1],quality=88)
