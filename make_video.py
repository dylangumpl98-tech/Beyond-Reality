import math, os, random, subprocess, wave
from multiprocessing import Pool
import numpy as np

W, H, FPS, RATE = 1920, 1080, 30, 24000
INK = "#231F33"

SCENES = [
    ("bedroom", "What if gravity switched off for one minute, every single day?"),
    ("float",   "At seven fifteen, your alarm rings, and your whole bedroom lifts off the floor."),
    ("city",    "Outside, cars drift over rooftops, and nobody knows when to grab on."),
    ("fall",    "Then the minute ends. And everything that went up comes down."),
]

def rect(x, y, w, h, fill, r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{INK}" stroke-width="7"/>'

def circle(x, y, r, fill):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{INK}" stroke-width="7"/>'

def limb(x1, y1, x2, y2, color, width):
    line = f'x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke-linecap="round"'
    return (f'<line {line} stroke="{INK}" stroke-width="{width + 14}"/>'
            f'<line {line} stroke="{color}" stroke-width="{width}"/>')

def person(x, y, t, shirt, skin="#F2B48C", arms=0.0, tilt=0.0, scale=1.0):
    """arms: 0 = down, 1 = raised. (x, y) is between the feet."""
    bob = math.sin(t * 3) * 4
    hx, hy = 110 * math.sin(0.35 + arms * 2.2), 110 * math.cos(0.35 + arms * 2.2)
    blink = (t % 2.8) < 0.12
    eyes = "".join(
        f'<ellipse cx="{e}" cy="-330" rx="8" ry="{2 if blink else 11}" fill="{INK}"/>'
        for e in (-24, 24))
    mouth = (circle(0, -292, 14, INK) if arms > 0.5 else
             f'<path d="M-20 -296 Q0 -282 20 -296" fill="none" stroke="{INK}" stroke-width="7"/>')
    return (f'<g transform="translate({x} {y + bob}) scale({scale}) rotate({tilt} 0 -180)">'
            + limb(-30, -110, -42, -10, "#3A4A7A", 38)
            + limb(30, -110, 42, -10, "#3A4A7A", 38)
            + limb(-55, -235, -55 - hx, -235 + hy, skin, 28)
            + limb(55, -235, 55 + hx, -235 + hy, skin, 28)
            + rect(-68, -265, 136, 170, shirt, 45)
            + circle(0, -325, 76, skin)
            + f'<path d="M-76 -335 Q-60 -425 20 -400 Q85 -385 76 -325 Q20 -375 -76 -335Z" fill="#4A2E2A"/>'
            + eyes + mouth + '</g>')

def bedroom(t, lift):
    sky = "#1E2A5A" if lift == 0 else "#FFB46B"
    s = rect(0, 0, W, H, "#7C6BAE") + rect(0, 820, W, 260, "#C98F5E")
    s += rect(1200, 160, 460, 360, sky, 12) + circle(1520, 260, 55, "#FFF1B8")
    s += limb(1430, 165, 1430, 515, "#EDE6F7", 14)
    def up(x, y, speed):
        return y - lift * speed + math.sin(t * 2 + x) * 14 * lift
    # bed
    by = up(200, 650, 120)
    s += rect(170, by, 620, 170, "#E4576B", 30) + rect(200, by - 40, 190, 80, "#FFFFFF", 35)
    # lamp and books
    ly = up(900, 640, 300)
    s += rect(890, ly + 70, 30, 120, "#555070") + rect(850, ly, 110, 90, "#FFD166", 20)
    for i, c in enumerate(["#2EC4B6", "#F77F5A", "#8AC926"]):
        bx, y = 1050 + i * 190, up(1050 + i * 70, 800, 220 + i * 110)
        s += f'<g transform="rotate({lift * (i + 1) * 20 * math.sin(t)} {bx + 60} {y})">{rect(bx, y, 120, 40, c, 6)}</g>'
    return s

def city(t, p, falling):
    s = rect(0, 0, W, H, "#7FD1F5")
    for i in range(4):
        cx = (i * 560 + t * 30) % (W + 400) - 200
        for dx, r in ((0, 55), (60, 75), (130, 50)):
            s += f'<circle cx="{cx + dx}" cy="{170 + i % 2 * 90}" r="{r}" fill="#FFFFFF"/>'
    rng = random.Random(7)
    for i in range(8):
        h = rng.randint(280, 560)
        x = i * 245 - 20
        s += rect(x, 880 - h, 215, h, ["#5B5F97", "#FF8C61", "#6A994E", "#B56576"][i % 4], 10)
        for wx in (35, 125):
            for wy in range(880 - h + 40, 820, 100):
                s += rect(x + wx, wy, 50, 55, "#FFF3B0", 6)
    s += rect(0, 880, W, 200, "#55596E")
    for i, c in enumerate(["#FFCA3A", "#E4576B", "#2EC4B6"]):
        rise = p * (380 + i * 90)
        if falling:
            rise = (380 + i * 90) * max(0, 1 - (p * 1.8) ** 2)
        x, y = 260 + i * 620, 860 - rise
        angle = math.sin(t + i) * 12 if rise > 0 else 0
        s += (f'<g transform="rotate({angle} {x + 140} {y})">' + rect(x, y - 80, 280, 80, c, 25)
              + rect(x + 60, y - 140, 150, 70, c, 25) + circle(x + 60, y, 34, "#333344")
              + circle(x + 220, y, 34, "#333344") + '</g>')
    return s

def draw(kind, t, p):
    ease = p * p * (3 - 2 * p)
    if kind == "bedroom":
        body = bedroom(t, 0) + person(1000, 960, t, "#2EC4B6")
    elif kind == "float":
        body = bedroom(t, ease) + person(1000, 960 - ease * 380, t, "#2EC4B6",
                                         arms=min(1, p * 2), tilt=ease * 24)
    elif kind == "city":
        body = city(t, ease, False) + person(520, 900 - ease * 300, t, "#FFCA3A", arms=1,
                                             tilt=math.sin(t) * 18, scale=0.8)
    else:
        drop = max(0, 1 - (p * 1.8) ** 2)
        body = city(t, p, True) + person(960, 1000 - drop * 450, t, "#E4576B",
                                         arms=1 if drop > 0 else 0, tilt=drop * 30, scale=0.85)
    zoom = 1 + 0.08 * ease
    shake = math.sin(t * 60) * 12 if kind == "fall" and 0.55 < p < 0.68 else 0
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<g transform="translate({W/2 + shake} {H/2}) scale({zoom}) translate({-W/2} {-H/2})">'
            f'{body}</g></svg>')

