"""The menus the set-up drives (scene3d.py): the 3D view's own, and the Explorer's, which puts a graph's outputs on the
mesh (ROADMAP items 7 and 73); and what the set-up's arguments rule out. Designer's API has none of it (sd, Designer
16), so this drives the menus and widgets, as measured in a Designer an agent started (2026-11-12; the self-test's
editor_panels_and_fit checks what the tool relies on, lifecycle the first point below). The camera, the mesh, the
tiling, the environment, the shader model, the height scale and the tessellation go through the view's state file
(scene3d.py, state3d.py), and the AOV through its AOV menu (scene3d.py).

- Designer builds the 3D view's menu bar and viewport once a graph is opened (before, its dock has neither).
- The 3D view's menu bar: Scene lists the meshes (MESHES, among other entries), Camera the viewpoints (VIEWS) and
  Frame. Their actions trigger from code once the menu's aboutToShow has filled it, as the screenshot's Copy Render
  does. Scene checks the mesh the view shows: the set-up reads the mesh it checks (scene3d._mesh_shown), and changes
  nothing for a mesh checked already.
- A graph's outputs reach the mesh as Designer switches to the graph (Preferences > Graph > Common, "View outputs in 3D
  view when opening a graph"), so outputs added to the graph open in the editor don't until it switches again. The
  Explorer's "View Outputs In 3D View" does, but only from its context menu: the action triggered by itself does
  nothing. So the graph is selected in the Explorer (setExplorerSelection, which the user sees, and which expands a
  collapsed package), the menu opened on its row with a QContextMenuEvent, and a timer picks the action while the menu
  runs, as soon as the menu shows: the action is there, enabled, at the first look (three menus, 2 to 6 ms after the
  event; 2026-11-15). A graph of one output makes Designer ask which channel of the material shows it, a menu of its
  own (below). Opened in the editor instead, a graph of one output goes, on a mesh of one material, in the channel its
  usage names, with no menu asking it (facts' check, the preference at its default; REVIEW.md HLP-334).
- That menu is a new QMenu each time, with no parent, deleted once closed: nothing can be connected to it before it
  opens. It shows above every app's windows, also while the 3D shot keeps Designer's own transparent: picked after
  100 ms, it was on screen for 240 ms; made transparent by a timer at 0 ms as it opens, for 0, 9 and 0 ms (three
  shots, a watch of the window server's list from another process, 2026-11-14). So the timer makes it transparent
  first, then picks its action; the self-test watches it (REVIEW.md HLP-134). On macOS it makes the menu
  click-through too (the user's choice: DECISIONS.md): whether a click reaches a menu that is only transparent
  couldn't be measured without clicking on the user's screen. Click-through, the menu's action is still picked
  (2026-11-14). A menu closed by something else
  between the fade and the pick was deleted by the Explorer as usual, but its window stayed, hidden, transparent and
  click-through (a scratch run closing it so; the self-test's final check met it, 2026-11-14). So on macOS the fade
  holds the menu's window, and once the menu closed gives it its look back (REVIEW.md HLP-146). Twice in full runs
  something closed the menu before its action was picked, and the shot was refused (2026-11-15). What closed it wasn't
  found: another Designer an agent starts, started and quit while a menu was held open, closed nothing. So a menu
  closed before its pick, or never seen open, is opened again, MENU_TRIES times at most (REVIEW.md HLP-147). An open
  menu holds the job, and with it the bridge, so a guard closes whatever popup is still open after MENU_GUARD ms,
  above any open before (the user's). An abort (a cancel, the job's timeout) raised in a Qt slot is dropped and
  raised again at the next Python line run (the plugin's _make_tracer), so the timer that picks the action closes its
  menu in a `finally`, and the guard is made of C callables only (_popup_closer). The timers have a parent the
  function holds alone, so they go with it even when an abort lands in the `finally` that stops them: without one, a
  timer whose slot holds it outlives the function (the self-test's designer fact).
- On a mesh of several materials the action makes Designer ask which material, in a QMenu of its own,
  `materialSelectionMenu` (MATERIAL_MENU). It opens as the action runs, 6 to 17 ms after it, in an event loop of its
  own, and lists the materials by name. Left unanswered, it held the job until the guard closed it (REVIEW.md HLP-312).
  The entry made active, then a Return key event sent to the menu, picks it, and each pick puts the outputs on one
  material, the picks adding up. So the look, started again as the action runs, makes that menu transparent and
  click-through as it does the Explorer's, then picks a material there, the Explorer's menu opened once per material
  (_apply_outputs). Another menu opening then is left to the guard. Designer makes a new menu each opening and deletes
  it once closed (a runner's probe, 2026-11-27: a new pointer each time, the wrappers kept invalid after), so unfade
  giving back its window's look is enough. Probes also measured that Down, the entry's index
  + 1 times, then Return picked it, and that `.trigger()` on an entry, or the menu closed, picked none (2026-11-27).
  Facts' checks of graph= on the project's OBJ and the Samba FBX check the menu's look and the outputs on each
  material.
- A graph of one output makes Designer ask which channel of the material shows it, in a QMenu of the same name,
  MATERIAL_MENU, opening as the action runs (measured 2026-11-28; ROADMAP item 79). On a mesh of one material it lists
  the channels of the material's shader model, then a separator, then PANORAMA, which put the output on the environment
  in a probe (measured once, 2026-11-28): 45 channels under OpenPBR Surface, 40 under AdobeStandardMaterial and 14 under
  UsdPreviewSurface. On a mesh of several it lists each material, a submenu of its channels, then the separator and
  PANORAMA. The menu of the materials a graph of several outputs gets lists no PANORAMA. So the shot tells the two menus
  apart by the graph (_MenuPick's `usages`). The entry made active, then Return, picks a channel. On a material, Return
  opens its submenu, the menu staying open. The submenu, then the active popup, with no object name, is made transparent
  and answered at once: the look can't tell it later, as a later activePopupWidget() gave another Python wrapper of it
  than the one taken as it opened, and so did the action's menu() (a probe, 2026-11-28). The channel picked there puts
  the output on that material alone, the picks adding up: the Explorer's menu is opened once per material, as for the
  materials. Each channel is named after a usage, spaced out ('Base Color' for baseColor). Designer's own mapping of a
  graph of several outputs feeds each channel the output of its usage, or of that usage's alias (CHANNEL_ALIASES: the
  same under the three models in a probe, measured once, 2026-11-28; facts' check reads them under the mesh's own
  model), so the shot picks the channel _channel_entry names. A pick renders as Designer's own mapping of the same
  output does. A graph whose one output has no usage is refused before anything changes, naming the usages every model's
  channels take (EVERY_MODEL); one whose usage no channel listed takes is refused once the menu listed them
  (NO_CHANNEL). Facts' checks re-measure the menus under each model and on the project's OBJ, the aliases, and the
  render.
- The Materials menu lists each material of the view, one Materials > Add added as "(unused)": the material the mesh
  uses is the one not so marked (_material_checked). An earlier mesh file's are listed so too, after a load of another
  (a probe, 2026-11-28; REVIEW.md HLP-322). While a load of a mesh file imports it, the menu lists none in
  use (_materials_used; scene3d.py). Each material's submenu lists the shader models
  (state3d.SHADER_MODELS), which the set-up sets through the state file.
- Designer's own environment maps are the files of its resources' `view3d/maps` folder, which its Library lists under
  3D view > HDRI environments (_environment_maps).
- What a shot sets is put back after its render (scene3d.py).
"""

