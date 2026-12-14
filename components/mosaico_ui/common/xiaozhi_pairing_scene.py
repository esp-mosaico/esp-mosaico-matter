# SPDX-FileCopyrightText: 2026 Espressif Systems (Shanghai) CO LTD
# SPDX-License-Identifier: Apache-2.0
"""Pairing content shared by initial setup and the XiaoZhi app."""

from pathlib import Path

from font_paths import DEJAVU_SANS, DEJAVU_SANS_BOLD
from scene_common import ASCII_PRINTABLE, image, label, layer

# Encodes https://xiaozhi.me/console/login?redirect=%2Fconsole%2Fagents
QR_IMAGE = str(Path(__file__).resolve().parent / "assets/xiaozhi_console_qr.png")


def append_pairing_title(objects, parent, title):
    objects.append(label(parent, 94, 8, 292, 48, title, size=28,
                         align="center", font=DEJAVU_SANS, font_link="embedded"))


def append_pairing_content(objects, parent, prefix):
    objects.append(image(parent, QR_IMAGE, 117, 69, 246, 246))
    rows = (
        (327, "Scan to open the console. Sign in or register."),
        (357, "Bind this device with the code below"),
    )
    for y, text in rows:
        objects.append(label(parent, 16, y, 448, 30, text, size=19,
                             color="#CFCFD5", align="center",
                             font=DEJAVU_SANS, font_link="embedded",
                             font_charset=ASCII_PRINTABLE))

    # Hide the unused label since clearing bound text can render a fallback glyph.
    status = len(objects)
    objects.append(layer(parent, 16, 412, 448, 30,
                         bind=f"{prefix}_status_visible"))
    objects.append(label(status, 0, 0, 448, 30, "Waiting for pairing code", size=19,
                         color="#CFCFD5", align="center", bind=f"{prefix}_status",
                         font=DEJAVU_SANS, font_link="embedded",
                         font_charset=ASCII_PRINTABLE))

    code = len(objects)
    objects.append(layer(parent, 24, 391, 432, 72, hidden=True,
                         bind=f"{prefix}_code_visible"))
    objects.append(label(code, 0, 0, 432, 72, "", size=60,
                         align="center", bind=f"{prefix}_code",
                         font=DEJAVU_SANS_BOLD, font_link="embedded",
                         font_charset="0123456789"))
