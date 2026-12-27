#!/usr/bin/env python3
"""THE FORGOTTEN - original procedural audio set (no third-party recordings).

Run: python3 tools/make_audio.py [output_dir]
Writes 16-bit mono WAV -> OGG with ffmpeg. All sounds are synthesized here.
"""
import math
import os
import random
import struct
import subprocess
import sys
import wave

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "godot", "THE_FORGOTTEN", "Assets", "Audio")
SR = 22050
os.makedirs(OUT, exist_ok=True)
rnd = random.Random(1998)
TAU = math.pi * 2


def noise():
    return rnd.random() * 2.0 - 1.0


def env(t, dur, attack=0.01, release=0.05):
    a = min(1.0, t / attack) if attack > 0 else 1.0
    r = min(1.0, (dur - t) / release) if release > 0 else 1.0
    return max(0.0, min(a, r))


def write(name, dur, fn):
    n = int(dur * SR)
    data = []
    lp = 0.0
    for i in range(n):
        t = i / SR
        v = fn(t, dur, i, n)
        v = max(-1.0, min(1.0, v))
        data.append(int(v * 32767))
    wav = os.path.join(OUT, name + ".wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", v) for v in data))
    ogg = os.path.join(OUT, name + ".ogg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "4", ogg], check=True)
    os.remove(wav)
    print("[AUDIO]", name, "%.2fs" % dur, os.path.getsize(ogg), "bytes")


# ---- ambient beds ------------------------------------------------------------
def wind(t, dur, i, n):
    # low-passed noise with slow gust modulation
    global _l1, _l2
    x = noise()
    _l1 += 0.035 * (x - _l1)
    _l2 += 0.004 * (_l1 - _l2)
    gust = 0.55 + 0.35 * math.sin(TAU * t / 9.0) + 0.15 * math.sin(TAU * t / 3.7 + 1.0)
    e = env(t, dur, 0.4, 0.4)
    return (_l2 * 7.0 + _l1 * 0.9) * gust * e


def factory(t, dur, i, n):
    hum = 0.20 * math.sin(TAU * 50 * t) + 0.11 * math.sin(TAU * 100 * t + 0.6) + 0.045 * math.sin(TAU * 150 * t)
    pulse = 0.65 + 0.2 * math.sin(TAU * 0.21 * t) + 0.12 * math.sin(TAU * 0.77 * t)
    rumble = _l1 * 2.2
    # distant irregular metallic ticks
    tick = 0.0
    k = int(t * 4.0)
    if k % int(3 + (k * 7) % 4) == 0:
        ph = (t * 4.0) % 1.0
        tick = 0.05 * math.exp(-ph * 22.0) * math.sin(TAU * (330 + 90 * (k % 3)) * ph)
    return (hum + rumble + tick) * pulse * env(t, dur, 0.6, 0.6)


def tunnel(t, dur, i, n):
    dr = 0.20 * math.sin(TAU * 38 * t) + 0.10 * math.sin(TAU * 57 * t + 0.4) + 0.05 * math.sin(TAU * 76 * t + 1.2)
    air = _l1 * 3.0
    drip = 0.0
    for k in range(1, 8):
        ct = k * 2.63 + 0.4 * math.sin(k * 3.1)
        dt = t - ct
        if 0 <= dt < 0.5:
            drip += 0.16 * math.exp(-dt * 14.0) * math.sin(TAU * (900 - 300 * dt) * dt)
    return (dr * 0.7 + air + drip) * env(t, dur, 0.5, 0.5)


def cinematic(t, dur, i, n):
    swell = min(1.0, t / (dur * 0.72)) ** 1.4
    drop = 1.0 if t < dur * 0.86 else max(0.0, (dur - t) / (dur * 0.14))
    drone = 0.22 * math.sin(TAU * 36.71 * t) + 0.15 * math.sin(TAU * 55.0 * t + 0.3) + 0.07 * math.sin(TAU * 73.42 * t)
    air = _l1 * 3.6
    # distant metal groans
    groan = 0.0
    for ct in (4.6, 8.9, 13.4, 18.0):
        dt = t - ct
        if 0 <= dt < 2.6:
            f = 105 + 22 * math.sin(dt * 2.3)
            groan += 0.16 * math.sin(TAU * f * dt) * math.exp(-dt * 0.9) * (0.6 + 0.4 * math.sin(dt * 13))
    # heartbeat-like sub pulse grows
    ph = (t * 1.15) % 1.0
    beat = 0.22 * math.exp(-ph * 16.0) * math.sin(TAU * 44 * ph) * swell if t > 3 else 0.0
    return (drone * (0.45 + 0.55 * swell) + air * (0.3 + 0.7 * swell) + groan + beat) * drop * env(t, dur, 0.9, 0.2)


def electric_loop(t, dur, i, n):
    b = 0.16 * math.sin(TAU * 120 * t) + 0.08 * math.sin(TAU * 240 * t) + 0.04 * math.sin(TAU * 360 * t)
    b += _l1 * 1.6 + 0.03 * noise() * (1 if math.sin(TAU * 3 * t) > 0.6 else 0)
    return b * env(t, dur, 0.15, 0.15)


def gen_ambients():
    global _l1, _l2
    for name, dur, fn, fade in (("amb_wind_outdoor", 22.0, wind, 0.9), ("amb_factory_hum", 18.0, factory, 0.8),
                                 ("amb_tunnel_drone", 20.0, tunnel, 0.8), ("amb_cinematic", 24.0, cinematic, 1.0),
                                 ("electric_hum_loop", 4.0, electric_loop, 0.2)):
        _l1 = 0.0
        _l2 = 0.0
        write(name, dur, fn)


# ---- one-shots ---------------------------------------------------------------
def footstep(name, dur, base, metal=True):
    def fn(t, dur, i, n):
        v = 0.0
        for dly, gain, freq in ((0.0, 1.0, base), (0.013, 0.45, base * 1.7), (0.027, 0.2, base * 2.4)):
            dt = t - dly
            if dt >= 0:
                v += gain * math.exp(-dt * (28 if metal else 38)) * (math.sin(TAU * freq * dt) + 0.4 * math.sin(TAU * freq * 2.51 * dt))
        click = noise() * math.exp(-t * 95.0) * (0.7 if metal else 0.45)
        ring = 0.08 * math.sin(TAU * base * 3.9 * t) * math.exp(-t * 12.0) if metal else 0.0
        return (v * 0.42 + click + ring) * env(t, dur, 0.002, 0.02)
    write(name, dur, fn)


def door_open(t, dur, i, n):
    v = _l1 * 2.2
    # creak sweeps and rattles
    if 0.08 < t < 1.35:
        u = (t - 0.08) / 1.27
        f = 150 + 110 * math.sin(u * math.pi) + 28 * math.sin(t * 34)
        v += 0.23 * math.sin(TAU * f * t) * (0.4 + 0.6 * abs(math.sin(t * 19))) * math.sin(u * math.pi)
    if t > 1.25:
        dt = t - 1.25
        v += 0.55 * math.exp(-dt * 15) * math.sin(TAU * 62 * dt)
        v += 0.20 * noise() * math.exp(-dt * 30)
    return v * env(t, dur, 0.03, 0.08)


def door_close(t, dur, i, n):
    v = _l1 * 1.8
    if t > 0.22:
        dt = t - 0.22
        v += 0.7 * math.exp(-dt * 18) * math.sin(TAU * 54 * dt) + 0.3 * noise() * math.exp(-dt * 40)
    return v * env(t, dur, 0.02, 0.12)


def ui_hover(t, dur, i, n):
    return 0.22 * math.sin(TAU * 760 * t) * math.exp(-t * 60)


def ui_click(t, dur, i, n):
    v = 0.32 * math.sin(TAU * 560 * t) * math.exp(-t * 38) + 0.18 * math.sin(TAU * 840 * t + 0.5) * math.exp(-t * 30)
    if t > 0.055:
        v += 0.18 * math.sin(TAU * 420 * (t - 0.055)) * math.exp(-(t - 0.055) * 50)
    return v


def ui_back(t, dur, i, n):
    return 0.28 * math.sin(TAU * 420 * t) * math.exp(-t * 32) + 0.14 * math.sin(TAU * 280 * t) * math.exp(-t * 24)


def flash_click(t, dur, i, n):
    return (0.5 * math.sin(TAU * 1400 * t) * math.exp(-t * 150) + 0.35 * noise() * math.exp(-t * 120)
            + (0.22 * math.sin(TAU * 900 * (t - 0.035)) * math.exp(-(t - 0.035) * 120) if t > 0.035 else 0))


def switch_click(t, dur, i, n):
    v = 0.55 * noise() * math.exp(-t * 120) + 0.35 * math.sin(TAU * 210 * t) * math.exp(-t * 45)
    if t > 0.07:
        v += 0.25 * math.sin(TAU * 150 * (t - 0.07)) * math.exp(-(t - 0.07) * 55)
    return v


def electric_zap(t, dur, i, n):
    v = 0.0
    gate = 1.0 if math.sin(TAU * 31 * t) > -0.2 else 0.15
    for f in (110, 220, 330, 550, 880):
        v += 0.08 * math.sin(TAU * f * t + math.sin(t * 41) * 2) * (0.4 + 0.6 * math.sin(t * 77 + f))
    return (v + 0.28 * noise()) * gate * math.exp(-t * 4.5) * env(t, dur, 0.004, 0.1)


def document_pickup(t, dur, i, n):
    v = 0.0
    if t < 0.45:
        v += 0.22 * noise() * (0.5 + 0.5 * math.sin(TAU * 23 * t)) * math.exp(-t * 5)
    if t > 0.22:
        dt = t - 0.22
        v += 0.18 * math.sin(TAU * 440 * dt) * math.exp(-dt * 5) + 0.10 * math.sin(TAU * 660 * dt) * math.exp(-dt * 6)
    return v * env(t, dur, 0.005, 0.12)


def chapter_sting(t, dur, i, n):
    swell = (t / 1.7) ** 2.2 if t < 1.7 else math.exp(-(t - 1.7) * 2.6)
    v = 0.25 * math.sin(TAU * 36.7 * t) + 0.18 * math.sin(TAU * 55 * t) + 0.08 * math.sin(TAU * 110 * t)
    v += _l1 * 2.5
    if t > 1.7:
        dt = t - 1.7
        v += 0.65 * math.exp(-dt * 8) * math.sin(TAU * 48 * dt) + 0.25 * noise() * math.exp(-dt * 16)
    return v * min(1.0, swell) * env(t, dur, 0.25, 0.4)


def game_over_sting(t, dur, i, n):
    v = 0.28 * math.sin(TAU * 36.7 * t) + 0.16 * math.sin(TAU * 49 * t + 0.4) + 0.07 * math.sin(TAU * 73.4 * t)
    v *= math.exp(-t * 0.75)
    if t > 0.4:
        v += 0.25 * noise() * math.exp(-(t - 0.4) * 6) * 0.4
    return v * env(t, dur, 0.08, 0.6)


def main():
    gen_ambients()
    for k in range(4):
        footstep("footstep_metal_%d" % (k + 1), 0.34, 78 + k * 9, True)
    for k in range(3):
        footstep("footstep_concrete_%d" % (k + 1), 0.26, 64 + k * 7, False)
    write("door_metal_open", 1.85, door_open)
    write("door_metal_close", 1.0, door_close)
    write("ui_hover", 0.09, ui_hover)
    write("ui_click", 0.18, ui_click)
    write("ui_back", 0.16, ui_back)
    write("flashlight_click", 0.14, flash_click)
    write("switch_click", 0.2, switch_click)
    write("electric_zap", 0.65, electric_zap)
    write("document_pickup", 0.9, document_pickup)
    write("chapter_sting", 3.8, chapter_sting)
    write("game_over_sting", 3.0, game_over_sting)
    with open(os.path.join(OUT, "LICENSE.txt"), "w") as f:
        f.write("THE FORGOTTEN - original procedural audio.\n"
                "All files in this folder were synthesized by tools/make_audio.py for this project.\n"
                "No third-party recordings or copyrighted film/game audio are used.\n"
                "License: same as the project (original work).\n")
    print("[AUDIO] done")


_ll1 = 0.0
_l1 = 0.0
_l2 = 0.0

if __name__ == "__main__":
    main()
