#!/usr/bin/env python3
"""Stagebook API: static app/dist + JSON/media library under api/db/."""
from __future__ import annotations

import json
import os
import shutil
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
DIST = Path(os.environ.get("STAGEBOOK_DIST") or (PROJECT_ROOT / "app" / "dist")).resolve()
DB = Path(os.environ.get("STAGEBOOK_DB") or (ROOT / "db")).resolve()
PORT = int(os.environ.get("STAGEBOOK_PORT") or "8080")
HOST = os.environ.get("STAGEBOOK_HOST") or "127.0.0.1"
MAX_BACKUPS = 10


def ensure_db() -> None:
    DB.mkdir(parents=True, exist_ok=True)
    manifest = DB / "manifest.json"
    if manifest.exists():
        return
    seed_manifest = DIST / "manifest.json"
    seed_shows = DIST / "shows"
    if seed_manifest.exists() and seed_shows.exists():
        shutil.copy2(seed_manifest, manifest)
        shutil.copytree(seed_shows, DB / "shows", dirs_exist_ok=True)
        return
    empty = {
        "format": "stagebook-library",
        "version": 1,
        "shows": [],
    }
    manifest.write_text(json.dumps(empty, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def safe_db_path(rel: str) -> Path:
    rel = (rel or "").replace("\\", "/").lstrip("/")
    if not rel or ".." in rel.split("/"):
        raise ValueError("invalid path")
    target = (DB / rel).resolve()
    if not str(target).startswith(str(DB) + os.sep) and target != DB:
        raise ValueError("path escapes db")
    return target


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_library() -> dict:
    ensure_db()
    manifest_path = DB / "manifest.json"
    if not manifest_path.exists():
        return {"version": 1, "shows": []}
    manifest = read_json(manifest_path)
    shows = []
    for ref in manifest.get("shows") or []:
        rel = ref.get("path") or f"shows/{ref['id']}/show.json"
        show_path = safe_db_path(rel)
        if not show_path.exists():
            continue
        show = read_json(show_path)
        song_refs = list(show.get("songs") or [])
        songs = []
        for song_ref in song_refs:
            if isinstance(song_ref, dict) and song_ref.get("path"):
                song_path = show_path.parent / song_ref["path"]
                if song_path.exists():
                    songs.append(read_json(song_path))
            elif isinstance(song_ref, dict) and song_ref.get("id") and "cues" in song_ref:
                songs.append(song_ref)
        show["songs"] = songs
        if songs:
            shows.append(show)
    out = {"version": 1, "shows": shows}
    if manifest.get("workspace"):
        out["workspace"] = manifest["workspace"]
    return out


def list_asset_keys() -> list[str]:
    keys = []
    shows_dir = DB / "shows"
    if not shows_dir.exists():
        return keys
    for path in shows_dir.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(DB).as_posix()
        if rel.endswith(".json"):
            continue
        if "/backups/" in f"/{rel}/":
            continue
        keys.append(rel)
    return keys


def prune_show_tree(active_show_ids: set[str], active_song_keys: set[str]) -> None:
    shows_dir = DB / "shows"
    if not shows_dir.exists():
        return
    for show_dir in list(shows_dir.iterdir()):
        if not show_dir.is_dir():
            continue
        sid = show_dir.name
        if sid not in active_show_ids:
            shutil.rmtree(show_dir, ignore_errors=True)
            continue
        songs_dir = show_dir / "songs"
        if not songs_dir.exists():
            continue
        for song_dir in list(songs_dir.iterdir()):
            if not song_dir.is_dir():
                continue
            key = f"{sid}/{song_dir.name}"
            if key not in active_song_keys:
                shutil.rmtree(song_dir, ignore_errors=True)


def save_library(payload: dict, *, skip_backup: bool = False) -> dict:
    ensure_db()
    shows = payload.get("shows") or []
    workspace = payload.get("workspace")
    if not skip_backup and (DB / "manifest.json").exists():
        try:
            prev = load_library()
            if json.dumps(prev, ensure_ascii=False, sort_keys=True) != json.dumps(
                {"version": 1, **({"workspace": workspace} if workspace else {}), "shows": shows},
                ensure_ascii=False,
                sort_keys=True,
            ):
                backups = DB / "backups"
                backups.mkdir(parents=True, exist_ok=True)
                from datetime import datetime, timezone

                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                write_json(backups / f"bak-{stamp}.json", prev)
                existing = sorted(backups.glob("bak-*.json"), key=lambda p: p.name, reverse=True)
                for stale in existing[MAX_BACKUPS:]:
                    stale.unlink(missing_ok=True)
        except Exception:
            pass

    active_show_ids = set()
    active_song_keys = set()
    manifest_shows = []
    for show in shows:
        sid = show["id"]
        active_show_ids.add(sid)
        copy = json.loads(json.dumps(show))
        song_list = copy.pop("songs", []) or []
        copy["songs"] = [
            {"id": q["id"], "title": q.get("title") or "", "path": f"songs/{q['id']}/song.json"}
            for q in song_list
        ]
        write_json(DB / "shows" / sid / "show.json", copy)
        for song in song_list:
            qid = song["id"]
            active_song_keys.add(f"{sid}/{qid}")
            write_json(DB / "shows" / sid / "songs" / qid / "song.json", song)
        manifest_shows.append({"id": sid, "path": f"shows/{sid}/show.json"})

    prune_show_tree(active_show_ids, active_song_keys)
    manifest = {"format": "stagebook-library", "version": 1, "shows": manifest_shows}
    if workspace:
        manifest["workspace"] = workspace
    write_json(DB / "manifest.json", manifest)
    return {"ok": True, "showCount": len(shows)}


def json_bytes(data) -> bytes:
    return (json.dumps(data, ensure_ascii=False) + "\n").encode("utf-8")


class StagebookHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIST), **kwargs)

    def log_message(self, fmt: str, *args) -> None:
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))

    def _send(self, code: int, body: bytes, content_type: str = "application/json; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_json(self, code: int, data) -> None:
        self._send(code, json_bytes(data))

    def _read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0:
            return b""
        return self.rfile.read(length)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json(200, {"ok": True, "storage": "db", "path": str(DB)})
            return
        if parsed.path == "/api/library":
            try:
                self._send_json(200, load_library())
            except Exception as e:
                self._send_json(500, {"ok": False, "error": str(e)})
            return
        if parsed.path == "/api/assets":
            try:
                self._send_json(200, {"keys": list_asset_keys()})
            except Exception as e:
                self._send_json(500, {"ok": False, "error": str(e)})
            return
        if parsed.path == "/api/asset":
            qs = urllib.parse.parse_qs(parsed.query)
            key = (qs.get("key") or [""])[0]
            try:
                path = safe_db_path(key)
                if not path.is_file():
                    self._send_json(404, {"ok": False, "error": "not found"})
                    return
                data = path.read_bytes()
                ext = path.suffix.lower()
                mime = {
                    ".mp3": "audio/mpeg",
                    ".wav": "audio/wav",
                    ".m4a": "audio/mp4",
                    ".ogg": "audio/ogg",
                    ".flac": "audio/flac",
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                    ".png": "image/png",
                    ".webp": "image/webp",
                    ".mp4": "video/mp4",
                    ".webm": "video/webm",
                    ".mov": "video/quicktime",
                    ".json": "application/json",
                }.get(ext, "application/octet-stream")
                self._send(200, data, mime)
            except Exception as e:
                self._send_json(400, {"ok": False, "error": str(e)})
            return
        if parsed.path in ("/", "/index.html", "/走台本.html"):
            self.path = "/Stagebook.html"
        return SimpleHTTPRequestHandler.do_GET(self)

    def do_PUT(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/library":
            try:
                payload = json.loads(self._read_body().decode("utf-8") or "{}")
                qs = urllib.parse.parse_qs(parsed.query)
                skip = (qs.get("skipBackup") or ["0"])[0] in ("1", "true", "yes")
                result = save_library(payload, skip_backup=skip)
                self._send_json(200, result)
            except Exception as e:
                self._send_json(400, {"ok": False, "error": str(e)})
            return
        if parsed.path == "/api/asset":
            qs = urllib.parse.parse_qs(parsed.query)
            key = (qs.get("key") or [""])[0]
            try:
                path = safe_db_path(key)
                if path.suffix.lower() == ".json" or key.endswith(".json"):
                    raise ValueError("use /api/library for json")
                path.parent.mkdir(parents=True, exist_ok=True)
                data = self._read_body()
                path.write_bytes(data)
                self._send_json(200, {"ok": True, "key": key, "bytes": len(data)})
            except Exception as e:
                self._send_json(400, {"ok": False, "error": str(e)})
            return
        self._send_json(404, {"ok": False, "error": "not found"})

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/asset":
            qs = urllib.parse.parse_qs(parsed.query)
            key = (qs.get("key") or [""])[0]
            try:
                path = safe_db_path(key)
                if path.is_file():
                    path.unlink()
                self._send_json(200, {"ok": True})
            except Exception as e:
                self._send_json(400, {"ok": False, "error": str(e)})
            return
        self._send_json(404, {"ok": False, "error": "not found"})

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,PUT,DELETE,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


def main() -> None:
    if not DIST.exists():
        raise SystemExit(f"Missing {DIST}. Run: python app/build.py")
    ensure_db()
    server = ThreadingHTTPServer((HOST, PORT), StagebookHandler)
    print(f"Stagebook http://{HOST}:{PORT}  db={DB}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
