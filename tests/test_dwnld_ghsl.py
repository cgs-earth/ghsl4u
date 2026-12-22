from ghsl4u.download import (
    dwnld_ghsl,
    make_bbx,
    dwnld_ghsl_via_csv,
    ghsl_get_file_names,
)
import rasterio
from shapely.geometry import box, Point
import geopandas as gpd
from pathlib import Path
import pytest
import numpy as np
from numpy.testing import assert_array_equal
import logging
import re


@pytest.fixture(name="dpth")
def make_test_data_path() -> Path:
    return Path(__file__).parent / "data"


@pytest.fixture
def make_test_raster(
    tmp_path: Path, request: pytest.FixtureRequest
) -> tuple[Path, np.ndarray]:
    # px_size is in meters
    px_size = getattr(request, "param", 1)
    arr = np.reshape(np.arange(100, dtype="uint8"), (10, 10))
    crs = "ESRI:54009"
    top_left_corner = (0, arr.shape[0] * px_size)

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


@pytest.fixture
def make_test_raster_4326(
    tmp_path: Path,
) -> tuple[Path, np.ndarray, tuple, float]:
    # px_size is in degrees (3 arcsec in degrees)
    px_size = 3 / 3600
    arr = np.reshape(np.arange(100, dtype="uint8"), (10, 10))
    crs = 4326
    top_left_corner = (-74, 41)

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
    return (tmp_path / path_loc, arr, top_left_corner, px_size)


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
        (
            [3, 4, 6, 8],
            (3, 4, 6, 8),
            np.s_[2:6, 3:6],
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
        gpd.GeoSeries([box(0, 0, 10, 10)], crs="ESRI:54009"),
    ],
)
def test_bbx_not_poly(poly: str | Path | gpd.GeoDataFrame):
    with pytest.raises(TypeError):
        make_bbx(poly)


def test_bbx_bad_file_type(dpth):
    poly = dpth / "polygon.csv"
    with pytest.raises(ValueError):
        make_bbx(poly)


def test_no_bbx_and_no_poly(tmp_path: Path, make_test_raster):

    with pytest.raises(TypeError):
        dwnld_ghsl(make_test_raster[0], tmp_path / "bbx.tif", None, None)


def test_bbx_and_poly(
    tmp_path: Path,
    make_test_raster,
    caplog: pytest.LogCaptureFixture,
):
    bbx = [0.0, 0.0, 10.0, 10.0]
    polygon = gpd.GeoDataFrame(
        geometry=gpd.GeoSeries([box(0, 0, 10, 10)], crs="ESRI:54009")
    )

    dwnld_ghsl(make_test_raster[0], tmp_path / "bbx.tif", bbx, polygon)
    assert len(caplog.records) >= 1
    for m in caplog.records:
        assert m.levelname == "WARNING"
        assert "defaulting to bounding box" in m.message


def test_bbx_just_poly(
    tmp_path: Path,
    make_test_raster,
    caplog: pytest.LogCaptureFixture,
):

    polygon = gpd.GeoDataFrame(
        geometry=gpd.GeoSeries([box(0, 0, 10, 10)], crs="ESRI:54009")
    )
    caplog.set_level(logging.DEBUG, logger="ghsl4u")
    dwnld_ghsl(make_test_raster[0], tmp_path / "bbx.tif", bbx=None, polygon=polygon)

    assert len(caplog.records) >= 1
    for m in caplog.records:
        assert m.levelname == "DEBUG"
        assert "[" in m.message


def test_bbx_clip_warn(
    tmp_path: Path,
    make_test_raster,
    caplog: pytest.LogCaptureFixture,
):

    polygon = gpd.GeoDataFrame(
        geometry=gpd.GeoSeries([box(-10, -10, 20, 20)], crs="ESRI:54009")
    )
    dwnld_ghsl(make_test_raster[0], tmp_path / "bbx.tif", bbx=None, polygon=polygon)
    assert len(caplog.records) >= 1
    for m in caplog.records:
        assert m.levelname == "WARNING"
        assert "boundaries of the raster" in m.message
    with rasterio.open(tmp_path / "bbx.tif") as b:
        assert b.bounds == (0, 0, 10, 10)


def test_bbx_crs(dpth):
    poly_path = dpth / "polygon.parquet"
    crs4326 = gpd.read_parquet(poly_path).to_crs(4326)
    crs54009 = gpd.read_parquet(poly_path).to_crs("ESRI:54009")
    crs3857 = gpd.read_parquet(poly_path).to_crs(3857)

    np.testing.assert_allclose(make_bbx(crs54009), make_bbx(crs4326), atol=0.001)
    np.testing.assert_allclose(make_bbx(crs54009), make_bbx(crs3857), atol=0.001)


def test_file_types_bbx(dpth, tmp_path):
    poly_path = dpth / "polygon.parquet"
    crs54009 = gpd.read_parquet(poly_path).to_crs("ESRI:54009")
    gpkg = tmp_path / "polygon.gpkg"
    shp = tmp_path / "polygon.shp"
    gj = tmp_path / "polygon.geojson"
    crs54009.to_file(gpkg)
    crs54009.to_file(shp)
    crs54009.to_file(gj)

    assert make_bbx(poly_path) == make_bbx(str(gpkg)) == make_bbx(shp) == make_bbx(gj)


