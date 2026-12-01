# SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
# SPDX-License-Identifier: Apache-2.0

from scene_common import button, container, image, label, layer, status_bar

ACCENT = "#FF4C01"
CARD = "#181819"
TEXT = "#FCFCFF"
MUTED = "#B7B7BE"

# Absolute coordinates in the 480x480 Hub scene, shared with the touch handler.
CONTROLS = (12, 60, 192, 192)
SLOTS = (248, 60, 220, 110)
LEVELS = (12, 268, 192, 180)
HIT_REGIONS = {
    "WLAN": (24, 72, 72, 72),
    "VIBRATION": (120, 72, 72, 72),
    "SCAN": (24, 168, 72, 72),
    "VOLUME": (28, 276, 64, 152),
    "BRIGHTNESS": (124, 276, 64, 152),
}


def write_quick_hit_regions(path):
    lines = ["/* Generated from the Hub GSP layout. */", "#pragma once", ""]
    for name, rect in HIT_REGIONS.items():
        coords = ", ".join(str(value) for value in rect)
        lines.append(f"#define MOSAIC_QUICK_{name}_RECT {{ {coords} }}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _local(rect, card):
    x, y, w, h = rect
    return x - card[0], y - card[1], w, h


def _add(objs, obj):
    objs.append(obj)
    return len(objs) - 1


def _slot(objs, card, center, side, assets):
    name = f"quick_slot_{side.lower()}"
    badge = _add(objs, layer(card, center - 36, 19, 72, 72, name=name))
    empty = _add(objs, layer(
        badge, 0, 0, 72, 72, name=f"{name}_empty",
        bind=f"{name}_empty_visible", bind_target="visible",
    ))
    objs.append(image(empty, f"{assets}/control_center/slot{side}.png", 0, 0, 72, 72))
    occupied = _add(objs, layer(
        badge, 0, 0, 72, 72, name=f"{name}_occupied", hidden=True,
        bind=f"{name}_occupied_visible", bind_target="visible",
    ))
    objs.append(container(occupied, 0, 0, 72, 72, bg=ACCENT, radius=36))
    objs.append(label(occupied, 0, 14, 72, 27, side, size=24, align="center", color="#FFFFFF"))
    # Bake the small caption into an image, as in the existing EMPTY artwork.
    objs.append(image(occupied, f"{assets}/control_center/slot_inserted.png", 0, 41, 72, 18))


def _level(objs, card, kind, title, value, icon, icon_size, assets):
    x, y, w, h = _local(HIT_REGIONS[kind.upper()], LEVELS)
    name = f"quick_{kind}"
    objs.append(container(card, x, y, w, h, bg="#3B3C3D", radius=28))
    objs.append({
        "type": "progress", "parent": card, "x": x, "y": y, "w": w, "h": h,
        "value": value, "min": 0, "max": 100, "vertical": True,
        "bind": f"{name}_fill", "name": f"{name}_fill", "fg_color": "#EDEFF2",
    })
    objs.append(image(card, f"{assets}/control_center/capsule_mask_72.png", x, y, w, h))
    objs.append(image(card, f"{assets}/control_center/{icon}.png",
                      x + (w - icon_size) // 2, y + h - 8 - icon_size, icon_size, icon_size))
    objs.append({
        "type": "slider", "parent": card, "x": x, "y": y, "w": w, "h": h,
        "value": value, "min": 0, "max": 100, "vertical": True,
        "name": f"{name}_input", "fg_color": "#00000000", "bg_color": "#00000000",
        "knob": False, "opacity": 0, "radius": 28, "track_size": w,
    })
    objs.append(label(card, x - 16, 160, 96, 20, title, size=16, align="center", color=MUTED))


def _scan_button(objs, card):
    action = "quick_scan_matter"
    fill = "#3B3C3D"
    scan = _add(objs, button(card, *_local(HIT_REGIONS["SCAN"], CONTROLS), "",
                             bg=fill, radius=36, name="quick_scan", callback=action))
    for x, y, w, h in (
        (17, 17, 11, 3), (17, 17, 3, 11), (44, 17, 11, 3), (52, 17, 3, 11),
        (17, 52, 11, 3), (17, 44, 3, 11), (44, 52, 11, 3), (52, 44, 3, 11),
    ):
        objs.append(container(scan, x, y, w, h, bg=TEXT, radius=1))
    for x, y in ((26, 26), (38, 26), (26, 38)):
        objs.append(container(scan, x, y, 8, 8, bg=TEXT, radius=1))
        objs.append(container(scan, x + 2, y + 2, 4, 4, bg=fill))
    for x, y, w, h in ((38, 38, 4, 4), (44, 38, 3, 9), (38, 44, 4, 3)):
        objs.append(container(scan, x, y, w, h, bg=TEXT))


def build_quick_settings(objs, parent, assets):
    objs.append(container(parent, 0, 0, 480, 472, bg="#272727", radius=60))
    objs.append(container(parent, 0, 0, 480, 54, bg="#272727"))
    status = _add(objs, layer(parent, 0, 0, 480, 54))
    status_bar(objs, status, assets, time_name="quick_status_time",
               bind_prefix="quick_status", y=7)

    controls = _add(objs, container(parent, *CONTROLS, bg=CARD, radius=36))
    for name, icon in (("wlan", "wifi"), ("vibration", "vibOn")):
        x, y, w, h = _local(HIT_REGIONS[name.upper()], CONTROLS)
        action = f"quick_{name}_toggle"
        objs.append(container(controls, x, y, w, h, bg=ACCENT, radius=36,
                              name=f"quick_{name}", bind=f"quick_{name}_color",
                              callback=action))
        objs.append(image(controls, f"{assets}/control_center/{icon}.png",
                          x + 16, y + 16, 40, 40, callback=action))
    _scan_button(objs, controls)

    slots = _add(objs, container(parent, *SLOTS, bg=CARD, radius=36))
    _slot(objs, slots, 55, "L", assets)
    _slot(objs, slots, 165, "R", assets)
    levels = _add(objs, container(parent, *LEVELS, bg=CARD, radius=36))
    _level(objs, levels, "volume", "Volume", 41, "soundLow_active", 36, assets)
    _level(objs, levels, "brightness", "Brightness", 58, "sunSemi_active", 30, assets)
    objs.append(image(parent, f"{assets}/icons/up_chevron.png", 228, 447, 24, 24,
                      name="quick_up_chevron"))

    feedback = _add(objs, layer(
        parent, 0, 0, 480, 54, hidden=True, name="quick_feedback",
        bind="quick_feedback_visible", bind_target="visible",
    ))
    objs.append(label(feedback, 120, 14, 240, 30, "", size=18, align="center",
                      name="quick_feedback_text", bind="quick_feedback_text",
                      font_charset="Wi-Fi OnOffVibrationTry again"))