from .core import (
    _APP,
    Callable,
    Kept,
    QtCore,
    QtGui,
    QtWidgets,
    SDApplicationPath,
    SDSBSCompGraph,
    Sequence,
    _menu,
    _qt_app,
    _ui_mgr,
    _usage_names,
    cast,
    find_graph,
    os,
    sys,
)
from .editor import _process_events
from .mac_window import _MacWindow
from .screenshots import _PANEL_AREAS, _visible_dock
from .state3d import FRAMING, MAP_SCHEME, MATERIALS_USED, SHADER_MODELS, VIEW_DIRECTIONS

MESHES = tuple(FRAMING)  # the 3D view's Scene menu's meshes, in its order
VIEWS = tuple(VIEW_DIRECTIONS)  # its Camera menu's views
VIEW_OUTPUTS = 'View Outputs In 3D View'
MENU_GUARD = 5000  # ms the Explorer's context menu may stay open
MENU_TRIES = 3  # times the Explorer's context menu is opened when something closes it before its action is picked
# the object name of Designer's menu asking which material, or which channel for a graph of one output (the module
# docstring)
MATERIAL_MENU = 'materialSelectionMenu'
SETTING = '3D view, setting: '  # a step said before its change (scene3d._3d_set_up); the server collects these
# the last entry of Designer's menu of the channels, after a separator: it put the output on the environment, not on a
# channel of the material, in a probe (the module docstring), so it is never picked
PANORAMA = 'Latitude/Longitude Panorama'
# the pairs of usages Designer's own mapping of a graph's outputs feeds one channel from (the module docstring; Designer's
# OpenPBR template gives its outputs both of a pair): an output of either shows in the channel named after the other too
CHANNEL_ALIASES = (
    ('IOR', 'specularIOR'),
    ('absorptionColor', 'transmissionColor'),
    ('absorptionDistance', 'transmissionDepth'),
    ('anisotropyLevel', 'specularRoughnessAnisotropy'),
    ('coatWeight', 'coatOpacity'),
    ('emissive', 'emissionColor'),
    ('sheenColor', 'fuzzColor'),
    ('sheenOpacity', 'fuzzWeight'),
    ('sheenRoughness', 'fuzzRoughness'),
    ('metallic', 'metalness'),
    ('roughness', 'specularRoughness'),
    ('scatteringColor', 'subsurfaceColor'),
    ('scatteringDistance', 'subsurfaceRadius'),
    ('scatteringDistanceScale', 'subsurfaceRadiusScale'),
    ('specularColor', 'specularEdgeColor'),
    ('translucency', 'subsurfaceWeight'),
)
# the usages each shader model's channels take, by name or by alias (measured 2026-11-28): what a graph's one output is
# told to take when it has none
EVERY_MODEL = (
    'ambientOcclusion',
    'baseColor',
    'coatRoughness',
    'coatWeight',
    'emissive',
    'IOR',
    'metallic',
    'normal',
    'opacity',
    'roughness',
    'specularColor',
)
# a graph whose one output has no usage, then EVERY_MODEL said (_usages_said): refused before anything changes (the
# user, 2026-11-28: "Refuse, naming them", "before anything changes where possible")
NO_USAGE = (
    'graph %s has one output, with no usage: Designer would ask which channel of the material shows it, and the shot '
    "picks the one named after the output's usage. Every shader model has a channel for %s; apply_edits' set op gives "
    'the output a usage'
)
# a graph whose one output's usages, then its channels' usages (_usages_said): refused once Designer listed them
NO_CHANNEL = (
    "graph %s's one output, of usage %s, has no channel in the mesh's material: its shader model's channels take %s"
)


