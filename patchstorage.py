"""Minimal PatchStorage API client for ZOIA patches.

Only implements what's needed: listing, metadata, and downloading.
"""

import json
import urllib.request
import urllib.parse


API_BASE = "https://patchstorage.com/api/beta/"
ZOIA_PLATFORM = 3003


def _get(url):
    """GET request with browser user-agent."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    resp = urllib.request.urlopen(req, timeout=30)
    return json.loads(resp.read())


def _get_raw(url):
    """GET request returning raw bytes."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    resp = urllib.request.urlopen(req, timeout=60)
    return resp.read()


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
        results = search(category=77, page=page, per_page=per_page, orderby="date")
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
        file_url = meta["files"][0]["url"]
        data = _get_raw(file_url)
        return data, meta
    except (KeyError, IndexError, urllib.error.HTTPError):
        return None
