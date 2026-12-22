"""
Attending Metaphysician: matkinson@lincolninst.edu

Download GHSL Data

Rasterio: https://rasterio.readthedocs.io/en/stable/topics/vsi.html
Boto3 (to find dataset)

Reference: https://github.com/lucamaff/open-data-examples/blob/main/ghs-age/get-to-know-a-dataset.ipynb

Require:
- Bounding Box Coords
- Year
- Dataset (within GHSL)
- Resolution
"""

import rasterio
from rasterio.session import AWSSession
from rasterio.windows import from_bounds, Window
import boto3
import geopandas as gpd
import pandas as pd
from botocore import UNSIGNED
from botocore.config import Config
from pathlib import Path
from tqdm.auto import tqdm
from math import ceil, floor
import logging

logger = logging.getLogger(__name__)  # __name__ == ghsl4u.download

# GHSL S3 Reference
# s3://jrc-ghsl/
# {product}/          # ghs-built-s, ghs-pop, ghs-smod, ...
# {release}/        # r2022a, r2023a, r2025a, ...
# {crs}/          # 54009, 4326
# {resolution}/ # 10m | 100m | 1000m | 3ss | 30ss
# {epoch}/    # 1975, 2018, 2030, ...
# {file}.tif


def avail_ghsl_datasets() -> list[str]:
    """
    Collect and return all available datasets hosted by JRC on S3.

    Parameters
    ----------

    Returns
    --------
    prefices : list[str]
        List of dataset names.
    """

    # Location of the S3 bucket for this dataset
    bucket = "jrc-ghsl"

    # List the top level of the bucket using boto3. Because this is a public bucket, we don't need to sign requests.
    # Here we set the signature version to unsigned, which is required for public buckets.
    s3 = boto3.client("s3", config=Config(signature_version=UNSIGNED))

    # Print the items in the top-level prefixes
    prefices = []
    for item in s3.list_objects_v2(Bucket=bucket, Delimiter="/")["CommonPrefixes"]:
        prefices.append(item["Prefix"])
    return prefices


def ghsl_folder_parameters(dataset_name: str) -> dict:
    """
    Create lists of acceptable parameters/folder names from the GHSL s3 bucket and return as a dictionary.

    s3://jrc-ghsl/
        {product}/          # ghs-built-s, ghs-pop, ghs-smod, ...
            {release}/        # r2022a, r2023a, r2025a, ...
                {crs}/          # 54009, 4326
                    {resolution}/ # 10m | 100m | 1000m | 3ss | 30ss
                        {epoch}/    # 1975, 2018, 2030, ...
                            {file}.tif

    Parameters
    ----------
    dataset_name : str

    Returns
    -------
    ghsl_keys : dict
        Lists of all possible options for folder names.
    """

    params = {"product": [], "release": [], "crs": [], "resolution": [], "epoch": []}

    # List all file names in s3 bucket
    s3 = boto3.resource("s3", config=Config(signature_version=UNSIGNED))
    bucket = s3.Bucket("jrc-ghsl")  # type: ignore

    for obj in bucket.objects.filter(Prefix=dataset_name):
        p = [i for i in obj.key.split("/")]
        params["product"].append(p[0])
        params["release"].append(p[1])
        params["crs"].append(p[2])
        params["resolution"].append(p[3])
        params["epoch"].append(p[4])

    ghsl_keys = {}
    for k in params.keys():
        ghsl_keys[k] = set(params[k])
    del params

    return ghsl_keys


