from inky.auto import auto
from PIL import Image
import sys

display = auto(verbose=True)
with Image.open("./temp/processed.png") as img:
    pimg = Image.new("P", (1, 1))
    pimg.putpalette((255, 255, 255, 0, 0, 0, 255, 0, 0) + (0, 0, 0) * 252)
    img = img.convert("RGB").quantize(palette=pimg)
    display.set_image(img)
    display.show()
    sys.exit()
