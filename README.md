[![black](https://github.com/cgs-earth/ghsl4u/actions/workflows/black.yml/badge.svg)](https://github.com/cgs-earth/ghsl4u/actions/workflows/black.yml)
[![tests](https://github.com/cgs-earth/ghsl4u/actions/workflows/tests.yml/badge.svg)](https://github.com/cgs-earth/ghsl4u/actions/workflows/tests.yml)

# ghsl4u

Download GHSL data from Amazon S3 Bucket to a GeoTiff based on a bounding box created from a provided spatial boundary.
Repo: https://github.com/cgs-earth/ghsl4u

## Install:

pip:

`pip install ghsl4u`

or for uv:

`uv add ghsl4u`

## Example Usage:

```
from ghsl4u.download import (
    ghsl_get_file_names,
    make_bbx,
    dwnld_ghsl,
)
from pathlib import Path

ghsl_bucket = "s3://jrc-ghsl/"
#### USER INPUT ####
product = "<product-name>"
release = "<release>"
resolution = "<resolution>"
crs = "54009"
epoch = None
boundary_file = Path("path/to/your_boundary.shp")
out_folder = Path("path/to/output_folder")
#####################

ghsl_paths = ghsl_get_file_names(product, release, crs, resolution, epoch)
ghsl_p = ghsl_bucket + ghsl_paths[0]

bx = make_bbx(boundary_file)
dwnld_ghsl(ghsl_p, out_folder / "<file_name>.tif", bx)
```

## Example Inputs:

### Download one GHSL Layer to a Bounding Box:

Use `ghsl4u.dwnld_ghsl()` - see github repo notebooks folder.

```
ghsl_bucket = "s3://jrc-ghsl/"

product = "<product-name>"

release = "<release>"

resolution = "<resolution>"

crs = "54009"

epoch = 2035

boundary_file = Path("path/to/your_boundary.shp")

out_folder = Path("path/to/output_folder")
```

### Downloading Multiple GHSL Layers to the Same Boundary (Bounding Box):

Use `ghsl4u.dwnld_ghsl_via_csv(boundary_file, csv_params, out)` - see github repo notebooks folder.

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

## GHSL Citations (Specifically For Example Above):

Schiavina, Marcello; Melchiorri, Michele; Pesaresi, Martino; Jacobs-Crisioni, Chris; Dijkstra, Lewis (2025): GHS-WUP-DEGURBA R2025A – GHS-WUP DEGURBA settlement layers, application of the Degree of Urbanisation methodology (stage I) to GHS-WUP-POP R2025A, multitemporal (1975-2100).
PID: http://data.europa.eu/89h/1c049178-ab00-4bbc-b638-3e3c19daaacb , doi: 10.2905/1c049178-ab00-4bbc-b638-3e3c19daaacb

Schiavina, Marcello; Freire, Sergio, Carioli, Alessandra; MacManus, Kytt; Jacobs-Crisioni, Chris; Claassens, Jip; Hilferink, Maarten; Dijkstra, Lewis; (2025): GHS-WUP-POP R2025A – GHS-WUP population spatial raster dataset, derived from GHS-POP (R2023) and projected using the CRISP model, multitemporal (1975-2100). European Commission, Joint Research Centre (JRC).
PID: http://data.europa.eu/89h/adba95af-db56-4569-acd3-9513201eba30 , doi: 10.2905/adba95af-db56-4569-acd3-9513201eba30

Pesaresi, Martino; Politis, Panagiotis; , Jacobs-Crisioni, Chris; Claassens, Jip; Hilferink, Maarten; Van der Wielen, Thijmen; Koomen, Eric; Dijkstra, Lewis (2025): GHS-WUP-BUILT-S R2025A – GHS-WUP built-up surface spatial raster dataset, derived from GHS-BUILT-S (R2023) and projected using the CRISP model, multitemporal (1975-2100). European Commission, Joint Research Centre (JRC) [Dataset] doi:10.2905/b8e9d5a5-8d2a-427d-be3d-0b4dd533bf4f
PID: http://data.europa.eu/89h/b8e9d5a5-8d2a-427d-be3d-0b4dd533bf4f , doi: 10.2905/b8e9d5a5-8d2a-427d-be3d-0b4dd533bf4f

EMC-BUILT R2023A - Exposure Mapping Component built-up surface grid, derived from Sentinel-2 year 2022, European Commission, Joint Research Centre (JRC)
PID: http://data.europa.eu/89h/4cd8ccee-bfd1-48c5-9047-61c0343c41e9, doi:10.2905/4cd8ccee-bfd1-48c5-9047-61c0343c41e9

Pesaresi M., Politis P. (2023):
GHS-BUILT-S R2023A - GHS built-up surface grid, derived from Sentinel2 composite and Landsat, multitemporal (1975-2030)European Commission, Joint Research Centre (JRC)
PID: http://data.europa.eu/89h/9f06f36f-4b11-47ec-abb0-4f8b7b1d72ea, doi:10.2905/9F06F36F-4B11-47EC-ABB0-4F8B7B1D72EA

Pesaresi M., P. Panagiotis (2023):
GHS-BUILT-C R2023A - GHS Settlement Characteristics, derived from Sentinel2 composite (2018) and other GHS R2023A data.European Commission, Joint Research Centre (JRC)
PID: http://data.europa.eu/89h/3c60ddf6-0586-4190-854b-f6aa0edc2a30, doi:10.2905/3C60DDF6-0586-4190-854B-F6AA0EDC2A30

Uhl, J. H.; Politis, P.; Pesaresi, M. (2026):
GHS-AGE R2025A – Global gridded estimates of the dominant age of the built stock (1975-2020). European Commission, Joint Research Centre (JRC)
PID: http://data.europa.eu/89h/d503bb56-9884-4e4d-bb8f-d86711d9f749, doi:10.2905/JRC.YCNTMNG

## AI Use Disclaimer:

Claude Code Opus 5.5 was used to consult, write commit messages, and wrote several lines of code in the testing module that are dummy data inputs.

## Contributing:

This repository is in beta and will be passively maintained.

To contribute:

1. Submit an Issue - lets talk about it!

If you don't get an answer in a few days, go ahead to step 2:

2. Clone the repo
3. run `uv sync`
4. run `uv run pre-commit install`
5. Create a branch, write code, and submit a PR to the maintainer.
