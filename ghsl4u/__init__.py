"""
ghsl4u

Download GHSL data from Amazon S3 Bucket to a GeoTiff based on a bounding box created from a provided spatial boundary.
Repo: https://github.com/cgs-earth/ghsl4u
"""

from importlib.metadata import PackageNotFoundError, version

from ghsl4u.dwnld_ghsl import (
    dwnld_ghsl,
    dwnld_ghsl_via_csv,
    avail_ghsl_datasets,
    ghsl_folder_parameters,
    ghsl_get_file_names,
    check_ghsl_s3_path,
    make_bbx,
)

try:
    # Must match `name` in pyproject.toml.
    __version__ = version("ghsl4u")
except PackageNotFoundError:  # running from a source checkout without installing
    __version__ = "unknown"

__all__ = [
    "__version__",
    "dwnld_ghsl",
    "dwnld_ghsl_via_csv",
    "avail_ghsl_datasets",
    "ghsl_folder_parameters",
    "ghsl_get_file_names",
    "check_ghsl_s3_path",
    "make_bbx",
]
