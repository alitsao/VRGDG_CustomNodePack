"""Shared helpers for the code-music-video skill: project folder, ffmpeg discovery."""
import os
import shutil
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def project(argv=None):
    """Project folder from argv[1]; the remaining args are returned."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        raise SystemExit("Pass the project folder as the first argument.")
    return os.path.abspath(argv[0]), argv[1:]


def ffmpeg():
    for cand in (os.environ.get("CMV_FFMPEG"), shutil.which("ffmpeg")):
        if cand and os.path.isfile(cand):
            return cand
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("ffmpeg was not found. Install it or set CMV_FFMPEG to its path.")
