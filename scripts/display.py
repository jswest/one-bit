from inky.auto import auto
from PIL import Image

img = Image.open("./temp/processed.png")

inky_display = auto(verbose=True)
inky_display.set_image(img)
inky_display.show()
