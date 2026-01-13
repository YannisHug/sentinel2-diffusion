import glob
import os
from datetime import datetime

# Racine du projet
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "."))

# GEE Project
PROJECT_ID = "geomonitor-458910"
COLLECTION_ID = "COPERNICUS/S2_SR_HARMONIZED"
TARGET_TILE_ID = "31TFJ"  # Only keep Sentinel-2 images from this tile

# Studied bands
BANDS = ['B2', 'B3', 'B4', 'B8', 'SCL']

WATER_RATIO_THRESHOLD = 0.4
CLOUD_RATIO_THRESHOLD = 0.01

# Clouds masking
ESA_MASK_IDS = [1, 2, 3, 7, 8, 9, 10, 11]  # ESA SCL classes: cloud high probability, cirrus, snow

# Data
DATA_DIR = os.path.join(ROOT_DIR, "data")
S2_DIR = os.path.join(DATA_DIR, "s2")
SCALE = 10

# Data dowloading processing
PAUSE_SECONDS = 1

