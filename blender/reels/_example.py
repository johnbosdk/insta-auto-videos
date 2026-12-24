"""Smallest working reel file (pipeline test). Real reels build a detailed set per scene, like ../manhole.py."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import *

def scene():
    box(mat("floor", (0.2, 0.18, 0.15), (0.38, 0.35, 0.3), bump=0.6, bscale=18), (20, 20, 0.1), (0, 0, -0.05))
    ball = cyl(mat("iron", (0.1, 0.09, 0.08), metal=0.9, rough=0.4), 0.8, 0.4, (0, 0, 0.3))
    def up(t):
        camera((-3 + t, -5, 3.5), (0, 0, 0.2), 55, 2.0)
    return up

run([scene] * 13)
