import os
import sys
import time
import logging
import geopandas as gpd
import atlite

# Configure logging to file and console
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("download_era5.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_RAW = os.path.join(BASE_DIR, "..", "data", "raw")
os.makedirs(DATA_RAW, exist_ok=True)

# 1. Bounding box coordinates for Tamil Nadu (+0.25 deg buffer)
# (Adjust if you load tn_gdf directly)
minx, maxx = 75.0, 81.0
miny, maxy = 8.0, 14.0
buffer = 0.25

x_slice = slice(minx - buffer, maxx + buffer)
y_slice = slice(miny - buffer, maxy + buffer)

YEAR = 2025
FEATURES = ["wind", "influx"]  # Exactly what Atlite needs for Wind + PV

logger.info(f"Starting ERA5 download pipeline for Year: {YEAR}")
logger.info(f"Bounds: Lon [{x_slice.start}, {x_slice.stop}], Lat [{y_slice.start}, {y_slice.stop}]")

# 2. Download Month-by-Month
for month in range(1, 13):
    time_str = f"{YEAR}-{month:02d}"
    out_file = os.path.join(DATA_RAW, f"era5-{time_str}-TN.nc")
    
    if os.path.exists(out_file):
        logger.info(f"Month {time_str} already exists at {out_file}. Skipping.")
        continue
    
    logger.info(f"===> Starting download for Month: {time_str}")
    
    success = False
    attempts = 0
    max_attempts = 10  # Retry on transient CDS errors
    
    while not success and attempts < max_attempts:
        attempts += 1
        try:
            cutout = atlite.Cutout(
                path=out_file,
                module="era5",
                x=x_slice,
                y=y_slice,
                time=time_str,
            )
            
            # Request strictly sequential to adhere to CDS queue rules
            cutout.prepare(
                features=FEATURES,
                concurrent_requests=False,
                show_progress=True
            )
            
            logger.info(f"Successfully finished and saved: {out_file}")
            success = True
            
        except Exception as e:
            logger.error(f"Error downloading {time_str} (Attempt {attempts}/{max_attempts}): {e}")
            if os.path.exists(out_file):
                os.remove(out_file)  # Clean up partial / corrupted file
            
            # Wait 5 minutes before retrying if CDS server was busy
            logger.info("Waiting 300 seconds before retrying...")
            time.sleep(300)

logger.info("All months finished successfully!")