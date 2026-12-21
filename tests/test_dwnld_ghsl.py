from ghsl4u.dwnld_ghsl import dwnld_ghsl, make_bbx
import rasterio
import geopandas as gpd
from pathlib import Path
import pytest
import numpy as np
from numpy.testing import assert_array_equal
import logging


@pytest.fixture(name="dpth")
def make_test_data_path() -> Path:
    return Path(__file__).parent / "data"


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


@pytest.mark.parametrize(
    "poly",
    [
        None,
        [-47.5, 180.48],
        gpd.read_parquet(Path("dpth", "polygon.parquet")).geometry,
    ],
)
def test_bbx_not_poly(poly: str | Path | gpd.GeoDataFrame, request):
    request.getfixturevalue("dpth")
    with pytest.raises(TypeError):
        make_bbx(poly)


@pytest.mark.parametrize(
    "poly",
    [Path("dpth", "polygon.csv")],
)
def test_bbx_bad_file_type(poly: str | Path | gpd.GeoDataFrame, request):
    request.getfixturevalue("dpth")
    with pytest.raises(ValueError):
        make_bbx(poly)


def test_no_bbx_and_no_poly(tmp_path: Path, make_test_raster):
    with pytest.raises(TypeError):
        dwnld_ghsl(make_test_raster[0], tmp_path / "bbx.tif", None, None)


def test_bbx_and_poly(
    tmp_path: Path,
    make_test_raster,
    caplog: pytest.LogCaptureFixture,
    make_test_data_path,
):
    bbx = [0.0, 0.0, 10.0, 10.0]
    polygon = make_test_data_path / "polygon.parquet"
    caplog.set_level(logging.DEBUG, logger="ghsl4u")

    dwnld_ghsl(make_test_raster[0], tmp_path / "bbx.tif", bbx, polygon)
    assert "defaulting to bounding box" in [m.message for m in caplog.records]
    dwnld_ghsl(make_test_raster[0], tmp_path / "bbx.tif", bbx=None, polygon=polygon)
    assert "[" in [m.message for m in caplog.records]


def test_bbx_clip_warn():
    assert 1 == 1


def test_bbx_crs(make_test_data_path):
    poly_path = make_test_data_path / "polygon.parquet"
    crs4326 = gpd.read_parquet(poly_path).to_crs(4326)
    crs54009 = gpd.read_parquet(poly_path).to_crs("ESRI:54009")
    crs3857 = gpd.read_parquet(poly_path).to_crs(3857)
    assert make_bbx(crs4326) == make_bbx(crs54009) == make_bbx(crs3857)


# Output position matches the source.
# For an off-center box,
# assert the output's transform puts each
# pixel exactly over the same pixel in the source.
# An offset error moves all your data with no error message.
# Your array comparison covers part of this,
# but only for boxes starting at the bottom-left.


# the "bounding box clipped" warning is logged when the box extends past the raster. That's the message users most need to see.
