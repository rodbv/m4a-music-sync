"""Drawing of the innioasis M2 player, with a song on its screen."""

import time
from pathlib import PurePosixPath

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen

from m4a_music_sync.states import SoundState, State
from m4a_music_sync.window.skins.base import CENTER, LEFT, RIGHT, DemiBold, font, polygon, text_in
from m4a_music_sync.window.skins.wheel import BUTTON, MARGIN, PROGRESS, WHEEL, wheel_center

WIDTH_TO_HEIGHT = 0.405
WHITE, GRAY, BLUE = "#f4f4f6", "#c9c9d0", "#2f55ff"
CONTROLS, PLAY = 0.47, 0.058  # Height of the small play button, and its radius.


def clock_text(seconds):
    return time.strftime("%H:%M:%S", time.gmtime(seconds))


def file_name(track):
    """The name that the player shows."""
    if track.state == State.PLAYLIST:
        return track.title
    return PurePosixPath(track.path).name or f"{track.title}.m4a"


def fit_m2(area):
    """The largest player that fits in the area, in its center."""
    height = min(area.height(), area.width() / WIDTH_TO_HEIGHT)
    body = QRectF(0, 0, height * WIDTH_TO_HEIGHT, height)
    body.moveCenter(area.center())
    return body


def paint_song_on_m2(p, skin, body, outline):
    """Draw the player with the large song of the view model on its screen."""
    view = skin.view
    track, tracks = view.hero, view.tracks
    skin.player_place = p.worldTransform(), body
    sounds = track is not None and track is view.sound_track
    paint_m2(
        p,
        body,
        outline,
        track,
        cover=lambda size: skin.covers.get(track, size),
        position=tracks.index(track) + 1 if track in tracks else 0,
        count=len(tracks),
        seconds=view.sound_position if sounds else 0,
        sound=view.sound if sounds else SoundState.STOPPED,
        clock=view.clock,
    )
    paint_connection(p, body, *view.connection)
    paint_storage(p, body, view.storage)


def paint_connection(p, body, label, mood):
    """A label between the screen and the wheel. A disconnected player is dark, but not its
    play buttons, because the sound comes from the computer.
    """
    w = body.width()
    p.setPen(Qt.PenStyle.NoPen)
    if mood == "off":
        p.setBrush(QColor(0, 0, 0, 90))
        shade = QPainterPath()  # The circles inside the shape stay without the shade.
        shade.addRoundedRect(body, w * 0.05, w * 0.05)
        play = QPointF(body.center().x(), body.y() + body.height() * CONTROLS)
        shade.addEllipse(play, w * PLAY, w * PLAY)
        shade.addEllipse(wheel_center(body), w * BUTTON, w * BUTTON)
        p.drawPath(shade)
    color = {"off": "#a0a0aa", "busy": "#ff4040", "ok": "#5dff7a"}[mood]
    area = QRectF(0, 0, w * 0.74, w * 0.125)
    area.moveCenter(QPointF(body.center().x(), body.y() + body.height() * 0.545))
    p.setBrush(QColor("#1b1b20"))
    p.setPen(QPen(QColor(color), 1.5))
    p.drawRoundedRect(area, area.height() / 2, area.height() / 2)
    dot = QPointF(area.x() + area.height() * 0.6, area.center().y())
    p.setBrush(QColor(color) if mood != "off" else Qt.BrushStyle.NoBrush)
    p.drawEllipse(dot, w * 0.02, w * 0.02)
    text_in(p, area.adjusted(w * 0.07, 0, 0, 0), CENTER, label, font(w * 0.062, DemiBold), color)


def paint_storage(p, body, lines):
    w = body.width()
    for number, line in enumerate(lines):
        area = QRectF(body.x() + w * 0.1, 0, w * 0.8, w * 0.09)
        middle = body.y() + body.height() * (0.598 + 0.031 * number)
        area.moveCenter(QPointF(body.center().x(), middle))
        text_in(p, area, CENTER, line, font(w * 0.056, DemiBold), GRAY)


def paint_m2(p, body, outline, track, cover, position, count, seconds, sound, clock):
    """Draw the player in `body`. `cover` receives a size and returns the picture."""
    x, y, w, h = body.x(), body.y(), body.width(), body.height()
    paint_body(p, body, outline)

    def row(center, height):
        return QRectF(x + w * MARGIN, y + h * center - height / 2, w * (1 - 2 * MARGIN), height)

    small = font(w * 0.066, DemiBold)
    text_in(p, row(0.05, 16), LEFT, time.strftime("%H:%M"), small, WHITE)
    battery = QRectF(x + w * 0.79, y + h * 0.05 - w * 0.025, w * 0.09, w * 0.05)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(WHITE))
    p.drawRoundedRect(battery, 2, 2)
    p.drawRect(QRectF(battery.right(), battery.center().y() - 1.5, 2, 3))

    if track:
        text_in(p, row(0.094, 18), CENTER, file_name(track), font(w * 0.07, DemiBold), WHITE)
        size = int(w * 0.58)
        p.drawPixmap(int(x + (w - size) / 2), int(y + h * 0.12), cover(size))
        played = min(seconds / track.duration, 1) if track.duration else 0
        paint_progress(p, row(PROGRESS, 4), played)
        times, tiny = row(0.42, 14), font(w * 0.054, DemiBold)
        text_in(p, times, LEFT, clock_text(seconds), tiny, GRAY)
        middle = "carregando" if sound == SoundState.LOADING else f"{position:04d}/{count:04d}"
        text_in(p, times, CENTER, middle, tiny, GRAY)
        text_in(p, times, RIGHT, clock_text(track.duration), tiny, GRAY)
        paint_controls(p, row(CONTROLS, w * 0.13), w, sound, clock)
    else:
        text_in(p, row(0.24, 20), CENTER, "sem música", small, "#77777f")
    paint_wheel(p, wheel_center(body), w)
    paint_glare(p, body)


