from ghsl4u.dwnld_ghsl import dwnld_ghsl, make_bbx
import rasterio
import geopandas as gpd
from pathlib import Path
import pytest
import numpy as np
from numpy.testing import assert_array_equal


@pytest.fixture
def make_test_raster(tmp_path: Path) -> tuple[Path, np.ndarray]:
    arr = np.reshape(np.arange(100, dtype="uint8"), (10, 10))
    crs = "ESRI:54009"
    px_size = 1  # meters
    top_left_corner = (0, 10)

    trnsfm = rasterio.transform.from_origin(top_left_corner[0], top_left_corner[1], px_size, px_size)  # type: ignore

    path_loc = "synth_source.tif"

    with rasterio.open(
        tmp_path / path_loc,
        "w",
        height=arr.shape[0],
        width=arr.shape[1],
        count=1,
        dtype=arr.dtype,
        driver="GTiff",
        crs=crs,
        transform=trnsfm,
        nodata=255,
        compress="lzw",
    ) as dst:
        dst.write(arr, 1)
    return (tmp_path / path_loc, arr)


@pytest.mark.parametrize(
    "bbx, expected_bounds, expected_slice",
    [
        (
            [0, 0, 10, 10],
            (0, 0, 10, 10),
            np.s_[:, :],
        ),
        (
            [0, 0, 2.5, 2.5],
            (0, 0, 3, 3),
            np.s_[7:10, 0:3],
        ),
        (
            [-10, -10, 20, 20],
            (0, 0, 10, 10),
            np.s_[:, :],
        ),
    ],
)
def test_bbx_raster_pass(
    bbx: list, expected_bounds, expected_slice, tmp_path: Path, make_test_raster
):
    dwnld_ghsl(make_test_raster[0], op=tmp_path / "bbx.tif", bbx=bbx)
    with rasterio.open(tmp_path / "bbx.tif") as br:
        bounds = br.bounds
        values = br.read(1)

        assert expected_bounds == bounds
        assert_array_equal(make_test_raster[1][expected_slice], values)


@pytest.mark.parametrize("bbx", [[-10, -10, -5, -5]])
def test_bbx_raster_fail(
    bbx: list,
    tmp_path: Path,
    make_test_raster,
):
    with pytest.raises(rasterio.errors.WindowError):  # type: ignore
        dwnld_ghsl(make_test_raster[0], op=tmp_path / "bbx.tif", bbx=bbx)


# make_bbx with a wrong-type polygon, such as an int, raises TypeError. This guards the input check.
# make_bbx with an unsupported extension raises ValueError, once you've added that raise. This is the path that currently fails silently.
# dwnld_ghsl with neither bbx nor polygon raises TypeError. It runs without any network access.

# Output position matches the source.
# For an off-center box,
# assert the output's transform puts each
# pixel exactly over the same pixel in the source.
# An offset error moves all your data with no error message.
# Your array comparison covers part of this,
# but only for boxes starting at the bottom-left.

# make_bbx converts CRSs correctly.
# Give it a polygon in EPSG:4326 and
# check its bounds in ESRI:54009 against values
# from another tool. If this is wrong, every
# download covers the wrong area.
