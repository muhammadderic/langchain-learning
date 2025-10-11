"""Lightweight caption/transcript loader backed by yt-dlp (no video or ASR)."""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from typing import Sequence

from yt_dlp import YoutubeDL

from src.ingestion.base import SourceDocument, SourceLoader, normalize_text

_TAG_RE = re.compile(r"<[^>]+>")
_SOUND_CUE_RE = re.compile(r"\[[^\]]+\]")
_TIMESTAMP_LINE_RE = re.compile(
    r"^\d{1,2}:\d{2}(?::\d{2})?[.,]\d{3}\s*-->\s*\d{1,2}:\d{2}(?::\d{2})?[.,]\d{3}"
)


def _clean_caption_line(line: str, strip_sound_cues: bool = True) -> str:
    cleaned = _TAG_RE.sub("", line)
    if strip_sound_cues:
        cleaned = _SOUND_CUE_RE.sub("", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _parse_json3(path: Path, strip_sound_cues: bool = True) -> str:
    payload = json.loads(path.read_text(encoding="utf-8"))
    events = payload.get("events", [])
    lines: list[str] = []

    for event in events:
        segs = event.get("segs")
        if not segs:
            continue
        raw_line = "".join(str(seg.get("utf8", "")) for seg in segs)
        cleaned = _clean_caption_line(raw_line, strip_sound_cues=strip_sound_cues)
        if cleaned and (not lines or lines[-1] != cleaned):
            lines.append(cleaned)

    return "\n".join(lines)


def _parse_text_captions(path: Path, strip_sound_cues: bool = True) -> str:
    lines: list[str] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        stripped = raw_line.strip()
        if (
            not stripped
            or stripped.startswith(("WEBVTT", "Kind:", "Language:", "NOTE"))
            or stripped.isdigit()
            or _TIMESTAMP_LINE_RE.match(stripped)
        ):
            continue
        cleaned = _clean_caption_line(stripped, strip_sound_cues=strip_sound_cues)
        if cleaned and (not lines or lines[-1] != cleaned):
            lines.append(cleaned)

    return "\n".join(lines)


class YouTubeTranscriptLoader(SourceLoader):
    """Extracts captions/subtitles from a video/audio URL via yt-dlp."""

    def __init__(
        self,
        url: str,
        languages: Sequence[str] = ("en",),
        prefer_manual_subs: bool = True,
        strip_sound_cues: bool = True,) -> None:
        cleaned_url = url.strip()
        if not cleaned_url:
            raise ValueError("URL cannot be empty.")
        self.url = cleaned_url
        self.languages = list(languages) if languages else ["en"]
        self.prefer_manual_subs = prefer_manual_subs
        self.strip_sound_cues = strip_sound_cues

    def load(self) -> SourceDocument:
        with tempfile.TemporaryDirectory(prefix="lsc_subs_") as tmp_dir:
            out_template = str(Path(tmp_dir) / "%(id)s")
            ydl_opts = {
                "skip_download": True,
                "writesubtitles": self.prefer_manual_subs,
                "writeautomaticsub": True,
                "subtitleslangs": self.languages,
                "subtitlesformat": "json3/vtt/srt/best",
                "outtmpl": out_template,
                "noplaylist": True,
                "quiet": True,
                "no_warnings": True,
            }

            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=True)

            if not info:
                raise RuntimeError("Could not extract metadata from URL.")

            title = str(info.get("title") or info.get("id") or "Untitled Lecture")
            video_id = str(info.get("id") or "")
            duration = info.get("duration")

            sub_files = sorted(Path(tmp_dir).glob("*"))
            if not sub_files:
                raise RuntimeError(
                    "No captions or subtitles were available for this URL with yt-dlp."
                )

            json3_files = [p for p in sub_files if p.suffix == ".json3"]
            if json3_files:
                extracted = _parse_json3(json3_files[0], strip_sound_cues=self.strip_sound_cues)
            else:
                extracted = _parse_text_captions(
                    sub_files[0], strip_sound_cues=self.strip_sound_cues
                )

            normalized = normalize_text(extracted)
            if not normalized:
                raise RuntimeError("Subtitle file contained no usable transcript text.")

            return SourceDocument(
                title=title,
                text=normalized,
                source_kind="youtube",
                source_ref=self.url,
                metadata={
                    "video_id": video_id,
                    "duration_seconds": duration,
                    "caption_file": sub_files[0].name,
                },
            )