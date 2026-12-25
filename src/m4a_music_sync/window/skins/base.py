"""What all skins share: the fields, the buttons, the scrolling song list and drawing helpers."""

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPolygonF
from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton, QScrollArea, QWidget

from m4a_music_sync.states import State
from m4a_music_sync.updates import current_version
from m4a_music_sync.window.skins.wheel import control_at
from m4a_music_sync.window.view_model import ORDERS, SEARCHES

Black = QFont.Weight.Black
Bold = QFont.Weight.Bold
DemiBold = QFont.Weight.DemiBold
Normal = QFont.Weight.Normal
CENTER = Qt.AlignmentFlag.AlignCenter
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter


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
    "1. Digite o nome de uma música, ou mude para PLAYLISTS e busque uma",
    "2. Clique em uma música e aperte o play do player para ouvir",
    "3. Aperte BAIXAR nas músicas que você quer",
    "4. Conecte o player: as músicas vão para ele sozinhas",
)


class SongList(QWidget):
    """Draws only the visible songs, so a long playlist is not slow."""

    def __init__(self, skin):
        super().__init__()
        self.skin = skin
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def fit(self, width):
        rows = -(-len(self.skin.view.tracks) // self.skin.columns)
        height = rows * self.skin.song_height or self.skin.scroll.height()
        self.setFixedSize(width, height)

    def area(self, index):
        width = self.width() / self.skin.columns
        row, column = divmod(index, self.skin.columns)
        height = self.skin.song_height
        return QRectF(column * width, row * height, width, height)

    def mousePressEvent(self, event):
        for index, track in enumerate(self.skin.view.tracks):
            area = self.area(index)
            if area.contains(event.position()):
                button = self.skin.download_button(area)
                if track.state == State.PLAYLIST:
                    self.skin.open_playlist.emit(track.video_id)
                elif track.state == State.FOUND and button.contains(event.position()):
                    self.skin.download.emit(track.video_id)
                else:
                    self.skin.select.emit(track)
                self.skin.refresh()

    def paintEvent(self, event):
        p = QPainter(self)
        smooth(p)
        view = self.skin.view
        if not (view.tracks or view.running or view.searching):
            for line, value in enumerate(HELP):
                place = QRectF(16, 24 + line * 44, self.width() - 24, 36)
                text_in(p, place, LEFT, value, font(18, DemiBold), self.skin.message_color)
        for index, track in enumerate(self.skin.view.tracks):
            area = self.area(index)
            if area.intersects(QRectF(event.rect())):
                p.save()
                self.skin.paint_song(p, index, track, area)
                p.restore()


class Skin(QWidget):
    """A look of the window. Subclasses place the controls and draw the view model."""

    name = ""
    columns = 1
    song_height = 60
    scroll_color = "#555566"
    message_color = "white"
    capitals = False  # Of the text on the buttons.
    version_align = RIGHT

    search = Signal(str)
    open_playlist = Signal(str)
    download = Signal(str)
    download_all = Signal()
    switch_search = Signal()
    select = Signal(object)
    control = Signal(str, float)  # Of the drawing of the player.
    stop = Signal()
    choose_skin = Signal(QWidget)
    open_options = Signal()
    eject = Signal()

    def __init__(self, view, covers):
        super().__init__()
        self.view, self.covers = view, covers
        self.player_place = None  # Transform and body of the last drawing of the player.
        self.setMouseTracking(True)
        self.words = QLineEdit(self)
        self.words.setPlaceholderText("Nome da música")
        self.go = QPushButton(self.case("Buscar"), self)
        self.stop_button = QPushButton(self.case("Parar"), self)
        self.stop_button.setObjectName("stop")
        self.stop_button.hide()
        self.skins = QPushButton(self.case("Skins"), self)
        self.options = QPushButton(self.case("Opções"), self)
        self.message = QLabel(self)
        self.version = QLabel(f"v{current_version()}", self)
        self.version.setObjectName("version")
        self.version.setAlignment(self.version_align)
        self.version.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.kind = QPushButton(self)
        self.kind.setObjectName("kind")
        self.kind.setToolTip(
            "YT Music: só músicas publicadas. YouTube: tudo, com covers e versões de fãs. "
            "Playlists: playlists e álbuns"
        )
        self.kind.clicked.connect(self.switch_search)
        self.order = QPushButton(self)
        self.order.setObjectName("order")
        self.order.setToolTip("Muda a ordem dos resultados da busca")
        self.order.clicked.connect(self.use_next_order)
        self.all = QPushButton(self.case("Baixar todas"), self)
        self.all.setObjectName("all")
        self.all.clicked.connect(self.download_all)
        self.eject_button = QPushButton(self.case("Ejetar"), self)
        self.eject_button.setObjectName("eject")
        self.eject_button.clicked.connect(self.eject)
        for button in (
            self.go,
            self.stop_button,
            self.skins,
            self.options,
            self.kind,
            self.order,
            self.all,
            self.eject_button,
        ):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.words.returnPressed.connect(self.search_words)
        self.go.clicked.connect(self.search_words)
        self.stop_button.clicked.connect(self.stop)
        self.skins.clicked.connect(lambda: self.choose_skin.emit(self.skins))
        self.options.clicked.connect(self.open_options)

        self.songs = SongList(self)
        self.scroll = QScrollArea(self)
        self.scroll.setObjectName("songs")
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidget(self.songs)
        self.followed = None
        self.setStyleSheet(
            self.style_sheet()
            + f"""
            QLabel {{ color: {self.message_color}; font: 700 15px "Fira Sans" }}
            #version {{ color: rgba(255, 255, 255, 100); font: 500 11px "Fira Sans" }}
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

    def search_words(self):
        if not self.view.searching and self.words.text().strip():
            self.search.emit(self.words.text().strip())

    def use_next_order(self):
        self.view.use_next_order()
        self.refresh()

    def refresh(self):
        """Show the current state of the view model."""
        self.message.setText(self.view.notice)
        self.go.setEnabled(not self.view.searching)
        place = "Voltar" if self.view.is_playlist else SEARCHES[self.view.search_in]
        self.kind.setText(self.case(place))
        self.kind.setEnabled(not self.view.searching)
        results = self.view.results
        self.order.setText(self.case(ORDERS[self.view.order]))
        self.order.setVisible(len(results) > 1)
        self.all.setVisible(self.view.is_playlist and len(results) > 1)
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
            if current in self.view.tracks and not results:
                area = self.songs.area(self.view.tracks.index(current)).center()
                self.scroll.ensureVisible(int(area.x()), int(area.y()), 0, 120)
        self.update()
        self.songs.update()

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
        self.put(self.version, 24, self.height() - 17, self.width() - 48, 15)
        self.songs.fit(self.scroll.width() - 12)

    def paintEvent(self, _):
        p = QPainter(self)
        smooth(p)
        self.paint(p, self.width(), self.height())

    def put_search(self, x, y, right, h, go, stop):
        """The field, `Parar` during the work, and `Buscar`, which never moves. `go` and `stop`
        are widths."""
        self.put(self.go, right - go, y, go, h)
        end = right - go - 8
        if not self.stop_button.isHidden():
            self.put(self.stop_button, end - stop, y, stop, h)
            end -= stop + 8
        self.put(self.words, x, y, end - x, h)

    @staticmethod
    def put(widget, x, y, w, h):
        widget.setGeometry(QRect(int(x), int(y), int(w), int(h)))

    def style_sheet(self):
        raise NotImplementedError

    def place(self, w, h):
        """Set the position of the controls."""
        raise NotImplementedError

    def paint(self, p, w, h):
        """Draw everything except the controls and the songs."""
        raise NotImplementedError

    def download_button(self, area):
        """The part of a search result that downloads it. The rest only selects the song."""
        raise NotImplementedError

    def paint_song(self, p, index, track, area):
        raise NotImplementedError
