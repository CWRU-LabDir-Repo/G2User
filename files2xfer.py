"""
Author: Cuong Nguyen

Python tool to copy yesterday's files to xfer
and store the radio filenames for plot generation

Date        Version     Author  Comments
02-29-24    Ver 1.00    KC3UAX  Initial commit
12-16-26    Ver 2.00    AB1XB   Restructured, added backlog file uploading.

"""
import os
import shutil
from datetime import datetime, timedelta
from pathlib import Path


MAX_BACKLOG_COPY = 5        # maximum backlog file sets to copy


def log_time():
    return datetime.now().strftime('%Y-%m-%dT%H:%M:%S')


def copy_directory_files(directory, date_str, dest_dir):
    for file_name in os.listdir(directory):
        if file_name.startswith(date_str):
            source_path = os.path.join(directory, file_name)
            if os.path.isfile(source_path):
                dest_path = os.path.join(dest_dir, file_name)
                shutil.copyfile(source_path, dest_path)
                print(f"Copied {file_name} to {dest_dir}")


def copy_radio_files(date_str, dest_dir):
    directories = [
        "/home/pi/G2DATA/SdataR1/",
        "/home/pi/G2DATA/SdataR2/",
        "/home/pi/G2DATA/SdataR3/",
    ]
    # Copy files from each directory to /G2DATA/Sxfer/
    for directory in directories:
        copy_directory_files(directory, date_str, dest_dir)


def copy_mag_files(date_str, dest_dir):
    semaphore_file = "/home/pi/PSWS/Scmd/magtmp"
    directory = "/home/pi/G2DATA/Smagtmp/"
    if os.path.exists(semaphore_file):
        # Copy magnetometer file to /G2DATA/Sxfer/
        copy_directory_files(directory, date_str, dest_dir)


def copy_plot_files(date_str, dest_dir):
    directory = "/home/pi/G2DATA/Splot/"
    # Copy plot files to /G2DATA/Sxfer/
    copy_directory_files(directory, date_str, dest_dir)


def copy_log_files(date_str, dest_dir):
    directory = "/home/pi/G2DATA/Slogs/"
    # Copy log file to /G2DATA/Sxfer/
    copy_directory_files(directory, date_str, dest_dir)


def copy_files(file_date):
    date_str = file_date.strftime("%Y-%m-%d")
    xfer_dir = "/home/pi/G2DATA/Sxfer/"

    copy_mag_files(date_str, xfer_dir)
    copy_radio_files(date_str, xfer_dir)
    copy_plot_files(date_str, xfer_dir)
    copy_log_files(date_str, xfer_dir)


def copy_yesterday_files():
    yesterday = datetime.now() - timedelta(days=1)
    copy_files(yesterday)


def copy_backlog_files():
    sinfo_path = "/home/pi/PSWS/Sinfo"
    backlog_first_path = Path(f"{sinfo_path}/backlog_first")
    backlog_last_path = Path(f"{sinfo_path}/backlog_last")
    g2uploader_stat_path = Path("/home/pi/PSWS/Sstat/g2uploader.stat")

    if not g2uploader_stat_path.exists():
        return

    if not backlog_first_path.exists():
        directory = "/home/pi/G2DATA/SdataR1/"
        for file_name in sorted(os.listdir(directory)):
            if ".csv" in file_name:
                first_date_str = file_name[0:10]
                print(f"first backlog date is {first_date_str}")
                backlog_first_path.write_text(first_date_str, encoding="utf-8")
                break
    if not backlog_last_path.exists():
        directory = "/home/pi/G2DATA/Slogs/"
        for file_name in sorted(os.listdir(directory)):
            if "_logs.zip" in file_name:
                last_date_str = file_name[0:10]
                print(f"last backlog date is {last_date_str}")
                backlog_last_path.write_text(last_date_str, encoding="utf-8")
                break

    try:
        first_date_str = backlog_first_path.read_text(encoding="utf-8")
        first_date = datetime.strptime(first_date_str, "%Y-%m-%d")
    except Exception as ex:
        print(f"Exception reading {backlog_first_path}: " + str(ex))
        return

    try:
        last_date_str = backlog_last_path.read_text(encoding="utf-8")
        last_date = datetime.strptime(last_date_str, "%Y-%m-%d")
    except Exception as ex:
        print(f"Exception reading {backlog_last_path}: " + str(ex))
        return

    copy_date = first_date
    for i in range(MAX_BACKLOG_COPY):
        if copy_date > last_date:
            break;
        print(f"Copying backlog files for {copy_date}")
        copy_files(copy_date)
        copy_date += timedelta(days=1)

    date_str = copy_date.strftime("%Y-%m-%d")
    backlog_first_path.write_text(date_str, encoding="utf-8")


if __name__ == "__main__":
    print("File copy started: " + log_time())
    copy_yesterday_files()
    copy_backlog_files()
    print("File copy ended: " + log_time())