def render(job):
    number, kind, t, p = job
    subprocess.run(["rsvg-convert", "-o", f"frames/{number:05d}.png"],
                   input=draw(kind, t, p).encode(), check=True)

def narrate():
    if os.environ.get("NO_VOICE"):  # test mode only
        return [np.zeros(int(RATE * 5.5), dtype=np.float32) for _ in SCENES]
    from kokoro import KPipeline
    voice = KPipeline(lang_code="a")
    return [np.concatenate([np.asarray(a) for _, _, a in voice(text, voice="am_michael")])
            for _, text in SCENES]

def main():
    os.makedirs("frames", exist_ok=True)
    jobs, track = [], []
    for (kind, _), audio in zip(SCENES, narrate()):
        count = math.ceil((len(audio) / RATE + 0.6) * FPS)
        for i in range(count):
            jobs.append((len(jobs), kind, i / FPS, i / max(1, count - 1)))
        track.append(np.pad(audio, (0, int(count / FPS * RATE) - len(audio))))
    sound = (np.clip(np.concatenate(track), -1, 1) * 32767).astype(np.int16)
    with wave.open("voice.wav", "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE)
        f.writeframes(sound.tobytes())
    with Pool() as pool:
        pool.map(render, jobs, chunksize=8)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                    "-i", "frames/%05d.png", "-i", "voice.wav", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                    "beyond_reality_test.mp4"], check=True)
    print(f"Done: {len(jobs) / FPS:.1f} seconds")

if __name__ == "__main__":
    main()
