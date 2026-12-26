"""What all skins share: the place of everything, the controls, the song list and drawing helpers.

A skin chooses colors, fonts and shapes. The positions are the same in all of them.
"""

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPixmap, QPolygonF
from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton, QScrollArea, QWidget

from m4a_music_sync.states import STAGES, SearchIn, State
from m4a_music_sync.updates import current_version
from m4a_music_sync.window.skins.wheel import control_at
from m4a_music_sync.window.view_model import DELETED, ORDERS, SEARCHES

Black = QFont.Weight.Black
Bold = QFont.Weight.Bold
DemiBold = QFont.Weight.DemiBold
Normal = QFont.Weight.Normal
CENTER = Qt.AlignmentFlag.AlignCenter
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter

EDGE = 24  # Free space on the sides of the window.
LIST_LEFT = 348  # Start of the column of the search and the list, beside the player.
STAGES_TOP, STAGES_HEIGHT = 108, 34
TOOLS_TOP = 152
LIST_TOP = 190
STATUS_HEIGHT = 76


def font(size, weight=Normal, italic=False, family="Fira Sans"):
    result = QFont(family)
    result.setPixelSize(int(size))
    result.setWeight(weight)
    result.setItalic(italic)
    return result


def mono(size, weight=Black):
    return font(size, weight, family="JetBrains Mono")


def text(p, x, y, value, f, color, width=None):
    """Draw one line. With a width, a long text ends with an ellipsis."""
    if width is not None:
        value = QFontMetrics(f).elidedText(value, Qt.TextElideMode.ElideRight, int(width))
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(QPointF(x, y), value)


def text_in(p, area, align, value, f, color):
    value = QFontMetrics(f).elidedText(value, Qt.TextElideMode.ElideRight, int(area.width()))
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(area, align, value)


def polygon(*points):
    return QPolygonF([QPointF(*point) for point in points])


def slanted(x, y, w, h, slant):
    return polygon((x + slant, y), (x + w + slant, y), (x + w, y + h), (x, y + h))


def smooth(p):
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)


HELP = (
    "1. Digite o nome de uma música e aperte BUSCAR",
    "2. Clique em uma música e aperte o play do player para ouvir",
    "3. Aperte BAIXAR nas músicas que você quer",
    "4. Conecte o player: as músicas vão para ele sozinhas",
    "Quer várias de uma vez? Aperte PLAYLISTS e busque uma",
)


PLACES = {
    SearchIn.SONGS: "Só músicas publicadas",
    SearchIn.VIDEOS: "Tudo, com covers e versões de fãs",
    SearchIn.PLAYLISTS: "Playlists e álbuns",
    SearchIn.PLAYER: "Todas as músicas do player",
}
SONG_HEIGHT = 58


def paint_pencil(p, center, color):
    p.save()
    p.translate(center)
    p.rotate(45)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawRect(QRectF(-2.5, -8, 5, 3))
    p.drawRect(QRectF(-2.5, -4, 5, 8))
    p.drawPolygon(polygon((-2.5, 5), (2.5, 5), (0, 9)))
    p.restore()


