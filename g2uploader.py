# G2uploader.py
#
# Upload Grape 2 data files to the PSWS repository.
#
# Original author:  Bill Engelke AB4EJ
# Grape 1&2 mods:   Bill Blackwell AB1XB
#
# This script (g2uploader.py) is run by a cron job once daily at 00:nn UTC, where "nn"
# is the station node number.
#
# The uploader uploads all files in the G2DATA/Sxfer directory to the target PSWS repository.
# It deletes files in the Sxfer directory that were successfully uploaded, and keeps files that failed to upload.
#
# Note:
# -----
# The sftp command used in this script requires the PSWS host key to be installed in the user's $HOME/.ssh/known_hosts file.
# Since the uploader runs under sudo privileges, the key must be installed in the root user's known_hosts file.
# The key is also installed in the pi user's known_hosts file for convenience of the pi user.
# To install the keys, run the following two commands:
#
#   sudo sftp [station-id]@pswsnetwork.eng.ua.edu
#   sftp [station-id]@pswsnetwork.eng.ua.edu
#
# [station-id] is the value of 'thestationid' in /home/pi/PSWS/Sinfo/uploader.config.
# When prompted for password, enter the 'token_value' in the same file.
#
# In each case sftp will respond:
#
#   The authenticity of host 'pswsnetwork.eng.ua.edu ([psws ip address])' can't be established.
#   ECDSA key fingerprint is [psws fingerprint].
#   Are you sure you want to continue connecting (yes/no/[fingerprint])?
#
# Enter 'yes' to this prompt and the key will be installed.
#


import os
from datetime import datetime, timezone
import time
import configparser
import glob
from pathlib import Path

# Counters
n_ok = 0
n_err = 0

# lftp log file
lftp_log = "/home/pi/PSWS/Sstat/lftp.stat"

# lftp timeout rules
timeout = 10        # Seconds to wait for network activity
max_retries = 3     # Total retries before giving up
reconnect_base = 5  # Seconds to wait between retries

# Note: sftp:connect-program forces the timeout rules onto the underlying SSH binary
timeout_rules = f"set net:timeout {timeout}; set net:max-retries {max_retries}; set net:reconnect-interval-base {reconnect_base}; "
timeout_rules += f"set sftp:connect-program \"ssh -a -x -o ConnectTimeout={timeout} -o ConnectionAttempts={max_retries}\"; "


def DR_pending():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M')


def log_time():
    return datetime.now().strftime('%Y-%m-%dT%H:%M:%S')


def upload_file(source_path, obs, instrumentID, targetDir, triggerPfx):
    if instrumentID != "" and triggerPfx != "":
        triggerDir = f"{triggerPfx}{obs}_#{instrumentID}_#" + DR_pending()
    else:
        triggerDir = ""
    command = "lftp " \
        + f"-e '" \
        + f"set cmd:fail-exit yes; " \
        + f"{timeout_rules}" \
        + f"set net:limit-rate {throttle}; " \
        + f"cd {targetDir}; " \
        + f"put {source_path}{obs}; " \
        + f"chmod 775 {obs}; "
    if triggerDir != "":
        command = command \
        + f"cd .. ; " \
        + f"mkdir -f {triggerDir}; " \
        + f"chmod 775 {triggerDir}; "
    command = command \
        + f"exit" \
        + f"' " \
        + f"-u {theStationID},{theToken} " \
        + f"sftp://{central_host} " \
        + f">> {lftp_log} 2>&1"

#    print('Upload command = "' + command + '"', flush=True)
#    return 0
    print("Starting upload... ", flush=True, end='')
    return os.system(command)


def upload_file_set(source_path, template, instrumentID, targetDir, triggerPfx):
    global n_ok
    global n_err
    files = glob.glob(source_path + template)
    files.sort()
    for file_path in files:
        file_name = os.path.basename(file_path)

        print("Uploading observation " + file_name, flush=True, end=": ")
        scode = upload_file(source_path, file_name, instrumentID, targetDir, triggerPfx)
        if scode == 0:
            n_ok += 1
            print("succeeded", flush=True)
            # Remove file if upload succeeded
            os.remove(source_path + file_name)
        else:
            n_err += 1
            print("FAILED", flush=True)


print("Upload started: " + log_time(), flush=True)

try:
    os.remove(lftp_log)
except FileNotFoundError:
    pass

# Read settings
parser = configparser.ConfigParser(allow_no_value=True)
parser.read('/home/pi/PSWS/Sinfo/uploader.config')

# Get global profile settings
theStationID   = parser['profile']['theStationID']
theToken       = parser['profile']['token_value']  # Do not share this or post publicly
central_host   = parser['profile']['central_host']

# Get spectrum settings
throttle       = parser['spectrum_settings']['throttle']
source_path    = parser['spectrum_settings']['spectrum_storage'] + "/"
instrumentID   = parser['spectrum_settings']['instrumentID']
targetDir      = parser['spectrum_settings']['targetDir']

# Upload spectrum data
upload_file_set(source_path, "*_G2R*_FRQ_*.csv", instrumentID, targetDir, "g")

# Upload spectrum plots
upload_file_set(source_path, "*_WWV*_graph.png", instrumentID, "plots", "")

# Get optional magnetometer settings
mag_present = False
try:
    instrumentID   = parser['mag_settings']['instrumentID']
    targetDir      = parser['mag_settings']['targetDir']
    mag_present = True
except:
    pass

# Catch exceptions in upload_file_set() separately from above
if mag_present:
    # Upload mag data
    upload_file_set(source_path, "*_MAGTMP.csv", instrumentID, targetDir, "m")

    # Upload mag plots
    upload_file_set(source_path, "*_MAGTMP_*.png", instrumentID, "plots", "")

# Upload logs
upload_file_set(source_path, "*logs.zip", "", "logs", "")

# Logs that match the old format are not uploaded since they have already been processed, so we can remove them.
for file_name in os.listdir(source_path):
    if file_name.endswith(".log.gz") or file_name.endswith(".log"):
        os.remove(source_path + file_name)

# Print stats
print(f"Uploads attempted: {n_ok + n_err}, succeeded: {n_ok}", flush=True, end='')
if n_err > 0:
    print(f", failed: {n_err}", flush=True)
    print("Failed uploads will be tried again tomorrow", flush=True)
else:
    print('', flush=True)
print("Upload ended: " + log_time(), flush=True)

