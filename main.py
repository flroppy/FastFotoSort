
import os
import re
from datetime import datetime
from PIL import Image
from PIL import ImageChops

import piexif
import numpy as np
#import hashlib
import calendar
import argparse
from pathlib import Path

# Generate month number map
month_to_num = {name: num for num, name in enumerate(calendar.month_name) if num}


def is_duplicate(image_path1, image_path2):
    """is_duplicate
    Checks whether two image files are the same.
    This should ignore metadata but I've found it doesn't some time

    Args:
        image_path1: Pillow Image 1 for comparison
        image_path2: Pillow Image 2 for comparison

    Return: 
        True if images are the same, False if they are different
    """
    # Returns the absolute value of the pixel-by-pixel
    # difference between two images.
    img1 = Image.open(image_path1)
    img2 = Image.open(image_path2)
    diff = ImageChops.difference(img1, img2)
    if diff.getbbox():
        return False
    else:
        return True


def extract_date_from_filename(filename):
    """extract_date_from_filename.
    Extracts FastFoto data from Epson's default file naming

    Args:
        filename: plain text file name, no path needed

    Returns:
        String in format YY-MM-01 where YY may be the closest decade and for undefined month 01 is returned.
        Second thing returned is a boolean that is True if only accurate to the decade or False otherwise

        None, None is returned if regex doesn't find date in the filename.
    """
    # Matches Epson's FastFoto Format that sometimes has year month but other times has only decades
    match = re.search(r'(\d{4})(s)?(_(\d{2}|\w+?)_)?.*(\d{4})', filename)
    if match:
        year = match.group(1)
        decade = year[:-1] + '0' if match.group(2) else year
        month = match.group(4) if match.group(4) else '01'
        if len(month)>2:
            if month in month_to_num.keys():
                month = f"{month_to_num[month]:02}"
            else:
                month = '01'
        # I know this is a stupid way to do this but it's what ChatGPT did and it works
        return f"{decade}-{month}-01", bool(match.group(2))

    print("File does not match FastFoto pattern")
    return None, None

def save_image_with_metadata(src_path, dest_path, date):
    """save_image_with_metadata.
    Copies file from src to dest while overriding metadata with provided date in

    Args:
        src_path: File source path
        dest_path: File destination path
        date: date as a string in "%Y:%m:%d %H:%M:%S" format
    """
    img = Image.open(src_path)
    exif_dict = piexif.load(img.info['exif']) if 'exif' in img.info else {}

    # Set the DateTime in EXIF
    exif_dict['Exif'][piexif.ExifIFD.DateTimeOriginal] = date
    exif_dict['Exif'][piexif.ExifIFD.DateTimeDigitized] = get_modified_date_exif_format(src_path)
    exif_dict['0th'][piexif.ImageIFD.DateTime] = date
    exif_bytes = piexif.dump(exif_dict)

    img.save(dest_path, exif=exif_bytes)

def get_modified_date_exif_format(file_path):
    """get_modified_date_exif_format.
    Read last modified date from file exif data

    Args:
        file_path: File to read date from

    Return: 
        Date in exif format: "%Y:%m:%d %H:%M:%S"
    """
    # Get the last modified time of the file
    modified_time = os.path.getmtime(file_path)

    # Convert the timestamp to a datetime object
    modified_date = datetime.fromtimestamp(modified_time)

    # Format the date to EXIF standard (YYYY:MM:DD HH:MM:SS)
    exif_date = modified_date.strftime('%Y:%m:%d %H:%M:%S')

    return exif_date

def process_folder(input_folder, output_folder):
    """process_folder.
    Copy all images from input to sorted output directory. The output directory will save to folders in the form of YYYY/MM/original_filename.jpg
    When saving, the files metadata is updated to match the date in the files name. The date in the filename must match Epson's FastFoto software default filename.

    Args:
        input_folder: Full source path directory
        output_folder: Full output path directory
    """
    for root, _, files in os.walk(input_folder):
        print(f"Checking directory: {root}")
        for filename in files:
            if filename.endswith('.jpg'):
                print(f"Processing file: {filename}") 
                date_str,decade = extract_date_from_filename(filename)
                if date_str:
                    date = datetime.strptime(date_str, '%Y-%m-%d').strftime('%Y:%m:%d %H:%M:%S')
                    year = date_str[:4]
                    month = date_str[5:7]

                    # if only decade accurate put the file in a decade folder to make it clear
                    if decade:
                        structured_folder = os.path.join(output_folder, str(year)+'s')
                    else:
                        structured_folder = os.path.join(output_folder, year, month)

                    # Make dir if doesn't exist
                    os.makedirs(structured_folder, exist_ok=True)

                    # Generate first attempt at filename
                    dest_filename = os.path.join(structured_folder, filename)

                    # Check for conflicts
                    if os.path.exists(dest_filename):
                        count = 2
                        while True:
                            new_dest_filename = f"{os.path.splitext(dest_filename)[0]}-{count:02d}.jpg"
                            # Iterate through filename and other previous conflicts to ensure file is not a duplicate
                            if not os.path.exists(new_dest_filename):
                                # Write to disk as I had issues where it would show as not duplicate when using source file as reference
                                save_image_with_metadata(os.path.join(root, filename), new_dest_filename, date)
                                flag = False
                                # Check all name conflict files to see if any are duplicates
                                for c in range(1,count):
                                    if c==1:
                                        if is_duplicate(dest_filename, new_dest_filename):
                                            flag = True
                                    else:
                                        if is_duplicate(f"{os.path.splitext(dest_filename)[0]}-{c:02d}.jpg", new_dest_filename):
                                            flag = True
                                if flag:
                                    os.remove(new_dest_filename)
                                    print("Skipping, duplicate")
                                else:
                                    print(f"Saving with appended -{count:02d} suffix due to name conflict")
                                break
                            count += 1
                    else:
                        save_image_with_metadata(os.path.join(root, filename), dest_filename, date)
                else:
                    print(f"Skipped non FastFoto file {filename}")

if __name__ == "__main__":
    # Parse Arguments
    parser = argparse.ArgumentParser(description="Process images from input to output directory while adding metadata of when photo is from based on filename based on Epson's FastFoto default naming.")
    parser.add_argument("-i", "--input",  required=True, type=Path, help="Input directory")
    parser.add_argument("-o", "--output", required=True, type=Path, help="Output directory")

    args = parser.parse_args()

    print("Processing")
    if not os.path.exists(input_folder):
        print(f"Input folder does not exist: {input_folder}")
    elif not os.path.exists(output_folder):
        print(f"Output folder does not exist: {output_folder}")
    else:
        process_folder(input_folder, output_folder)
