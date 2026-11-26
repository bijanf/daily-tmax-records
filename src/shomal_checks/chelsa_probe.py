import sys, time
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from rasterio.env import Env
URL = "/vsicurl/https://os.zhdk.cloud.switch.ch/chelsav2/GLOBAL/climatologies/1981-2010/bio/CHELSA_bio12_1981-2010_V.2.1.tif"
box = (48.3, 34.8, 56.8, 39.0)
t0 = time.time()
with Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="120"):
    with rasterio.open(URL) as r:
        print(r.profile)
        print("tags", r.tags(), r.tags(1))
        print("scales", r.scales, r.offsets, "blocks", r.block_shapes[:1])
        win = from_bounds(*box, r.transform).round_offsets().round_lengths()
        a = r.read(1, window=win)
        print("window", win, a.shape, a.dtype, a.min(), a.max(), f"{time.time() - t0:.0f} s")
        np.save(sys.argv[1], a)
        t = r.window_transform(win)
        print("transform", t)