def _menu_action(bar: QtWidgets.QMenuBar, keep: list[Kept], *path: str) -> QtGui.QAction:
    """The action at `path` in the 3D view's menu bar (a menu, its submenus, the action), each menu filled first.
    `keep` holds the wrappers, which go stale once no Python reference is left (GUIDE.md, Designer UI)."""
    app = _qt_app()
    actions = list(bar.actions())
    for i, name in enumerate(path):
        found = [a for a in actions if a.text().replace('&', '') == name]
        if not found:
            raise RuntimeError("the 3D view's %s has no %r" % (' > '.join(path[:i]) or 'menu bar', name))
        action = found[0]
        keep.append(action)
        if i == len(path) - 1:
            return action
        menu = cast(QtWidgets.QMenu | None, action.menu())  # a QMenu, or None: PySide's stubs say QObject
        if menu is None:
            raise RuntimeError("the 3D view's %r is no menu" % ' > '.join(path[: i + 1]))
        keep.append(menu)
        menu.aboutToShow.emit()
        app.processEvents()
        actions = list(menu.actions())
    raise RuntimeError('no menu path given')


def _materials_used(bar: QtWidgets.QMenuBar, keep: list[Kept]) -> list[str]:
    """The materials the mesh uses, as the 3D view's Materials menu names them: each it lists but those it marks unused.
    It names none while the import of a mesh file a load names hasn't ended (scene3d.py)."""
    menu = _menu(_menu_action(bar, keep, 'Materials'))
    keep.append(menu)
    menu.aboutToShow.emit()
    _process_events()
    used = [a for a in menu.actions() if a.menu() is not None and a.text() and '(unused)' not in a.text()]
    keep += used
    return [a.text().replace('&', '') for a in used]


def _material_checked(bar: QtWidgets.QMenuBar, keep: list[Kept]) -> None:
    """Refused unless the mesh uses one material in the 3D view's Materials menu (_materials_used, MATERIALS_USED):
    an option of the material would set one of them (state3d.PER_MATERIAL)."""
    names = _materials_used(bar, keep)
    if len(names) != 1:
        raise RuntimeError(MATERIALS_USED % (len(names), ' (%s)' % ', '.join(names) if names else ''))


def _usage_key(name: str) -> str:
    """A usage or an entry of Designer's menu of the channels as they are compared: `&` and spaces dropped, in lower
    case ('&Base Color' and 'baseColor' give 'basecolor')."""
    return name.replace('&', '').replace(' ', '').lower()


def _alias(usage: str) -> str | None:
    """The usage Designer's mapping pairs `usage` with (CHANNEL_ALIASES), as it is spelled there; None for none."""
    key = _usage_key(usage)
    for first, second in CHANNEL_ALIASES:
        if _usage_key(first) == key:
            return second
        if _usage_key(second) == key:
            return first
    return None


