"""Many pictures on one sheet, with their names:  python 6_code/tools/contact_sheet.py out.jpg <columns> <width of one> pictures..."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import folders          # it understands *.jpg on Windows too
from PIL import Image, ImageDraw; o, n, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); F = sys.argv[4:]; I = [Image.open(f).convert('RGB') for f in F]; h = max(round(i.height*w/i.width) for i in I); W = Image.new('RGB', (n*w, -(-len(I)//n)*h)); d = ImageDraw.Draw(W)
for k, (f, i) in enumerate(zip(F, I)): W.paste(i.resize((w, round(i.height*w/i.width))), (k % n*w, k//n*h)); d.text((k % n*w+6, k//n*h+4), os.path.splitext(os.path.basename(f))[0], fill=(255, 255, 0))
W.save(o, quality=88); print(W.size)