class SongList(QWidget):
    """Draws only the visible songs, so a long playlist is not slow."""

    def __init__(self, skin):
        super().__init__()
        self.skin = skin
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def fit(self, width):
        height = len(self.skin.view.shown) * SONG_HEIGHT or self.skin.scroll.height()
        self.setFixedSize(width, height)

    def area(self, index):
        return QRectF(0, index * SONG_HEIGHT, self.width(), SONG_HEIGHT)

    def edit_button_at(self, index, point):
        return self.skin.edit_button(self.area(index)).contains(point)

    def add_button_at(self, index, point):
        return self.skin.add_button(self.area(index)).contains(point)

    def mousePressEvent(self, event):
        index = int(event.position().y() // SONG_HEIGHT)
        if index >= len(self.skin.view.shown):
            return
        track = self.skin.view.shown[index]
        on_button = self.skin.download_button(self.area(index)).contains(event.position())
        if track.state == State.PLAYLIST:
            self.skin.open_playlist.emit(track.video_id)
        elif track.state == State.FOUND and on_button:
            self.skin.download.emit(track.video_id)
        elif track.state == State.STORED and self.edit_button_at(index, event.position()):
            self.skin.edit.emit(track)
        elif track.state == State.STORED and self.add_button_at(index, event.position()):
            self.skin.add_to_playlist.emit(track, event.globalPosition().toPoint())
        elif track.state == State.DELETED and on_button:
            self.skin.restore.emit(track)
        elif track.state == State.STORED and on_button:
            self.skin.play_song.emit(track)
        else:
            self.skin.select.emit(track)
        self.skin.refresh()

    def paintEvent(self, event):
        p = QPainter(self)
        smooth(p)
        view = self.skin.view
        if not view.shown and (view.shows_player or not (view.running or view.searching)):
            help_lines = [view.player_hint] if view.shows_player else HELP
            for line, value in enumerate(help_lines):
                place = QRectF(16, 24 + line * 44, self.width() - 24, 36)
                text_in(p, place, LEFT, value, font(18, DemiBold), self.skin.message_color)
        first = event.rect().top() // SONG_HEIGHT
        last = event.rect().bottom() // SONG_HEIGHT
        for index, track in enumerate(view.shown[first : last + 1], first):
            p.save()
            self.skin.paint_song(p, index, track, self.area(index))
            p.restore()


class Skin(QWidget):
    """A look of the window. Subclasses place the controls and draw the view model."""

    name = ""
    title_font = font(17, Bold)
    detail_font = font(14, Normal)
    label_font = font(13, Bold)
    status_font = font(32, Black, True)
    scroll_color = "#555566"
    message_color = "white"
    title_color, faded_color, detail_color = "white", "#8a8a9c", "#a9a9bd"
    version_color = "rgba(255, 255, 255, 100)"
    capitals = False  # Of the text on the buttons.

    search = Signal(str)
    open_playlist = Signal(str)
    download = Signal(str)
    play_song = Signal(object)
    change_order = Signal()
    choose_playlist = Signal(QWidget)
    edit = Signal(object)
    restore = Signal(object)
    add_to_playlist = Signal(object, QPoint)  # The place is for the menu.
    download_all = Signal()
    switch_search = Signal(str)
    select = Signal(object)
    control = Signal(str, float)  # Of the drawing of the player.
    stop = Signal()
    choose_skin = Signal(QWidget)
    open_options = Signal()
    eject = Signal()

    def __init__(self, view, covers):
        super().__init__()
        self.view, self.covers = view, covers
        self.background = None  # Picture of what does not move.
        self.background_place = None  # Size of the window and scale of the screen for it.
        self.player_place = None  # Transform and body of the last drawing of the player.
        self.setMouseTracking(True)
        self.words = QLineEdit(self)
        self.words.textChanged.connect(self.filter_player)
        self.go = QPushButton(self)
        self.stop_button = QPushButton(self.case("Parar"), self)
        self.stop_button.setObjectName("stop")
        self.stop_button.hide()
        self.skins = QPushButton(self.case("Skins"), self)
        self.options = QPushButton(self.case("Opções"), self)
        for button in (self.skins, self.options):
            button.setObjectName("small")
        self.message = QLabel(self)
        self.version = QLabel(f"v{current_version()}", self)
        self.version.setObjectName("version")
        self.version.setAlignment(LEFT)
        self.version.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.places = {place: self.place_button(place) for place in SEARCHES}
        self.order = QPushButton(self)
        self.order.setObjectName("order")
        self.order.setToolTip("Muda a ordem das músicas")
        self.order.clicked.connect(self.change_order)
        self.all = QPushButton(self.case("Baixar todas"), self)
        self.all.setObjectName("all")
        self.all.clicked.connect(self.download_all)
        self.playlist = QPushButton(self)
        self.playlist.setObjectName("order")
        self.playlist.setToolTip("Escolhe uma playlist do player")
        self.playlist.clicked.connect(lambda: self.choose_playlist.emit(self.playlist))
        self.eject_button = QPushButton(self.case("Ejetar"), self)
        self.eject_button.setObjectName("eject")
        self.eject_button.clicked.connect(self.eject)
        for button in (
            self.go,
            self.stop_button,
            self.skins,
            self.options,
            *self.places.values(),
            self.order,
            self.all,
            self.playlist,
            self.eject_button,
        ):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.words.returnPressed.connect(self.search_words)
        self.go.clicked.connect(self.search_or_clear)
        self.stop_button.clicked.connect(self.stop)
        self.skins.clicked.connect(lambda: self.choose_skin.emit(self.skins))
        self.options.clicked.connect(self.open_options)

        self.songs = SongList(self)
        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("songs")
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidget(self.songs)
        self.followed = self.followed_sound = self.followed_selected = None
        self.setStyleSheet(
            self.style_sheet()
            + f"""
            QLabel {{ color: {self.message_color}; font: 700 15px "Fira Sans" }}
            #version {{ color: {self.version_color}; font: 500 11px "Fira Sans" }}
            #songs, #songs > QWidget, #songs > QWidget > QWidget {{
                background: transparent; border: none }}
            QScrollBar:vertical {{ background: transparent; width: 10px }}
            QScrollBar::handle:vertical {{ background: {self.scroll_color}; min-height: 30px }}
            QScrollBar::add-line, QScrollBar::sub-line {{ height: 0 }}
            QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent }}
            """
        )

    def case(self, value):
        return value.upper() if self.capitals else value

    def place_button(self, place):
        button = QPushButton(self.case(SEARCHES[place]), self)
        button.setObjectName("place")
        button.setCheckable(True)
        button.setToolTip(PLACES[place])
        button.clicked.connect(lambda: self.switch_search.emit(place))
        return button

    def filter_player(self, words):
        if self.view.shows_player:
            self.view.filter_player(words)
            self.scroll.verticalScrollBar().setValue(0)
            self.refresh()

    def search_or_clear(self):
        if self.view.shows_player:
            self.words.clear()
        self.search_words()

    def search_words(self):
        if self.view.shows_player:
            return
        if not self.view.searching and self.words.text().strip():
            self.search.emit(self.words.text().strip())

    def refresh(self):
        """Show the current state of the view model."""
        self.message.setText(self.view.notice)
        self.go.setEnabled(not self.view.searching)
        on_player = self.view.shows_player
        self.go.setText(self.case("Limpar" if on_player else "Buscar"))
        self.words.setPlaceholderText("Filtrar por nome" if on_player else "Nome da música")
        for place, button in self.places.items():
            button.setChecked(place == self.view.search_in)
            button.setEnabled(not self.view.searching)
        inside = self.view.is_playlist and not on_player
        back = "‹ Voltar" if inside else SEARCHES[SearchIn.PLAYLISTS]
        self.places[SearchIn.PLAYLISTS].setText(self.case(back))
        results = self.view.results
        order = ORDERS[self.view.order]
        if on_player:
            order = "Aleatório" if self.view.shuffle else "Em ordem"
        self.order.setText(self.case(order))
        self.order.setVisible(len(self.view.shown if on_player else results) > 1)
        self.all.setVisible(inside and len(results) > 1)
        self.playlist.setVisible(on_player and self.view.player_songs is not None)
        name = "Apagadas" if self.view.playlist == DELETED else self.view.playlist or "Todas"
        name = name if len(name) <= 12 else f"{name[:11].rstrip()}…"
        self.playlist.setText(self.case(f"{name} ↓").replace("&", "&&"))
        self.eject_button.setVisible(self.view.can_eject)
        can_stop = self.view.running and not self.view.ejecting
        if can_stop == self.stop_button.isHidden():
            self.stop_button.setVisible(can_stop)
            self.place(self.width(), self.height())
        self.stop_button.setEnabled(not self.view.copying)
        self.options.setEnabled(not self.view.running)
        self.songs.fit(self.scroll.width() - 12)
        current = self.view.current
        if current is not self.followed:
            self.followed = current
            # During a search, the list must not move away from the results.
            if current in self.view.shown and not results:
                area = self.songs.area(self.view.shown.index(current)).center()
                self.scroll.ensureVisible(int(area.x()), int(area.y()), 0, 120)
        self.follow_sound()
        self.follow_selected()
        self.update()
        self.songs.update()

    def follow_selected(self):
        """A corrected song can move to another part of the list."""
        selected = self.view.selected
        if selected is not self.followed_selected:
            self.followed_selected = selected
            place = next((n for n, track in enumerate(self.view.shown) if track is selected), None)
            if place is not None:
                middle = self.songs.area(place).center().toPoint()
                self.scroll.ensureVisible(middle.x(), middle.y(), 0, 60)

    def follow_sound(self):
        """Move the list to the next song, unless the user looks at another part of the list."""
        last, playing = self.followed_sound, self.view.sound_track
        if playing is last:
            return
        self.followed_sound = playing
        rows = {id(track): n for n, track in enumerate(self.view.shown)}
        if id(last) in rows and id(playing) in rows:
            visible = self.songs.visibleRegion().boundingRect()
            if visible.intersects(self.songs.area(rows[id(last)]).toRect()):
                middle = self.songs.area(rows[id(playing)]).center().toPoint()
                self.scroll.ensureVisible(middle.x(), middle.y(), 0, 60)

    def control_at(self, point):
        if not self.player_place:
            return None
        transform, body = self.player_place
        return control_at(body, transform.inverted()[0].map(point))

    def mousePressEvent(self, event):
        if control := self.control_at(event.position()):
            self.control.emit(*control)
            self.refresh()

    def mouseMoveEvent(self, event):
        over = self.control_at(event.position())
        self.setCursor(Qt.CursorShape.PointingHandCursor if over else Qt.CursorShape.ArrowCursor)

    def resizeEvent(self, _):
        self.place(self.width(), self.height())
        self.put(self.version, EDGE, self.height() - STATUS_HEIGHT - 22, 80, 15)
        self.songs.fit(self.scroll.width() - 12)

    def place(self, w, h):
        """Set the position of the controls."""
        right, row = w - EDGE, STAGES_TOP - 36
        self.put(self.go, right - 110, 14, 110, 44)
        end = right - 118
        if not self.stop_button.isHidden():
            self.put(self.stop_button, end - 100, 14, 100, 44)
            end -= 108
        self.put(self.words, LIST_LEFT, 14, end - LIST_LEFT, 44)
        self.put(self.message, LIST_LEFT, row, right - LIST_LEFT - 200, 28)
        self.put(self.skins, right - 188, row, 90, 28)
        self.put(self.options, right - 90, row, 90, 28)
        for number, button in enumerate(self.places.values()):
            self.put(button, LIST_LEFT + number * 92, TOOLS_TOP, 88, 30)
        self.put(self.all, right - 252, TOOLS_TOP, 130, 30)
        self.put(self.playlist, right - 252, TOOLS_TOP, 130, 30)
        self.put(self.order, right - 114, TOOLS_TOP, 114, 30)
        self.put(self.scroll, LIST_LEFT, LIST_TOP, w - LIST_LEFT - 10, h - LIST_TOP - 88)
        self.put(self.eject_button, 440, h - STATUS_HEIGHT + 18, 120, 40)

    @staticmethod
    def put(widget, x, y, w, h):
        widget.setGeometry(QRect(int(x), int(y), int(w), int(h)))

    def paintEvent(self, _):
        p = QPainter(self)
        smooth(p)
        w, h = self.width(), self.height()
        p.drawPixmap(0, 0, self.background_picture())
        self.paint_moving(p, w, h)
        width = (w - EDGE - LIST_LEFT - 3 * 8) / len(STAGES)
        for number, (stage, name) in enumerate(STAGES.items()):
            area = QRectF(LIST_LEFT + number * (width + 8), STAGES_TOP, width, STAGES_HEIGHT)
            self.paint_stage(p, area, number + 1, name.upper(), self.view.stages[stage])
        top = STAGES_TOP + 4
        self.paint_player(p, QRectF(EDGE, top, 300, h - top - STATUS_HEIGHT - 20))
        title, detail, mood = self.view.player
        status = QRectF(0, h - STATUS_HEIGHT, w, STATUS_HEIGHT)
        color = self.paint_status(p, status, mood)
        text_in(p, status.adjusted(48, 0, -w * 0.4, 0), LEFT, title, self.status_font, color)
        left = 440 if self.eject_button.isHidden() else 580
        text_in(p, status.adjusted(left, 0, -EDGE, 0), RIGHT, detail, self.title_font, color)

    def background_picture(self):
        size, scale = self.size(), self.devicePixelRatioF()
        if self.background is None or self.background_place != (size, scale):
            self.background_place = size, scale
            self.background = QPixmap(size * scale)
            self.background.setDevicePixelRatio(scale)
            p = QPainter(self.background)
            smooth(p)
            self.paint_background(p, self.width(), self.height())
            p.end()
        return self.background

    @staticmethod
    def download_button(area):
        """The part of a search result that downloads it. The rest only selects the song."""
        return QRectF(area.right() - 130, area.center().y() - 15, 118, 28)

    @staticmethod
    def add_button(area):
        """The part of a song of the player that puts it in a playlist."""
        return Skin.download_button(area).adjusted(-36, 0, -124, 0)

    @staticmethod
    def edit_button(area):
        """The part of a song of the player that corrects its names."""
        return Skin.add_button(area).translated(-36, 0)

    def paint_song(self, p, index, track, area):
        box = area.adjusted(1, 2, -1, -4)
        self.paint_row(p, box, track)
        middle, tag = box.center().y(), self.download_button(area)
        number = QRectF(box.x() + 8, box.y(), 34, box.height())
        self.paint_number(p, number, index + 1)
        p.drawPixmap(
            int(box.x() + 50), int(middle - 21), self.covers.get(track, 42, 0, track.faded)
        )
        left, right = box.x() + 104, tag.x() - 62
        if track.state == State.STORED:
            right -= 72
        color = self.faded_color if track.faded else self.title_color
        title = QRectF(left, box.y() + 4, right - left, 24)
        text_in(p, title, LEFT, self.case(track.title), self.title_font, color)
        detail = QRectF(left, box.y() + 27, right - left, 20)
        text_in(p, detail, LEFT, track.artist, self.detail_font, self.detail_color)
        if track.duration:
            time = f"{track.duration // 60}:{track.duration % 60:02d}"
            duration = QRectF(right + 6, box.y(), 48, box.height())
            text_in(p, duration, RIGHT, time, self.detail_font, self.detail_color)
        back, front = self.tag_colors(track)
        if back:
            self.paint_tag(p, tag, back)
        if track.state == State.STORED:
            add = self.add_button(area)
            self.paint_tag(p, add, back)
            text_in(p, add, CENTER, "+", self.title_font, front)
            pencil = self.edit_button(area)
            self.paint_tag(p, pencil, back)
            paint_pencil(p, pencil.center(), front)
        text_in(p, tag, CENTER, self.view.label(track).upper(), self.label_font, front)

    # Each skin writes the methods below.

    def style_sheet(self):
        raise NotImplementedError

    def paint_background(self, p, w, h):
        """Draw what does not move. The result is kept until the size of the window changes."""
        raise NotImplementedError

    def paint_moving(self, p, w, h):
        """Draw what moves behind the player and the list. Not every skin needs it."""

    def paint_stage(self, p, area, number, name, done):
        """`done` goes from 0 to 1."""
        raise NotImplementedError

    def paint_player(self, p, area):
        raise NotImplementedError

    def paint_status(self, p, area, mood):
        """Draw the bar behind the state of the player. Return the color of its text."""
        raise NotImplementedError

    def paint_row(self, p, box, track):
        """Draw what is behind a song."""
        raise NotImplementedError

    def paint_number(self, p, area, number):
        raise NotImplementedError

    def paint_tag(self, p, area, color):
        raise NotImplementedError

    def tag_colors(self, track):
        """Colors of the button or state of a song: behind the text (empty for none), and text."""
        raise NotImplementedError