def _channel_entry(entries: Sequence[str], usages: Sequence[str]) -> str | None:
    """The entry of Designer's channels `entries` (_MenuPick.channels) that shows an output of `usages`: for the first usage
    that has one, the entry named after it, else after its alias (_usage_key, _alias). None when no entry is."""
    by_key = {_usage_key(entry): entry for entry in entries}
    for usage in usages:
        for name in (usage, _alias(usage)):
            if name is not None and _usage_key(name) in by_key:
                return by_key[_usage_key(name)]
    return None


def _channel_usages(entries: Sequence[str]) -> list[str]:
    """The usages Designer's channels `entries` (_MenuPick.channels) take, one an entry, as Designer spells them: its words
    joined, the first in lower case unless it is in capitals ('Base Color' gives baseColor, 'IOR' gives IOR)."""
    usages = []
    for entry in entries:
        words = entry.replace('&', '').split()
        first = words[0] if words[0].isupper() else words[0][:1].lower() + words[0][1:]
        usages.append(first + ''.join(words[1:]))
    return usages


def _entries(menu: QtWidgets.QMenu) -> dict[str, QtGui.QAction]:
    """A menu's entries by their text, its separators left out."""
    return {action.text(): action for action in menu.actions() if not action.isSeparator()}


def _usages_said(usages: Sequence[str]) -> str:
    """`usages` said in a list, each with its alias in brackets: 'baseColor, metallic (metalness) and normal'."""
    said = [usage if (alias := _alias(usage)) is None else '%s (%s)' % (usage, alias) for usage in usages]
    return ' and '.join([', '.join(said[:-1]), said[-1]] if len(said) > 1 else said)


def _single_usages(graph: SDSBSCompGraph) -> list[str] | None:
    """The usages of `graph`'s output when it has one, which name the channel Designer is asked to show it in (the
    module docstring); none for an output with no usage. None for a graph of several outputs, or none."""
    outputs = list(graph.getOutputNodes())
    if len(outputs) != 1:
        return None
    return _usage_names(outputs[0].getAnnotationPropertyValueFromId('usages'))


def _row_point(tree: QtWidgets.QTreeView, row: QtCore.QModelIndex, graph: str) -> QtCore.QPoint:
    """The middle of the graph's `row` in the Explorer's tree, scrolled into view. Refused unless the row is there under
    that point: the context menu opens for whatever row lies there, and would apply another graph."""
    tree.scrollTo(row)
    _process_events()
    at = tree.visualRect(row).center()
    if not tree.viewport().rect().contains(at) or tree.indexAt(at) != row:
        raise RuntimeError("graph %s's row isn't showing in the Explorer (a filter?)" % graph)
    return at