def test_multi_poly_bbx(dpth):
    multi_poly = dpth / "multipolygon.parquet"
    many_poly = dpth / "multiple_polygons.parquet"

    multi_poly_bbx = (
        gpd.read_parquet(multi_poly).to_crs("ESRI:54009").dissolve().total_bounds
    )
    many_poly_bbx = (
        gpd.read_parquet(many_poly).to_crs("ESRI:54009").dissolve().total_bounds
    )

    assert_array_equal(make_bbx(multi_poly), multi_poly_bbx)
    assert_array_equal(make_bbx(many_poly), many_poly_bbx)


@pytest.mark.parametrize(
    "bbx, expected_bounds, make_test_raster",
    [([0.4, 0.4, 2.6, 2.6], (0, 0, 3, 3), 1), ([4, 4, 26, 26], (0, 0, 30, 30), 10)],
    indirect=["make_test_raster"],
)
def test_output_greater_input(make_test_raster, tmp_path, bbx, expected_bounds):

    dwnld_ghsl(make_test_raster[0], tmp_path / "bbx.tif", bbx)
    with rasterio.open(tmp_path / "bbx.tif") as br:
        coords = br.bounds

        assert box(*coords).contains(box(*bbx))  # type: ignore
        assert coords == expected_bounds


def test_sub_pixel_bounds(make_test_raster, tmp_path):
    point = gpd.GeoDataFrame(geometry=gpd.GeoSeries([Point(5, 5)], crs="ESRI:54009"))
    narrow = gpd.GeoDataFrame(
        geometry=gpd.GeoSeries([box(3.2, 1, 3.4, 8)], crs="ESRI:54009")
    )

    with pytest.raises(rasterio.errors.WindowError):  # type: ignore
        dwnld_ghsl(make_test_raster[0], op=tmp_path / "tif.tif", polygon=point)

    dwnld_ghsl(make_test_raster[0], op=tmp_path / "tif.tif", polygon=narrow)
    assert Path(tmp_path / "tif.tif").exists()
    with rasterio.open(tmp_path / "tif.tif") as t:
        assert t.width == 1
        assert t.height == 7


def test_miss_col(dpth, tmp_path):
    with pytest.raises(
        ValueError,
        match=re.escape("['crs', 'epoch']"),
    ):
        dwnld_ghsl_via_csv(
            boundary_file=dpth / "polygon.parquet",
            csv_params=dpth / "missing_column.csv",
            out_folder=tmp_path,
        )


@pytest.mark.parametrize(
    "scol, ecol, srow, erow",
    [
        (3, 6, 2, 7),
        (4, 5, 4, 5),
        (2, 9, 3, 4),
    ],
)
def test_arc_second_raster_exact_edge(
    tmp_path: Path, make_test_raster_4326, scol, ecol, srow, erow
):

    top_left = make_test_raster_4326[2]  # (-74, 41)
    x0 = top_left[0]
    y0 = top_left[1]
    px = make_test_raster_4326[3]  # (3/3600 == 3 arcsec in degrees)

    # Rows & Cols count from the top left corner
    minx = x0 + scol * px
    maxx = x0 + ecol * px
    maxy = y0 - srow * px
    miny = y0 - erow * px

    bbx_by_hand = [minx, miny, maxx, maxy]

    dwnld_ghsl(make_test_raster_4326[0], tmp_path / "arc_sec.tif", bbx_by_hand)
    with rasterio.open(tmp_path / "arc_sec.tif") as ars:
        assert ars.width == ecol - scol
        assert ars.height == erow - srow
        assert_array_equal(make_test_raster_4326[1][srow:erow, scol:ecol], ars.read(1))


def test_monkeypath(dpth, tmp_path, monkeypatch: pytest.MonkeyPatch):
    calls_to_check_dwnld = []
    calls_to_check_names = []

    def fake_dwnld_ghsl(ghsl_pth, op, bbx, polygon):
        calls_to_check_dwnld.append([ghsl_pth, op, bbx, polygon])

    def fake_ghsl_get_file_names(
        product: str,
        release: str,
        crs: str | int,
        resolution: str,
        epoch: int,
    ):
        calls_to_check_names.append([product, release, crs, resolution, epoch])
        return [str(Path("E:KEY", product, release, str(crs), resolution, str(epoch)))]

    monkeypatch.setattr("ghsl4u.download.ghsl_get_file_names", fake_ghsl_get_file_names)
    monkeypatch.setattr("ghsl4u.download.dwnld_ghsl", fake_dwnld_ghsl)

    dwnld_ghsl_via_csv(
        dpth / "polygon.parquet", dpth / "patch_ghsl_csv.csv", out_folder=tmp_path
    )

    fake_bbx = make_bbx(dpth / "polygon.parquet")
    assert calls_to_check_names == [
        ["ghs-wup-pop", "r2025a", 54009, "100m", 2025],
        ["ghs-wup-built-s", "r2025a", 54009, "100m", 2025],
    ]
    assert calls_to_check_dwnld[0] == [
        "s3://jrc-ghsl/"
        + str(
            Path(
                "E:KEY",
                "ghs-wup-pop",
                "r2025a",
                "54009",
                "100m",
                "2025",
            )
        ),
        tmp_path / "pop-2025.tif",
        fake_bbx,
        None,
    ]
    assert calls_to_check_dwnld[1] == [
        "s3://jrc-ghsl/"
        + str(
            Path(
                "E:KEY",
                "ghs-wup-built-s",
                "r2025a",
                "54009",
                "100m",
                "2025",
            )
        ),
        tmp_path / "bus-2025.tif",
        fake_bbx,
        None,
    ]
