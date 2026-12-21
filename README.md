[![black](https://github.com/cgs-earth/urbex/actions/workflows/black.yml/badge.svg)](https://github.com/cgs-earth/ghsl4u/actions/workflows/black.yml)
[![tests](https://github.com/cgs-earth/urbex/actions/workflows/test.yml/badge.svg)](https://github.com/cgs-earth/ghsl4u/actions/workflows/test.yml)

# ghsl4u

Download GHSL data from Amazon S3 Bucket to a GeoTiff based on a bounding box created from a provided spatial boundary.
Repo: https://github.com/cgs-earth/ghsl4u

## Example Inputs:
### Download one GHSL Layer to a Bounding Box:
Use `ghsl4u.dwnld_ghsl.dwnld_ghsl()` - see github repo notebooks folder.

``
ghsl_bucket = "s3://jrc-ghsl/"
product = "<product-name>"
release = "<release>"
resolution = "<resolution>"
crs = "54009"
epoch = 2035
boundary_file = Path("path/to/your_boundary.shp")
out_folder = Path("path/to/output_folder")
``

### Downloading Multiple GHSL Layers to the Same Boundary (Bounding Box):
Use `ghsl4u.dwnld_ghsl.dwnld_ghsl_via_csv(boundary_file, csv_params, out)` - see github repo notebooks folder.

Example of `boundary_file`: `"path/to/your/boundary_file.shp"`

Example of required values for `csv_params`: (save in .csv)
| id            | product             | release | resolution | crs   | epoch      |
| :------------ | :------------------ | :------ | :--------- | :---- | :--------- |
| pop-2025      | ghs-wup-pop         | r2025a  | 1000m      | 54009 | 2025       |
| pop-2035      | ghs-wup-pop         | r2025a  | 1000m      | 54009 | 2035       |
| pop-2050      | ghs-wup-pop         | r2025a  | 1000m      | 54009 | 2050       |
| pop-2100      | ghs-wup-pop         | r2025a  | 1000m      | 54009 | 2100       |
| urb-2025      | ghs-wup-degurba     | r2025a  | 1000m      | 54009 | 2025       |
| urb-2035      | ghs-wup-degurba     | r2025a  | 1000m      | 54009 | 2035       |
| urb-2050      | ghs-wup-degurba     | r2025a  | 1000m      | 54009 | 2050       |
| urb-2100      | ghs-wup-degurba     | r2025a  | 1000m      | 54009 | 2100       |
| bus-2025      | ghs-wup-built-s     | r2025a  | 1000m      | 54009 | 2025       |
| bus-2035      | ghs-wup-built-s     | r2025a  | 1000m      | 54009 | 2035       |
| bus-2050      | ghs-wup-built-s     | r2025a  | 1000m      | 54009 | 2050       |
| bus-2100      | ghs-wup-built-s     | r2025a  | 1000m      | 54009 | 2100       |
| msz-2018-2022 | ghs-built-c-msz     | r2023a  | 10m        | 54009 | 2018       |
| age-2020      | ghs-age             | r2025a  | 100m       | 54009 | 1980102020 |
| emcb-2025     | emc-built-greenness | r2025a  | 10m        | 54009 | 2022       |

Example of `out`: `"path/to/output_folder"`