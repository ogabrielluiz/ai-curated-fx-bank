"""Minimal PatchStorage API client for ZOIA patches.

Only implements what's needed: listing, metadata, and downloading.
"""

import json
import urllib.error
import urllib.request
import urllib.parse


API_BASE = "https://patchstorage.com/api/beta/"
ZOIA_PLATFORM = 3003


def _get(url):
    """GET request with browser user-agent."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        resp = urllib.request.urlopen(req, timeout=30)
        return json.loads(resp.read())
    except (urllib.error.URLError, json.JSONDecodeError) as e:
        print(f"  [ERROR] GET {url}: {e}")
        raise


def _get_raw(url):
    """GET request returning raw bytes."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        resp = urllib.request.urlopen(req, timeout=60)
        return resp.read()
    except urllib.error.URLError as e:
        print(f"  [ERROR] GET {url}: {e}")
        raise


def search(query=None, category=None, page=1, per_page=25, order="desc", orderby="date"):
    """Search ZOIA patches on PatchStorage.

    Returns list of patch metadata dicts.
    """
    params = {
        "platforms": ZOIA_PLATFORM,
        "page": page,
        "per_page": per_page,
        "order": order,
        "orderby": orderby,
    }
    if query:
        params["search"] = query
    if category:
        params["categories"] = category

    url = API_BASE + "patches?" + urllib.parse.urlencode(params)
    return _get(url)


def get_all_effects(per_page=100, max_pages=50):
    """Fetch all ZOIA Effect patches (category 77).

    Yields patch metadata dicts.
    """
    page = 1
    while page <= max_pages:
        try:
            results = search(category=77, page=page, per_page=per_page, orderby="date")
        except (urllib.error.URLError, OSError) as e:
            print(f"  [WARN] Failed to fetch page {page}: {e}. Skipping.")
            page += 1
            continue
        if not results:
            break
        yield from results
        if len(results) < per_page:
            break
        page += 1


def get_patch(patch_id):
    """Get full metadata for a single patch."""
    url = API_BASE + f"patches/{patch_id}/"
    return _get(url)


def download(patch_id):
    """Download patch binary by ID.

    Returns (binary_data, metadata_dict) or None if not found.
    The binary may be a .bin file or a .zip containing .bin files.
    """
    try:
        meta = get_patch(patch_id)
    except urllib.error.HTTPError as e:
        print(f"  [ERROR] API returned HTTP {e.code} for patch {patch_id}")
        return None
    except (urllib.error.URLError, OSError) as e:
        print(f"  [ERROR] Network error fetching patch {patch_id}: {e}")
        return None

    try:
        file_url = meta["files"][0]["url"]
    except (KeyError, IndexError):
        print(f"  [ERROR] Patch {patch_id} has no downloadable files")
        return None

    try:
        data = _get_raw(file_url)
    except urllib.error.HTTPError as e:
        print(f"  [ERROR] Failed to download binary for patch {patch_id} (HTTP {e.code})")
        return None
    except (urllib.error.URLError, OSError) as e:
        print(f"  [ERROR] Network error downloading patch {patch_id}: {e}")
        return None

    return data, meta