def ghsl_get_file_names(
    product: str,
    release: str = "r2025a",
    crs: str | int = 54009,
    resolution: str = "1000m",
    epoch: int = 2025,
) -> list[str]:
    """
    Get name of files that share the following parameters:
    - Product
    - Release
    - CRS
    - Resolution
    - Epoch


    Parameters
    ----------
    product : str
        Dataset identifier - ghsl-built-s, ghsl-age, ghsl-degurba etc.
    release : str
        Release identifier - r2025A, r2024a, etc.
    crs : str | int
        EPSG code (all numeric)
    resolution : str
        Spatial resolution for raster with 'm' or 'ss' as unit.
    epoch : int
        Year that the data represents

    Returns
    -------
    file_names : list[str]
        Full S3 file name
    """

    key = f"{product}/{release}/{crs}/{resolution}/{epoch}"
    file_names = []

    s3 = boto3.resource("s3", config=Config(signature_version=UNSIGNED))
    bucket = s3.Bucket("jrc-ghsl")  # type: ignore
    # List all file names in s3 bucket with shared params
    for obj in bucket.objects.filter(Prefix=key):
        file_names.append(obj.key)
    if not file_names:
        raise FileNotFoundError(f"No files found for '{key}'. Check input parameters.")
    return file_names


def check_ghsl_s3_path(ghsl_path: str) -> dict:
    """
    Test for existence of ghsl_path by returning metadata about the file.
    The nodata value is especially useful!

    Parameters
    ----------
    ghsl_path : str

    Returns
    -------
    metadata : dict
        Information about the selected file
    """
    metadata = {}
    # unsigned_env makes GDAL skip request signing for the public bucket
    with rasterio.Env(AWSSession(aws_unsigned=True)):
        with rasterio.open(ghsl_path) as src:
            # Metadata only
            metadata["File Name"] = "s3://jrc-ghsl/" + ghsl_path
            metadata["CRS"] = src.crs
            metadata["Size"] = src.width
            metadata["Height"] = src.height
            metadata["Number of Bands"] = (src.count,)
            metadata["dtype"] = src.dtypes[0]
            metadata["Resolution"] = src.res
            metadata["Bounds"] = src.bounds
            metadata["Overviews"] = src.overviews(
                1
            )  # confirms it's a COG with pyramids
            metadata["NoData Value"] = src.nodata

    return metadata


def make_bbx(
    polygon: str | Path | gpd.GeoDataFrame, crs: str | int = "ESRI:54009"
) -> list:
    """
    Take a polygon (parquet or shp or gpkg or geojson) and create a bounding box,
    returning the four coordinates in the coordinate reference system supplied.

    Parameters
    ----------
    polygon : str | Path | gpd.GeoDataFrame
        File path to a single polygon boundary file (or that file already read into geopandas).
    crs : str | int
        default= 54009, matches GHSL

    Returns
    -------
    bbx : list[float]
        List of two coordinates (four numbers) representing minx, miny, maxx, maxy

    Raises
    ------
    ValueError: unsupported file type for polygon
    TypeError: incorrect polygon parameter type
    """
    if isinstance(polygon, str):
        polygon = Path(polygon)
    if isinstance(polygon, Path):
        if polygon.suffix == ".parquet":
            poly = gpd.read_parquet(polygon)
        elif polygon.suffix in [".shp", ".gpkg", ".geojson"]:
            poly = gpd.read_file(polygon)
        else:
            raise ValueError("Unsupported polygon file type.")
    elif isinstance(polygon, gpd.GeoDataFrame):
        poly = polygon
    else:
        raise TypeError("polygon parameter MUST be str | Path | gpd.GeoDataFrame")

    poly = poly.to_crs(crs)
    bbx = list(poly.geometry.total_bounds)
    return bbx