class _MenuPick:
    """What _menu_once's look does in one try, while the Explorer's context menu runs, and what went wrong, said
    after. `before` is the popup open before the menu, maybe the user's: never taken for it. Designer's menu opening as
    the action runs (MATERIAL_MENU) asks which material for a graph of several outputs: the first of `materials` it
    lists that isn't in `done` is picked (_materials_wanted). For a graph of one output, of `usages`, it asks which
    channel: on a mesh of one material it lists them, and the one _channel_entry names is picked; on a mesh of several
    it lists each material, a submenu of its channels, and the material is picked so, then the channel in its submenu
    as it opens (the module docstring)."""

    def __init__(
        self,
        action: str,
        before: QtWidgets.QWidget | None,
        materials: Sequence[str] = (),
        done: Sequence[str] = (),
        usages: Sequence[str] | None = None,
    ) -> None:
        self.action = action
        self.before = before
        self.materials = materials
        self.done = done
        self.usages = usages  # the one output's, or None for a graph of several outputs
        self.menus = 0  # menus pick found open
        self.disabled = False  # the action found disabled
        self.picked = False  # the action triggered in one
        self.faded = False  # a menu made transparent by fade
        self.closed = False  # a menu pick found closed already, by something else
        self.fade_error: str | None = None  # why fade raised, the menu closed then (REVIEW.md HLP-153)
        self.seen: list[QtWidgets.QMenu] = []  # the menus fade made transparent: the Explorer's, then Designer's own
        self.held: list[tuple[_MacWindow, int]] = []  # on macOS, those menus' windows, held till unfade
        self.listed: list[str] | None = None  # the materials Designer's menu listed, once it asked which
        self.material: str | None = None  # the one picked there
        self.more = False  # whether a material wanted is left after that one
        self.channels: list[str] | None = None  # the channels Designer's menu listed, once it asked which
        self.channel: str | None = None  # the one picked there

    def pick(self, menu: QtWidgets.QMenu | None) -> bool:
        """In the menu opened since, trigger the action if enabled and close the menu, even when the trigger raises
        (an abort: the module docstring): True. A menu closed already by something else is left: True too. Designer's
        menu asking which material or channel, once the Explorer's was looked in, is answered (_answer): True. No such
        menu yet (None, or `before`), or another menu opening as the action runs, which the guard closes: False."""
        if menu is None or menu is self.before:
            return False
        if self.menus:  # the Explorer's looked in: a menu opening as the action runs
            if menu.objectName() != MATERIAL_MENU:
                return False
            self._answer(menu)
            return True
        # closed as fade made it transparent, by something else (REVIEW.md HLP-147); one closed before the look is
        # one that didn't open, the look picking in the slot that fades
        if not menu.isVisible():
            self.closed = True
            return True
        self.menus += 1
        try:
            for action in menu.actions():
                if action.text().replace('&', '') == self.action:
                    self.disabled = not action.isEnabled()
                    if not self.disabled:
                        self.picked = True
                        action.trigger()
        finally:
            menu.close()
        return True

    def _answer(self, menu: QtWidgets.QMenu) -> None:
        """In Designer's menu of the mesh's materials, the first wanted that isn't done made active, then picked by a
        Return key event sent to the menu (the module docstring). The menu is closed when that didn't close it, so that
        it doesn't hold the job. For a graph of one output, a menu of no submenus lists the channels of a mesh of one
        material, answered so (_answer_channel). On a mesh of several, the material's Return opens its submenu of
        channels, as the active popup: it is made transparent (fade) and answered at once."""
        entries = _entries(menu)
        nested = {name for name, action in entries.items() if action.menu() is not None}
        if self.usages is not None and not nested:
            self._answer_channel(menu)
            return
        self.listed = [name for name in entries if self.usages is None or name in nested]
        left = [name for name in _materials_wanted(self.listed, self.materials) if name not in self.done]
        try:
            if left and menu.isVisible():
                menu.setActiveAction(entries[left[0]])
                _return_key(menu)
                if self.usages is None:
                    picked = not menu.isVisible()
                else:  # its submenu of channels, open now as the active popup (_answer_submenu)
                    picked = self._answer_submenu(QtWidgets.QApplication.activePopupWidget())
                if picked:
                    self.material, self.more = left[0], len(left) > 1
        finally:
            if menu.isVisible():
                menu.close()

    def _answer_submenu(self, submenu: QtWidgets.QWidget | None) -> bool:
        """A material's submenu of channels, the active popup as its Return opened it, with no object name: made
        transparent (fade) and answered at once (_answer_channel), as the look would find it later as another Python
        wrapper, which `is` can't match (the module docstring). Whether its channel was picked."""
        return (
            isinstance(submenu, QtWidgets.QMenu)
            and submenu.objectName() != MATERIAL_MENU
            and self.fade(submenu)
            and self._answer_channel(submenu)
        )

    def _answer_channel(self, menu: QtWidgets.QMenu) -> bool:
        """In Designer's menu of a material's channels, the one the output's usages name (_channel_entry) made active,
        then picked by a Return key event, as _answer picks a material: whether it was. Its channels are its entries
        but PANORAMA (the module docstring). The menu is closed when that didn't close it; a usage none of its channels takes
        is said after (failure)."""
        entries = _entries(menu)
        self.channels = [name for name in entries if name.replace('&', '') != PANORAMA]
        entry = _channel_entry(self.channels, self.usages or ())
        try:
            if entry is not None and menu.isVisible():
                menu.setActiveAction(entries[entry])
                _return_key(menu)
                if not menu.isVisible():
                    self.channel = entry
        finally:
            if menu.isVisible():
                menu.close()
        return self.channel is not None

    def fade(self, menu: QtWidgets.QMenu | None) -> bool:
        """Makes the menu opened since transparent, so it doesn't show over the user's windows while the 3D shot keeps
        Designer's own transparent (the module docstring), and on macOS click-through: True. No such menu yet (None,
        `before`, or one made so already): False, so its timer looks again. Raising, it says why in fade_error first
        (REVIEW.md HLP-153)."""
        try:
            return self._fade(menu)
        except BaseException as e:
            self.fade_error = '%s: %s' % (type(e).__name__, e)
            raise

    def _fade(self, menu: QtWidgets.QMenu | None) -> bool:
        if menu is None or menu is self.before or menu in self.seen:
            return False
        self.seen.append(menu)
        if sys.platform == 'darwin':  # held first: the Explorer deletes the menu as it closes, not its window
            mac = _MacWindow(menu)
            window = mac.windows(False)[0]
            mac.hold(window)
            self.held.append((mac, window))
        menu.setWindowOpacity(0.0)
        # measured there only: it sets the menu window's ignoresMouseEvents, and the action is still picked
        if sys.platform == 'darwin':
            menu.windowHandle().setFlag(QtCore.Qt.WindowType.WindowTransparentForInput, True)
        self.faded = True
        return True

    def unfade(self) -> None:
        """Once the menus closed: makes the window of each menu fade made transparent opaque and clickable again, and
        ends its hold (macOS). The window of a menu closed before its action was picked stayed transparent and
        click-through (REVIEW.md HLP-146). Cut short by an abort, it can run again: each look is set again, and each
        hold, forgotten just before it ends, ends once. An abort landing between the two leaves the hold: a closed
        window kept, where ending it twice could free it while Designer uses it (REVIEW.md HLP-177)."""
        while self.held:
            mac, window = self.held[-1]
            mac.set_appearance(window, 1.0, False)
            self.held.pop()
            mac.let_go(window)

    def closed_early(self) -> bool:
        """Whether no menu was looked in: none opened, or something else closed it first (REVIEW.md HLP-147). A menu
        that couldn't be made transparent isn't opened again."""
        return not self.menus and self.fade_error is None

    def what(self, held: bool) -> str | None:
        """What went wrong with this try's menu, said after "the Explorer's menu for graph X"; None once its action
        was picked. `held`: the guard had to close a menu."""
        if self.fade_error is not None:
            return "couldn't be made transparent (%s), and was closed" % self.fade_error
        if self.picked and self.channels is not None and self.channel is None:
            return "had %r picked, then Designer's menu of the material's %d channels closed with none picked" % (
                self.action,
                len(self.channels),
            )
        if self.picked and self.listed is not None and self.material is None:
            return "had %r picked, then Designer's menu of the mesh's materials (%s) closed with none picked" % (
                self.action,
                ', '.join(self.listed),
            )
        if self.picked:
            return None
        if self.menus:
            return ('had %r disabled' if self.disabled else 'had no %r') % self.action
        if held:  # open, and nothing picked: closed by the guard (REVIEW.md HLP-153: said not to have opened)
            return 'was still open %d s after it opened, and was closed with nothing picked' % (MENU_GUARD // 1000)
        if self.closed or self.faded:  # opened, then closed by something else before the pick (REVIEW.md HLP-146)
            return 'closed before its action was picked'
        return "didn't open"

    def failure(self, graph: str, held: bool, tries: int = 1, earlier: Sequence[str] = ()) -> str | None:
        """Why the outputs of `graph` may not be on the mesh, or None; `held`: the guard had to close a menu; `tries`:
        the tries made, whether their menu opened or not, this one the last; `earlier`: what went wrong in the tries before, each try's `what`.
        A one-output graph whose usages none of the channels listed takes is refused, naming theirs (NO_CHANNEL)."""
        if self.channels is not None and _channel_entry(self.channels, self.usages or ()) is None:
            usages = ', '.join(self.usages or ()) or 'none'
            return NO_CHANNEL % (graph, usages, _usages_said(_channel_usages(self.channels)))
        what = self.what(held)
        if what is not None:
            whats = [*earlier, what]
            if len(set(whats)) > 1:  # REVIEW.md HLP-153: said with the last try's reason alone
                return "the Explorer's menu for graph %s: %s (%d tries)" % (graph, ', then '.join(whats), tries)
            each = ', in each of %d tries' % tries if tries > 1 else ''
            return "the Explorer's menu for graph %s %s%s" % (graph, what, each)
        if held:
            return (
                'a menu was still open %d s after %r (Designer asking something more?), and was closed unanswered'
                % (
                    MENU_GUARD // 1000,
                    self.action,
                )
            )
        return None


def _return_key(menu: QtWidgets.QMenu) -> None:
    """A Return key event sent to `menu`: Designer's menus pick their active entry so, or open its submenu (the module
    docstring)."""
    key = QtGui.QKeyEvent(QtCore.QEvent.Type.KeyPress, QtCore.Qt.Key.Key_Return, QtCore.Qt.KeyboardModifier.NoModifier)
    QtWidgets.QApplication.sendEvent(menu, key)


def _popup_closer(
    active: Callable[[], QtWidgets.QWidget | None], before: QtWidgets.QWidget | None
) -> Callable[[], None]:
    """Closes the popups open above `before` (None: any), at most 5. Made of C callables only, so no Python frame runs
    for an abort to land in (the module docstring). `active` is QApplication.activePopupWidget; it can run once."""
    import collections
    import functools
    import itertools
    import operator

    return functools.partial(
        collections.deque(maxlen=0).extend,
        map(operator.methodcaller('close'), itertools.islice(iter(active, before), 5)),
    )


def _explorer_tree(mw: QtWidgets.QMainWindow, keep: list[Kept]) -> QtWidgets.QTreeView:
    """The Explorer's tree, which graph= goes through; refused when the Explorer isn't visible."""
    explorer = _visible_dock(mw, _PANEL_AREAS['explorer'])
    if explorer is None:
        raise RuntimeError("graph= goes through the Explorer panel, which isn't visible (Windows > Explorer)")
    trees = [v for v in explorer.findChildren(QtWidgets.QTreeView) if v.objectName() == 'mTreeView']
    if not trees:
        raise RuntimeError("the Explorer's tree wasn't found")
    keep += [explorer, trees[0]]
    return trees[0]


def _materials_wanted(listed: Sequence[str], materials: Sequence[str]) -> list[str]:
    """The materials of Designer's menu `listed` to put a graph's outputs on: those of `materials`, or every one when it
    lists none of them, as with none given or another mesh than the one they were read from (scene3d.py)."""
    return [name for name in listed if name in materials] or list(listed)


def _graph_point(tree: QtWidgets.QTreeView, graph: SDSBSCompGraph) -> QtCore.QPoint:
    """The middle of `graph`'s row in the Explorer's `tree`, the graph selected there first (setExplorerSelection, which
    expands a collapsed package) and its row scrolled into view (_row_point). Refused unless one row is selected."""
    _ui_mgr().setExplorerSelection(graph)
    _process_events()
    rows = tree.selectionModel().selectedRows()
    if len(rows) != 1:
        raise RuntimeError(
            "graph %s wasn't selected in the Explorer (%d rows are)" % (graph.getIdentifier(), len(rows))
        )
    return _row_point(tree, rows[0], graph.getIdentifier())


def _apply_outputs(
    tree: QtWidgets.QTreeView, graph: SDSBSCompGraph, keep: list[Kept], materials: Sequence[str] = ()
) -> str | None:
    """The Explorer's "View Outputs In 3D View" for `graph`, from its context menu on the Explorer's `tree` (the module
    docstring). On a mesh of several materials Designer asks which: the outputs go on each of `materials` its menu lists
    (_materials_wanted; none given: every one), the Explorer's menu opened once per material. A graph of one output
    goes in the channel its usage names (_channel_entry), which is returned; None for a graph of several."""
    usages = _single_usages(graph)
    at = _graph_point(tree, graph)
    done: list[str] = []
    more = True
    while more:
        state = _menu_tried(tree, at, keep, graph.getIdentifier(), materials, done, usages)
        if state.material is None:  # Designer asked no material: the mesh has one
            break
        done.append(state.material)
        more = state.more
    return state.channel


def _menu_tried(
    tree: QtWidgets.QTreeView,
    at: QtCore.QPoint,
    keep: list[Kept],
    graph: str,
    materials: Sequence[str],
    done: Sequence[str],
    usages: Sequence[str] | None = None,
) -> _MenuPick:
    """The Explorer's menu opened and its action picked once (_menu_once), a material or a channel asked picked as
    _MenuPick says. A menu closed before its action was picked, by something else, is opened again, MENU_TRIES times at
    most (REVIEW.md HLP-147). Raises with why the outputs of `graph` may not be on the mesh."""
    tried, earlier = 0, []
    while True:
        tried += 1
        state, held = _menu_once(tree, at, keep, materials, done, usages)
        if held or not state.closed_early() or tried == MENU_TRIES:
            break
        earlier.append(cast(str, state.what(held)))  # closed early: something went wrong
    failure = state.failure(graph, held, tried, earlier)
    if failure:
        raise RuntimeError(failure)
    return state


def _menu_once(
    tree: QtWidgets.QTreeView,
    at: QtCore.QPoint,
    keep: list[Kept],
    materials: Sequence[str] = (),
    done: Sequence[str] = (),
    usages: Sequence[str] | None = None,
) -> tuple[_MenuPick, bool]:
    """The Explorer's context menu opened once at `at` on `tree`, and its action picked while it runs: what the pick
    found, and whether the guard had to close a menu. The look runs again as the action runs, for Designer's menu of
    the mesh's materials or of the channels (_MenuPick, `materials`, `done` and `usages`). An abort raised at the
    look's call, or at its first line, comes before any of the look runs: the menu then stays as it opened until the
    guard closes it, MENU_GUARD at most (REVIEW.md HLP-177)."""
    app = QtWidgets.QApplication
    before = app.activePopupWidget()  # a popup already open, maybe the user's: left alone
    keep.append(before)
    state = _MenuPick(VIEW_OUTPUTS, before, materials, done, usages)

    def look() -> None:
        # the menu made transparent as it opens, then its action picked at once: there at the first look (measured).
        # No `try:` inside this one: an abort raised at a `try:` line escapes the `try` around it in the same function
        # (measured on Python 3.12 and Designer's 3.13; REVIEW.md HLP-177)
        try:
            menu = app.activePopupWidget()
            menu = menu if isinstance(menu, QtWidgets.QMenu) else None
            if not state.fade(menu):  # none yet, or one looked at already, kept then
                timers[0].start(0)
                return
            keep.append(menu)
            timers[0].start(0)  # again as the action runs: Designer may ask which material or channel, in a menu
            state.pick(menu)
            timers[0].stop()  # no menu opens once the pick returned
        except BaseException:
            # closed at once, not left open over the user's windows (REVIEW.md HLP-153): a menu fade couldn't make
            # transparent, and one an abort left open before its fade or as pick closed it, here untraced (REVIEW.md
            # HLP-177). A popup open before it, maybe the user's, is left. Found again, not the menu found above: one
            # closed already may be deleted, and anything but the abort raised here would end the abort (the plugin
            # takes up only its own after a slot)
            left = app.activePopupWidget()
            if left is not None and left is not before:
                left.close()
            raise

    def put_back() -> None:
        for timer in timers:  # neither may act later, on a menu of the user's
            timer.stop()
        state.unfade()  # the menu closed: its window opaque and clickable again

    # the timers' parent, held by this frame alone: they go with it once nothing keeps the frame (an abort's traceback
    # does, so the handler below stops them too)
    owner = QtCore.QObject()
    timers: list[QtCore.QTimer] = []
    try:
        try:  # from the first timer on: an abort landing as the second starts must stop the first
            # the look, at once: the menu transparent as it opens; the guard: an open menu holds this job, and the
            # bridge
            for run, after in ((look, 0), (_popup_closer(app.activePopupWidget, before), MENU_GUARD)):
                timers.append(QtCore.QTimer(owner))
                timers[-1].setSingleShot(True)
                timers[-1].timeout.connect(run)
                timers[-1].start(after)
            viewport = tree.viewport()
            event = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Reason.Mouse, at, viewport.mapToGlobal(at))
            app.sendEvent(viewport, event)  # returns once the menu has closed
            held = not timers[1].isActive()  # the guard ran
        finally:
            put_back()
    except BaseException:
        # the plugin raises an abort at a traced line, then stops tracing: landed in the put-back, it skipped the rest
        # of it. Here, untraced, it is done again: both steps can be (REVIEW.md HLP-177)
        put_back()
        raise
    return state, held


