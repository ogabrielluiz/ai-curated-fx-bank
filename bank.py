"""Download patches and export ZOIA bank to SD card."""

import os
import glob
import re
import shutil
import subprocess
import zipfile
import io
import json
import time

import patchstorage
import db

BACKEND = os.path.expanduser("~/Library/Application Support/.ZoiaLibraryApp")
BANK_NAME = "Curated FX"


def ensure_downloaded(patch_id):
    """Download a patch if not already in the backend. Returns path to .bin or None."""
    idx = str(patch_id)
    patch_dir = os.path.join(BACKEND, idx)

    # Check if already downloaded
    if os.path.exists(patch_dir):
        bins = sorted(glob.glob(os.path.join(patch_dir, f"{idx}*.bin")))
        if bins:
            return bins[-1]

    # Download
    result = patchstorage.download(patch_id)
    if result is None:
        return None

    data, meta = result
    os.makedirs(patch_dir, exist_ok=True)

    # Save metadata
    with open(os.path.join(patch_dir, f"{idx}.json"), "w") as f:
        json.dump(meta, f)

    # Save binary (handle zip files)
    if data[:4] == b"PK\x03\x04":
        z = zipfile.ZipFile(io.BytesIO(data))
        for name in z.namelist():
            if name.endswith(".bin"):
                bin_data = z.read(name)
                bin_path = os.path.join(patch_dir, f"{idx}.bin")
                with open(bin_path, "wb") as f:
                    f.write(bin_data)
                return bin_path
        return None
    else:
        bin_path = os.path.join(patch_dir, f"{idx}.bin")
        with open(bin_path, "wb") as f:
            f.write(data)
        return bin_path


def find_sd_card():
    """Find mounted SD card volume. Returns path or None."""
    if not os.path.exists("/Volumes"):
        return None
    candidates = []
    for vol in os.listdir("/Volumes"):
        path = os.path.join("/Volumes", vol)
        if vol in ("Macintosh HD",) or not os.path.isdir(path):
            continue
        if vol in ("NONAME", "ZOIA"):
            return path
        candidates.append(vol)
    if candidates:
        print(f"  Found volumes {candidates} but none match expected names (NONAME, ZOIA).")
        print(f"  Use --sd /Volumes/YOUR_CARD to specify manually.")
    return None


def build_bank(limit=64, sd_path=None):
    """Build and export curated FX bank to SD card.

    Returns (exported_count, failed_list).
    """
    conn = db.connect()
    patches = db.top_patches(conn, limit=limit)

    if not patches:
        print("No scored patches in database. Run fetch + score first.")
        return 0, []

    print(f"\nTop {len(patches)} patches:\n")
    for i, p in enumerate(patches):
        print(f"  {i:>2}. [{p['score']:5.1f}] {p['title'][:55]}")

    # Download missing patches
    print("\nDownloading missing patches...")
    for p in patches:
        bin_path = ensure_downloaded(p["id"])
        if bin_path:
            print(f"  [ok] {p['title'][:50]}")
        else:
            print(f"  [FAIL] {p['title'][:50]}")
        time.sleep(0.5)

    # Find SD card
    if sd_path is None:
        print("\nLooking for SD card...")
        sd_path = find_sd_card()
        if sd_path is None:
            print("No SD card found. Insert card and try again.")
            return 0, []

    print(f"\nExporting to {sd_path}/{BANK_NAME}/")
    bank_dir = os.path.join(sd_path, BANK_NAME)
    try:
        if os.path.exists(bank_dir):
            shutil.rmtree(bank_dir)
        os.makedirs(bank_dir)
    except PermissionError:
        print(f"Cannot write to {bank_dir}. Check if SD card is write-protected.")
        return 0, []

    exported = 0
    failed = []

    for slot, p in enumerate(patches[:64]):
        idx = str(p["id"])
        bins = sorted(glob.glob(os.path.join(BACKEND, idx, f"{idx}*.bin")))

        safe_title = re.sub(r'[/:*?"<>|&]', '', p["title"][:50])
        dst = os.path.join(bank_dir, f"{slot:03d}_zoia_{safe_title}.bin")

        if bins:
            try:
                shutil.copy2(bins[-1], dst)
                exported += 1
            except (PermissionError, OSError) as e:
                print(f"  [FAIL] Slot {slot}: {e}")
                failed.append(slot)
        else:
            failed.append(slot)

    # Fill remaining slots with blank
    for slot in range(len(patches[:64]), 64):
        dst = os.path.join(bank_dir, f"{slot:03d}_zoia_.bin")
        with open(dst, "wb") as f:
            f.write(b"\x00" * 32768)

    # Clean macOS resource forks
    subprocess.run(["dot_clean", bank_dir], capture_output=True)

    print(f"\nExported {exported}/{len(patches[:64])} patches")
    if failed:
        print(f"Failed slots: {failed}")

    return exported, failed
