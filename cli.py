#!/usr/bin/env python3
"""CLI for the AI-Curated ZOIA FX Bank Builder.

Usage:
    python cli.py fetch          # Fetch all ZOIA Effect patches from PatchStorage
    python cli.py score          # Apply heuristic scoring to unscored patches
    python cli.py list           # Show top patches by score
    python cli.py search QUERY   # Search patches
    python cli.py build          # Download + export bank to SD card
    python cli.py build --eject  # Build + eject SD card
    python cli.py stats          # Show database stats
"""

import argparse
import subprocess
import sys
import os

# Ensure we can import siblings
sys.path.insert(0, os.path.dirname(__file__))

import db
import patchstorage
import score
import bank


def cmd_fetch(args):
    """Fetch all ZOIA Effect patches from PatchStorage."""
    conn = db.connect()
    print("Fetching ZOIA Effect patches from PatchStorage...")
    count = 0
    for patch in patchstorage.get_all_effects():
        db.upsert(conn, patch)
        count += 1
        if count % 100 == 0:
            print(f"  {count} patches...")
    print(f"Done. {count} patches in database.")


def cmd_score(args):
    """Apply heuristic scoring to unscored patches."""
    conn = db.connect()
    count = score.score_all_unscored(conn)
    print(f"Scored {count} patches.")
    s = db.stats(conn)
    print(f"Database: {s['total']} total, {s['scored']} scored")


def cmd_list(args):
    """List top patches by score."""
    conn = db.connect()
    patches = db.top_patches(conn, limit=args.limit)
    print(f"{'Score':>5} {'Title':<50} {'Author':<20} {'Likes':>5} {'DL':>5}")
    print("-" * 95)
    for p in patches:
        sc = f"{p['score']:5.0f}" if p["score"] else "    -"
        print(f"{sc} {p['title'][:48]:<50} {(p['author'] or '')[:18]:<20} {p['likes']:>5} {p['downloads']:>5}")


def cmd_search(args):
    """Search patches."""
    conn = db.connect()
    patches = db.search_db(conn, args.query)
    print(f"{'Score':>5} {'Title':<50} {'Author':<20} {'Tags'}")
    print("-" * 95)
    for p in patches:
        sc = f"{p['score']:5.0f}" if p["score"] else "    -"
        tags = (p["tags"] or "")[:30]
        print(f"{sc} {p['title'][:48]:<50} {(p['author'] or '')[:18]:<20} {tags}")


def cmd_build(args):
    """Build bank and export to SD card."""
    exported, failed = bank.build_bank(limit=args.limit, sd_path=args.sd)
    if args.eject and exported > 0:
        sd = args.sd or bank.find_sd_card()
        if sd:
            result = subprocess.run(["diskutil", "eject", sd], capture_output=True, text=True)
            if result.returncode == 0:
                print("SD card ejected.")
            else:
                print(f"WARNING: Eject may have failed. Check Finder before removing card.")


def cmd_stats(args):
    """Show database stats."""
    conn = db.connect()
    s = db.stats(conn)
    print(f"Total patches: {s['total']}")
    print(f"Scored: {s['scored']}")
    top = db.top_patches(conn, limit=1)
    if top:
        print(f"Top patch: [{top[0]['score']:.0f}] {top[0]['title']}")


def main():
    parser = argparse.ArgumentParser(
        description="AI-Curated ZOIA FX Bank Builder",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("fetch", help="Fetch patches from PatchStorage")
    sub.add_parser("score", help="Apply heuristic scoring")

    p_list = sub.add_parser("list", help="List top patches")
    p_list.add_argument("--limit", type=int, default=64)

    p_search = sub.add_parser("search", help="Search patches")
    p_search.add_argument("query")

    p_build = sub.add_parser("build", help="Build + export bank to SD")
    p_build.add_argument("--limit", type=int, default=64)
    p_build.add_argument("--sd", type=str, default=None, help="SD card path")
    p_build.add_argument("--eject", action="store_true", help="Eject SD after export")

    sub.add_parser("stats", help="Show database stats")

    args = parser.parse_args()

    commands = {
        "fetch": cmd_fetch,
        "score": cmd_score,
        "list": cmd_list,
        "search": cmd_search,
        "build": cmd_build,
        "stats": cmd_stats,
    }

    if args.command in commands:
        commands[args.command](args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