def _environment_maps() -> dict[str, str]:
    """Designer's own environment maps (the module docstring): each file's name without its extension, to the URL the
    state file names the map by (state3d.MAP_SCHEME and the file's name), in alphabetical order whatever the case."""
    folder = os.path.join(_APP.getPath(SDApplicationPath.DefaultResourcesDir), 'view3d', 'maps')
    names = sorted(os.listdir(folder), key=str.lower)
    return {os.path.splitext(name)[0]: MAP_SCHEME + name for name in names}


def _set_up_checked(
    graph: str | None,
    mesh: str | None,
    view: str | None,
    environment: str | None = None,
    shader_model: str | None = None,
) -> SDSBSCompGraph | None:
    """The graph `graph` names (None without one), once what the arguments alone rule out is refused: a mesh, view or
    shader model the 3D view's menus don't have (MESHES, VIEWS, state3d.SHADER_MODELS), an environment map Designer
    doesn't have (_environment_maps), and a graph with no outputs, or one whose one output has no usage (NO_USAGE). A
    mesh the Scene menu lacks is taken as a mesh file's absolute path, and refused unless a file is there. Nothing in
    Designer's UI is looked at or changed."""
    if mesh is not None and mesh not in MESHES:
        if not os.path.isabs(mesh):  # screenshot_designer makes a path absolute
            raise RuntimeError(
                'unknown mesh %r; the 3D view has %s, and a mesh file is given by its path' % (mesh, ', '.join(MESHES))
            )
        if not os.path.isfile(mesh):
            raise RuntimeError('no such mesh file: %s' % mesh)
    if view is not None and view not in VIEWS:
        raise RuntimeError('unknown view %r; the 3D view has %s' % (view, ', '.join(VIEWS)))
    if shader_model is not None and shader_model not in SHADER_MODELS:
        raise RuntimeError(
            "unknown shader model %r; the 3D view's Materials menu has %s" % (shader_model, ', '.join(SHADER_MODELS))
        )
    if environment is not None and environment not in (maps := _environment_maps()):
        raise RuntimeError('unknown environment %r; Designer has %s' % (environment, ', '.join(maps)))
    g = find_graph(graph) if graph else None
    if g is not None:
        if not len(g.getOutputNodes()):
            raise RuntimeError('graph %s has no outputs to show' % g.getIdentifier())
        if _single_usages(g) == []:
            raise RuntimeError(NO_USAGE % (g.getIdentifier(), _usages_said(EVERY_MODEL)))
    return g
