"""Candidate days of real cloud for the wide shots: MODIS true colour (NASA GIBS, open) over the south Caspian, drawn as a
contact sheet to choose from by eye. python -I src/shomal_checks/gibs_sheet.py <out.jpg> <YYYY-MM-DD> ..."""
import io, sys, urllib.request
from PIL import Image, ImageDraw

URL = ("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0"
       "&LAYERS={layer}&STYLES=&FORMAT=image/jpeg&CRS=EPSG:4326&BBOX=35.0,48.5,38.6,55.5&WIDTH=560&HEIGHT=288&TIME={day}")
out, days = sys.argv[1], sys.argv[2:]
cols = 5
W, H = 560, 288
sheet = Image.new("RGB", (cols * W, -(-len(days) // cols) * (H + 22)), "white")
dr = ImageDraw.Draw(sheet)
for k, day in enumerate(days):
    for layer in ("MODIS_Terra_CorrectedReflectance_TrueColor", "MODIS_Aqua_CorrectedReflectance_TrueColor"):
        try:
            req = urllib.request.Request(URL.format(layer=layer, day=day), headers={"User-Agent": "daily-tmax-records/shomal (research reel)"})
            im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=120).read())).convert("RGB")
            break
        except Exception as e:  # noqa: BLE001
            im = Image.new("RGB", (W, H), "grey")
    x, y = (k % cols) * W, (k // cols) * (H + 22)
    sheet.paste(im, (x, y + 22))
    dr.text((x + 6, y + 4), f"{day} {'Terra' if 'Terra' in layer else 'Aqua'}", fill="black")
sheet.save(out, quality=88)
print("saved", out, len(days), "days")