def dwnld_ghsl(
    ghsl_pth: str | Path,
    op: str | Path,
    bbx: list[float | int] | None = None,
    polygon: str | Path | gpd.GeoDataFrame | None = None,
) -> None:
    """
    Take a full s3 bucket file path and download section intersection bounding box.
    Output always contains the bbx or polygon - it will be exactly the same or larger.

    Parameters
    ----------
    ghsl_pth : str | Path
        Location of file in s3 bucket
    op : str | Path
        Where to write out to
    bbx : list[int | float] | None
        List of coordinates noting the bounding box. MUST BE IN THE SAME CRS AS the data in ghsl_pth.
    polygon : str | Path | gpd.GeoDataFrame | None
        File path to a single polygon boundary file (or that file already read into geopandas).


    Returns
    -------
    None

    Raises
    ------
    TypeError
        Neither bbx or polygon parameters were provided.
    WindowError
        a point or horizontal/vertical line gives zero area for the bounding box.
    """
    m = check_ghsl_s3_path(str(ghsl_pth))
    if bbx is None:
        if polygon is not None:
            bbx = make_bbx(polygon, crs=m["CRS"])
            logger.debug(bbx)
        else:
            raise TypeError("You must include bbx or polygon - both were set to None.")
    else:
        if polygon is not None:
            logger.warning(
                "Two options given for bounding geometry - defaulting to bounding box. Polygon will not be used."
            )

    # unsigned_env makes GDAL skip request signing for the public bucket
    with rasterio.Env(AWSSession(aws_unsigned=True)):
        with rasterio.open(ghsl_pth) as src:
            # turn map boundaries (projected) into pixel bounds (starts at 0,0)
            win = from_bounds(*bbx, transform=src.transform).round(ndigits=6)
            col_end = ceil(win.col_off + win.width)
            row_end = ceil(win.row_off + win.height)
            new_col_off = floor(win.col_off)
            new_row_off = floor(win.row_off)
            width = col_end - new_col_off
            height = row_end - new_row_off
            win = Window(new_col_off, new_row_off, width, height)  # type: ignore

            # make sure boundaries of window are within raster
            if win != win.intersection(Window(0, 0, src.width, src.height)):  # type: ignore
                win = win.intersection(Window(0, 0, src.width, src.height))  # type: ignore
                logger.warning(
                    "Your bounding box has been modified to not go past the boundaries of the raster."
                )
            # read just data in pixel window from source
            data = src.read(1, window=win)
            with rasterio.open(
                op,
                "w",
                driver="GTiff",
                height=data.shape[0],
                width=data.shape[1],
                dtype=src.dtypes[0],  # same as data.dtype
                count=1,
                crs=src.crs,
                # transform takes from pixel to map space
                transform=rasterio.windows.transform(win, src.transform),  # type: ignore
                nodata=m["NoData Value"],
            ) as dst:
                dst.write(
                    data, 1
                )  # does not need window, window is in src pixel space.


def dwnld_ghsl_via_csv(
    boundary_file: Path | str, csv_params: Path | str, out_folder: Path | str
):
    """
    Loop through a CSV containing GHSL parameters to download rasters bounded
    by a bounding box.

    Parameters
    ----------
    boundary_file : Path | str
    csv_params : Path | str
        Required Columns:
        - id
        - product
        - release
        - resolution
        - crs
        - epoch
    out_folder : Path | str

    Returns
    -------
    NA

    Raises
    ------
    ValueError: if not all required columns present.
    ValueError: if product information not precise enough
        (multiple datasets returned from S3 bucket search)
    """
    ghsl_bucket = "s3://jrc-ghsl/"

    bbx = make_bbx(boundary_file)

    cp = pd.read_csv(csv_params)
    c_list = []
    for c in [
        "id",
        "product",
        "release",
        "resolution",
        "crs",
        "epoch",
    ]:
        if c not in cp.columns:
            c_list.append(c)
    if len(c_list) > 0:
        raise ValueError(f"Missing column(s): {c_list}.")

    for ds in tqdm(cp["id"]):
        t = cp.query(f"id=='{ds}'")
        ghsl_paths = ghsl_get_file_names(
            t["product"].item(),
            t["release"].item(),
            t["crs"].item(),
            t["resolution"].item(),
            t["epoch"].item(),
        )
        if len(ghsl_paths) == 1:
            ghsl_p = ghsl_bucket + ghsl_paths[0]
            dwnld_ghsl(ghsl_p, Path(out_folder) / f"{ds}.tif", bbx, polygon=None)
        else:
            raise ValueError(
                f"Too many datasets returned - modify your product parameter ({t["product"].item()})."
            )
