"""Heuristic and AI-assisted patch scoring for eurorack FX relevance."""

FX_TAGS = {
    "reverb", "delay", "chorus", "flanger", "phaser", "tremolo", "vibrato",
    "distortion", "overdrive", "fuzz", "bitcrusher", "lo-fi", "lofi",
    "granular", "shimmer", "glitch", "tape", "ambient", "modulation",
    "filter", "pitch", "harmonizer", "octave", "ring-mod", "compressor",
    "eq", "wah", "envelope", "freeze", "stutter", "grain", "diffuser",
    "plate", "hall", "spring", "echo", "slapback",
}

SYNTH_TAGS = {
    "synth", "synthesizer", "oscillator", "arpeggiator", "sequencer",
    "drum", "drums", "machine", "bass", "pads", "chords", "midi",
    "generative", "fm", "keys",
}

KNOWN_AUTHORS = {
    "christopher h. m. jacques", "wz", "meanmedianmoge",
    "redmeansrecording", "ambienttrash", "virtualpt",
    "anthurium", "daniel_bertola", "klei",
}


def heuristic_score(patch):
    """Score a patch 0-75 based on metadata heuristics.

    Returns (score, reason_string).
    """
    score = 0
    reasons = []
    tags = set((patch.get("tags") or "").lower().split(", "))
    title = (patch.get("title") or "").lower()
    author = (patch.get("author") or "").lower()

    # Popularity (0-20)
    likes = patch.get("likes", 0) or 0
    downloads = patch.get("downloads", 0) or 0
    pop = min(20, likes * 0.15 + downloads * 0.001)
    if pop > 0:
        score += pop
        reasons.append(f"popularity:{pop:.0f}")

    # FX relevance (0-25)
    fx_hits = tags & FX_TAGS
    title_fx = sum(1 for t in FX_TAGS if t in title)
    fx_score = min(25, len(fx_hits) * 4 + title_fx * 3)
    if fx_score > 0:
        score += fx_score
        reasons.append(f"fx-tags:{len(fx_hits)}")

    # Penalty for synth-focused (-15)
    synth_hits = tags & SYNTH_TAGS
    if len(synth_hits) > len(fx_hits):
        penalty = min(15, len(synth_hits) * 5)
        score -= penalty
        reasons.append(f"synth-penalty:-{penalty}")

    # Known author bonus (0-10)
    if author in KNOWN_AUTHORS:
        score += 10
        reasons.append("known-author")

    # Clamp
    score = max(0, min(75, score))
    return round(score, 1), "; ".join(reasons)


def score_all_unscored(conn):
    """Apply heuristic scoring to all unscored patches.

    Returns number of patches scored.
    """
    import db
    rows = db.unscored(conn, limit=9999)
    count = 0
    for row in rows:
        patch = dict(row)
        score, reason = heuristic_score(patch)
        if score > 0:
            db.set_score(conn, patch["id"], score, reason)
            count += 1
    return count