def paint_body(p, body, outline):
    w = body.width()
    metal = QLinearGradient(body.topLeft(), body.topRight())
    for place, color in ((0, "#3a3a3e"), (0.06, "#161618"), (0.94, "#1c1c1f"), (1, "#454549")):
        metal.setColorAt(place, QColor(color))
    p.setPen(QPen(QColor(outline), 2))
    p.setBrush(metal)
    p.drawRoundedRect(body, w * 0.05, w * 0.05)
    p.setPen(QPen(QColor("#3d3d42"), 1))
    p.setBrush(QColor("#050506"))
    p.drawRoundedRect(body.adjusted(w * 0.035, w * 0.035, -w * 0.035, -w * 0.035), 7, 7)


def paint_progress(p, area, played):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(WHITE))
    p.drawRoundedRect(area, 2, 2)
    done = area.width() * played
    p.setBrush(QColor(BLUE))
    p.drawRoundedRect(QRectF(area.x(), area.y(), done, area.height()), 2, 2)
    p.setBrush(QColor("#9cc4ff"))
    p.drawEllipse(QPointF(area.x() + done, area.center().y()), 4.5, 4.5)


def paint_controls(p, area, w, sound, clock):
    center, radius = area.center(), w * PLAY
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(WHITE))
    p.drawEllipse(center, radius, radius)
    p.setBrush(QColor("black"))
    x, y, half = center.x(), center.y(), radius / 2
    if sound == SoundState.PLAYING:
        for side in (-1, 1):
            p.drawRect(QRectF(x + side * radius * 0.3 - 1, y - half, 2, radius))
    elif sound == SoundState.LOADING:
        p.setPen(QPen(QColor(BLUE), 2.5))
        circle = QRectF(x - radius, y - radius, radius * 2, radius * 2)
        p.drawArc(circle, int(-clock * 360 * 16) % 5760, 100 * 16)
    else:
        left = x - half * 0.7
        p.drawPolygon(polygon((left, y - half), (x + half, y), (left, y + half)))
    text_in(p, area, RIGHT, "NOR", font(w * 0.06, DemiBold), WHITE)
    p.setPen(QPen(QColor(WHITE), 1.6))
    p.setBrush(Qt.BrushStyle.NoBrush)
    circle = QRectF(area.x(), center.y() - w * 0.035, w * 0.07, w * 0.07)
    p.drawArc(circle, 30 * 16, 135 * 16)
    p.drawArc(circle, 210 * 16, 135 * 16)


def paint_wheel(p, center, w):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#4b4b50"))
    p.drawEllipse(center, w * WHEEL, w * WHEEL)
    p.setBrush(QColor("#050506"))
    p.drawEllipse(center, w * BUTTON, w * BUTTON)
    p.setPen(QPen(QColor("#d8d8dd"), 1.6))
    p.setBrush(Qt.BrushStyle.NoBrush)
    tip, far = w * 0.025, w * 0.235
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        at = QPointF(center.x() + dx * far, center.y() + dy * far)
        p.drawPolyline(
            polygon(
                (at.x() - tip * (dx + dy), at.y() - tip * (dy - dx)),
                (at.x() + tip * dx, at.y() + tip * dy),
                (at.x() - tip * (dx - dy), at.y() - tip * (dy + dx)),
            )
        )
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(WHITE))
    size, x, y = w * 0.03, center.x(), center.y()
    p.drawPolygon(
        polygon((x - size * 1.4, y - size), (x + size * 0.2, y), (x - size * 1.4, y + size))
    )
    for shift in (0.5, 1.2):
        p.drawRect(QRectF(x + size * shift, y - size, 1.6, size * 2))


def paint_glare(p, body):
    """Light on the glass, to the right side."""
    x, y, w, h = body.x(), body.y(), body.width(), body.height()
    p.save()
    clip = QPainterPath()
    clip.addRoundedRect(body.adjusted(w * 0.04, w * 0.04, -w * 0.04, -w * 0.04), 7, 7)
    p.setClipPath(clip)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 255, 16))
    p.drawPolygon(
        polygon((x + w * 0.72, y), (x + w, y), (x + w, y + h), (x + w * 0.9, y + h * 0.75))
    )
    p.restore()
