from datetime import timedelta

import ee
import geemap
import time
import logging


import os
from glob import glob

import numpy as np
import rasterio
from dotenv import load_dotenv
from config import *


# === Initialisation du logger pour ce module ===
logger = logging.getLogger(__name__)


def get_image_collection(geometry, start_date):
    """
    Récupère une collection d’images Sentinel-2 depuis Google Earth Engine (GEE), 
    filtrée selon plusieurs critères de qualité et de localisation.

    Paramètres
    ----------
    geometry : ee.Geometry
        La géométrie (zone d’intérêt) utilisée pour restreindre la collection d’images.
    mgrs_tile : str
        L’identifiant du carreau MGRS (Military Grid Reference System) correspondant 
        à la tuile Sentinel-2 souhaitée.
    start_date : datetime
        La date de début de recherche des images. La date de fin est fixée à la date actuelle.

    Étapes de filtrage appliquées
    -----------------------------
    - Filtre sur la tuile Sentinel-2 (`MGRS_TILE`).
    - Filtre spatial : seules les images couvrant `geometry` sont conservées.
    - Filtre temporel : entre `start_date` et aujourd’hui (`datetime.now()`).
    - Filtre de qualité : exclusion des images dont la couverture nuageuse 
      (`CLOUDY_PIXEL_PERCENTAGE`) dépasse 80%.
    - Tri croissant selon la date d’acquisition (`system:time_start`).

    Retour
    ------
    ee.ImageCollection
        La collection d’images Sentinel-2 répondant aux critères de sélection.
    """
    return (
        ee.ImageCollection(COLLECTION_ID)
        .filterBounds(geometry)
        .filter(ee.Filter.date(start_date.strftime('%Y-%m-%d'), datetime.now().strftime('%Y-%m-%d')))
        .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 5))
        .sort('system:time_start')
    )


def export_image_by_bands(image, safe_id, bands, bands_name):
    """
    Exporte une image Sentinel-2 depuis Google Earth Engine (GEE) vers un fichier GeoTIFF,
    en sélectionnant uniquement certaines bandes spectrales.

    Paramètres
    ----------
    image : ee.Image
        L’image Sentinel-2 à exporter.
    safe_id : str
        Identifiant unique de la scène (extrait du nom SAFE) utilisé pour nommer le fichier de sortie.
    bands : list[str]
        Liste des bandes spectrales à extraire de l’image (ex. `["B2", "B3", "B4"]`).
    bands_name : str
        Nom du sous-dossier dans lequel les fichiers exportés seront enregistrés
        (ex. `"BGR"`, `"NIR"`, `"SWIR"`, etc.).

    Fonctionnement
    --------------
    - Vérifie si l’image a déjà été exportée (en cherchant un fichier existant avec le même identifiant).
    - Si elle existe déjà → log et skip l’export.
    - Sinon :
        - Crée le dossier de sortie s’il n’existe pas.
        - Exporte l’image via `geemap.ee_export_image` en un seul fichier GeoTIFF multibande.
        - Force la résolution à 10 mètres (`SCALE`).
    - Gère les erreurs éventuelles avec un log en niveau ERROR.

    Sortie
    ------
    None
        L’image est écrite sur disque dans `S2_DIR/<bands_name>/<safe_id>.tif`.
    """
    out_dir = os.path.join(S2_DIR, bands_name)
    os.makedirs(out_dir, exist_ok=True)
    
    exported_ids = {f.replace('.tif', '') for f in os.listdir(S2_DIR) if f.endswith('.tif')}
    
    if safe_id in exported_ids:
        logger.info(f"Image {safe_id} already exported. Skipping.")
        return
    
    out_path = os.path.join(out_dir, f"{safe_id}.tif")

    try:
        geemap.ee_export_image(
            image.select(bands),
            scale=SCALE, # Force l'échelle à 10m
            filename=out_path,
            file_per_band=False
        )
        logger.info(f"Export completed for {safe_id}.")
    except Exception as e:
        logger.error(f"Error exporting image {safe_id}: {e}", exc_info=True)


def export_images(clipping_geom, latest_date):
    """
    Exporte toutes les images Sentinel-2 d’une zone et d’une tuile MGRS données,
    à partir d’une date spécifiée, en générant des fichiers GeoTIFF par groupe de bandes.

    Paramètres
    ----------
    clipping_geom : ee.Geometry
        La géométrie (zone d’intérêt) utilisée pour découper les images (clip).
    clipping_mgrs : str
        Identifiant de la tuile MGRS Sentinel-2 (ex. "31TCJ").
    latest_date : datetime
        Date minimale des images à rechercher. La période considérée va de cette date jusqu’à aujourd’hui.

    Fonctionnement
    --------------
    - Récupère la collection Sentinel-2 filtrée via `get_image_collection`.
    - Récupère le nombre d’images disponibles.
        - Si aucune image → log et retour immédiat.
        - Sinon, log du nombre d’images.
    - Pour chaque image de la collection :
        - Génère un identifiant unique (`safe_id`).
        - Applique un clip à la géométrie (`clipping_geom`).
        - Exporte l’image pour différents groupes de bandes :
            * `BGR` (bandes visibles),
            * `SCL` (classification des pixels),
            * `SWIR` (infrarouge à ondes courtes),
            * `NIR` (infrarouge proche).
        - Entre chaque export, effectue une pause (`PAUSE_SECONDS`) pour éviter une surcharge des appels Earth Engine.

    Retour
    ------
    None
        Les fichiers sont enregistrés sur disque dans les sous-dossiers correspondants
        de `PRE_PROCESSED_FAGNAKO_DIR`.
    """
    collection = get_image_collection(clipping_geom, latest_date)
    try:
        collection_size = collection.size().getInfo()
    except ee.ee_exception.EEException as e:
        logger.warning(f"Erreur Earth Engine (size) : {str(e)}. Retourne collection vide.")
        collection_size = 0

    if collection_size == 0:
        logger.info(
            f"No images found in the collection starting from date: {latest_date.strftime('%Y-%m-%d')}."
        )
        return
    else:
        logger.info(f"{collection_size} images found in the collection.")

    image_list = collection.toList(collection.size())
    image_ids = ee.List(image_list.map(lambda img: ee.Image(img).id())).getInfo()

    for i, image_id in enumerate(image_ids):

        safe_id = image_id.replace('/', '_')

        logger.info(f"Exporting image {safe_id}")
        image = ee.Image(image_list.get(i)).clip(clipping_geom)

        export_image_by_bands(image, safe_id, BANDS, "TARGET")
        time.sleep(PAUSE_SECONDS)

