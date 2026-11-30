"""Compact byte indicator that opens a labeled detail view on click.

Meant for bitmask status PVs with many flags (e.g. a motor's channel-state
word): the embedded widget is a small unlabeled row of bits, and left-clicking
it pops up a vertical, labeled copy of the same indicator.
"""

from pydm.widgets import PyDMByteIndicator
from qtpy.QtCore import Property, Qt
from qtpy.QtGui import QMouseEvent
from qtpy.QtWidgets import QVBoxLayout, QWidget

from pcdswidgets.builder.designer_options import DesignerOptions
from pcdswidgets.builder.designer_widget import DesignerWidget
from pcdswidgets.builder.icon_options import IconOptions


class ExpandableByteIndicator(PyDMByteIndicator, DesignerWidget):
    """``PyDMByteIndicator`` with a click-to-open detail window.

    The PV can be set either with the inherited ``channel`` property
    (macros like ``ca://${motor}:STATE_RBV`` work as usual), or with
    ``prefix`` + ``suffix``, which build ``ca://<prefix><suffix>``.
    ``prefix`` is normally given a macro in Designer, e.g. ``${motor}``.

    The compact view defaults to a horizontal row of unlabeled rectangles.
    The detail window is always a vertical column of labeled circles.

    ``numBits``, ``labels``, ``shift``, ``bigEndian`` and the on/off colors
    are the inherited properties; the detail window copies them each time it
    opens, so it always reflects the compact view's configuration.
    """

    # Designer Widget handlers
    _macro_to_widget = {}
    _widget_to_macro = {}
    _widget_to_pre_template = {}

    designer_options = DesignerOptions(
        group="ECS Common Widgets",
        is_container=False,
        icon=IconOptions.NONE,
    )

    editable_str_properties = {"prefix": "", "suffix": "", "detailTitle": ""}

    def __init__(
        self,
        parent: QWidget | None = None,
        init_channel: str | None = None,
    ):
        super().__init__(parent, init_channel=init_channel)
        self._macro_values = {}
        self._prefix = ""
        self._suffix = ""
        self._detail_title = "Status Flags"
        self._detail_enabled = True
        self._detail_window: QWidget | None = None
        self._detail_indicator: PyDMByteIndicator | None = None

        # Compact defaults; anything set in the .ui file overrides these.
        self.setOrientation(Qt.Horizontal)
        self.setShowLabels(False)
        self.setCircles(False)
        self.setCursor(Qt.PointingHandCursor)

    # ------------------------------------------------------------------
    # PV address from prefix/suffix
    # ------------------------------------------------------------------
    def _update_channel_from_parts(self) -> None:
        if not self._prefix or not self._suffix:
            return
        address = f"{self._prefix}{self._suffix}"
        if "://" not in address:
            address = f"ca://{address}"
        self.channel = address

    def readPrefix(self) -> str:
        return self._prefix

    def setPrefix(self, value: str) -> None:
        """Device prefix, typically a macro such as ``${motor}``."""
        if value != self._prefix:
            self._prefix = value
            self._update_channel_from_parts()

    prefix = Property("QString", readPrefix, setPrefix)

    def readSuffix(self) -> str:
        return self._suffix

    def setSuffix(self, value: str) -> None:
        """PV suffix appended to ``prefix``, e.g. ``:STATE_RBV``."""
        if value != self._suffix:
            self._suffix = value
            self._update_channel_from_parts()

    suffix = Property("QString", readSuffix, setSuffix)

    # ------------------------------------------------------------------
    # Detail window configuration
    # ------------------------------------------------------------------
    def readDetailTitle(self) -> str:
        return self._detail_title

    def setDetailTitle(self, value: str) -> None:
        """Window title of the detail popup."""
        self._detail_title = value
        if self._detail_window is not None:
            self._detail_window.setWindowTitle(value)

    detailTitle = Property("QString", readDetailTitle, setDetailTitle)

    def readDetailEnabled(self) -> bool:
        return self._detail_enabled

    def setDetailEnabled(self, value: bool) -> None:
        """Whether left-clicking opens the detail popup."""
        self._detail_enabled = value
        self.setCursor(Qt.PointingHandCursor if value else Qt.ArrowCursor)

    detailEnabled = Property(bool, readDetailEnabled, setDetailEnabled)

    # ------------------------------------------------------------------
    # Detail window behavior
    # ------------------------------------------------------------------
    def mousePressEvent(self, event: QMouseEvent) -> None:
        # Only left click is taken; PyDM's middle-click (copy PV) and
        # right-click (context menu) behavior is left alone.
        if self._detail_enabled and event.button() == Qt.LeftButton:
            self.open_detail_window()
            event.accept()
            return
        super().mousePressEvent(event)

    def open_detail_window(self) -> None:
        """Show (creating if needed) the labeled detail popup."""
        if self._detail_window is None:
            # Parented to self with the Window flag: a separate top-level
            # window that is destroyed together with this widget.
            self._detail_window = QWidget(self, Qt.Window)
            layout = QVBoxLayout(self._detail_window)
            self._detail_indicator = PyDMByteIndicator(self._detail_window)
            layout.addWidget(self._detail_indicator)

        self._sync_detail_indicator()
        self._detail_window.setWindowTitle(self._detail_title)
        self._detail_window.adjustSize()
        self._detail_window.show()
        self._detail_window.raise_()
        self._detail_window.activateWindow()

    def _sync_detail_indicator(self) -> None:
        """Copy the compact indicator's configuration into the detail one."""
        detail = self._detail_indicator
        # numBits resets labels, so it has to come before labels.
        detail.setNumBits(self.numBits)
        detail.setLabels(self.labels)
        detail.setShift(self.shift)
        detail.setBigEndian(self.bigEndian)
        detail.setCircles(True)
        detail.setOnColor(self.onColor)
        detail.setOffColor(self.offColor)
        detail.setOrientation(Qt.Vertical)
        detail.setShowLabels(True)
        detail.channel = self.channel
