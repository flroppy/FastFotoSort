# FastFoto Sort

This script recursively processes an input directory and saves a copy to a new output directory. It is based on Epson's [FastFoto](https://epson.com/fastfoto-picture-scanning-software-get-started) default filenames that include the year and month of a scanned photo. Epson however does not actually write this information to the jpg file's metadata so it won't display in [immich](https://github.com/immich-app/immich) timeline properly.

This script also puts the photos in a YYYY/MM folder structure with a YYYYs folder for photos with only decade information. Photos with only decade information have their metadata set to January 01 as a default value.

# Usage

```bash
# Make python virtual environment
python -m venv env

# Source python environment (may be different on windows, this is for linux)
source ./env/bin/activate

# Install requirements
pip install -r requirements.txt

# Run script, -i is the input folder that will remain untouched, -o is the output file to write copies to
python main.py -i /path/to/input -o /path/to/output
```