import os
import numpy as np
import rasterio
from rasterio.transform import Affine

def export_rgb_patches_single_dir(
    geotiff_path,
    output_dir,
    patch_size=64,
    stride=64,
    min_valid_ratio=0.95,
    start_count=0
):
    """
    Découpe une image GeoTIFF RGB en patches et les sauvegarde en .npy et GeoTIFF.
    Filtrage sur nuages et zones d'eau.
    """
    patch_count = start_count
    os.makedirs(output_dir, exist_ok=True)

    with rasterio.open(geotiff_path) as src:
        # Lecture des bandes RGB (B4, B3, B2)
        img = src.read([3, 2, 1])  # (C, H, W)
        img = np.transpose(img, (1, 2, 0))  # (H, W, 3)

        # NDWI pour filtrage eau
        g = src.read(2)/10000.0
        nir = src.read(4)/10000.0
        ndwi = (g - nir) / (g + nir + 1e-6)

        # SCL pour filtrage nuages
        scl = src.read(5)

        H, W, _ = img.shape

        for y in range(0, H - patch_size + 1, stride):
            for x in range(0, W - patch_size + 1, stride):
                patch = img[y:y + patch_size, x:x + patch_size]
                patch_ndwi = ndwi[y:y + patch_size, x:x + patch_size]
                patch_scl = scl[y:y + patch_size, x:x + patch_size]

                # Filtrage nuages
                cloud_mask = np.isin(patch_scl, ESA_MASK_IDS)
                if cloud_mask.mean() > CLOUD_RATIO_THRESHOLD:
                    continue

                # Filtrage eau
                water_mask = patch_ndwi > 0.2
                if water_mask.mean() > WATER_RATIO_THRESHOLD:
                    continue

                # Pixels valides
                valid_mask = np.any(patch > 0, axis=-1)
                if valid_mask.mean() < min_valid_ratio:
                    continue

                # --- Sauvegarde en .npy ---
                patch_filename_npy = os.path.join(output_dir, f"patch_{patch_count:06d}.npy")
                np.save(patch_filename_npy, patch.astype(np.uint16))

                patch_count += 1

    return patch_count



def export_all_patches_single_dir(
    img_dir="data/s2/TARGET",
    output_dir="data/s2/patches_64",
    patch_size=64,
    stride=64,
    min_valid_ratio=0.98
):
    """
    Parcourt tous les fichiers .tif d'un dossier img_dir et exporte tous les patches dim*dim
    dans un seul dossier, en évitant les bords partiels.
    """

    os.makedirs(output_dir, exist_ok=True)
    from glob import glob

    tif_files = sorted(glob(os.path.join(img_dir, "*.tif")))

    if len(tif_files) == 0:
        logging.warning(f"Aucun fichier .tif trouvé dans {img_dir}")
        return

    logging.info(f"{len(tif_files)} fichiers trouvés dans {img_dir}")

    total_patches = 0

    for tif_path in tif_files:
        image_name = os.path.splitext(os.path.basename(tif_path))[0]
        logging.info(f"Traitement : {image_name}")

        total_patches = export_rgb_patches_single_dir(
            geotiff_path=tif_path,
            output_dir=output_dir,
            patch_size=patch_size,
            stride=stride,
            min_valid_ratio=min_valid_ratio,
            start_count=total_patches
        )

    logging.info(f"Total patches générés : {total_patches}")


if __name__ == "__main__":
    ee.Initialize(project=PROJECT_ID)

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    # Définir une zone plus grande autour de Brest (vers le nord pour inclure forêt)
    #lon_center, lat_center = -4.5, 48.39

    #delta_lon = 0.06  # ~6 km est-ouest
    #delta_lat_south = 0.045  # ~5 km au sud
    #delta_lat_north = 0.09  # ~10 km au nord pour inclure forêt

    #clipping_geom = ee.Geometry.Rectangle([
    #    lon_center - delta_lon, lat_center - delta_lat_south,
    #    lon_center + delta_lon, lat_center + delta_lat_north
    #])

    #latest_date = datetime(2018, 1, 1)
    #logging.info(f"Latest export date: {latest_date.strftime('%Y-%m-%d')}")
    #export_images(clipping_geom, latest_date)

    export_all_patches_single_dir(
        img_dir="data/s2/TARGET",
        output_dir="data/s2/patches_64",
        patch_size=64,
        stride=32,
        min_valid_ratio=0.95
    )



