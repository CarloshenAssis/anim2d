"""Amostragem determinística. Um breakdown é uma chave intermediária explícita."""
import math
import random

CURVES = {"linear", "ease_in", "ease_out", "ease_in_out", "overshoot"}


def easing(t, curve="linear"):
    if not 0 <= t <= 1 or curve not in CURVES:
        raise ValueError("Curva ou tempo inválido")
    if t in (0, 1):
        return t
    if curve == "ease_in":
        return t * t
    if curve == "ease_out":
        return 1 - (1 - t) ** 2
    if curve == "ease_in_out":
        return t * t * (3 - 2 * t)
    if curve == "overshoot":
        return 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2
    return t


def sample(keys, frame, defaults):
    """Chaves esparsas herdam valores anteriores. arc eleva o meio do segmento em px."""
    previous = defaults.copy()
    previous_frame = 1
    for key in keys:
        target = {name: key.get(name, value) for name, value in previous.items()}
        end = key["frame"]
        if frame < end:
            t = easing((frame - previous_frame) / (end - previous_frame), key.get("curve", "linear"))
            values = {k: a + (target[k] - a) * t for k, a in previous.items()}
            if "controls" in key:
                c1, c2 = key["controls"]
                u = 1 - t
                for i, ch in enumerate(("x", "y")):
                    values[ch] = (u**3 * previous[ch] + 3*u*u*t*c1[i] +
                                  3*u*t*t*c2[i] + t**3 * target[ch])
            elif "y" in values:
                values["y"] -= key.get("arc", 0) * 4 * t * (1 - t)
            return values
        previous, previous_frame = target, end
    return previous


def shake(frame, config):
    if not config or not config["start"] <= frame <= config["end"]:
        return 0, 0
    rng = random.Random(f"{config.get('seed', 0)}:{frame}")
    amp = config["amplitude"]
    return rng.uniform(-amp, amp), rng.uniform(-amp, amp)


def rotate_scale(angle, scale):
    radians = math.radians(angle)
    return math.cos(radians) * scale, math.sin(radians) * scale
