"""Designer's menu asking which channel of the material shows a graph's one output, for facts' checks of it (ROADMAP item
79): the Designer code they send, and what they read of a Save. What the checks re-measure, as measured on macOS in a
Designer an agent started (Designer 16.0.7, 2026-11-28; designer_helpers/view3d.py):

- After the Explorer's View Outputs In 3D View on a graph of one output, Designer opens a QMenu named
  `materialSelectionMenu`, as its menu of a mesh's materials is. On a mesh of one material it lists the channels of the
  material's shader model, then a separator, then view3d.PANORAMA. On a mesh of several it lists each material, a
  submenu of its channels, then the separator and the panorama. The channels differ per model: 45 under OpenPBR
  Surface, 40 under AdobeStandardMaterial, 14 under UsdPreviewSurface.
- Designer's own mapping of a graph of several outputs feeds each channel the output of the usage it is named after,
  and of that usage's alias (view3d.CHANNEL_ALIASES).
- A load of a state whose materials name no texture of the textures' folder shows each material as a material at rest
  holds it: the channels a graph fed are cleared (REVIEW.md HLP-332).
"""

from textwrap import dedent

from test_all_tools.common import Ops
from test_all_tools.facts import state_file

# the Explorer's menu for ONE_GRAPH, %r, opened through the shot's own look (view3d._menu_once), once for each shader
# model given in %r picked first in the Materials menu for the material the mesh uses (None: the one it has). Each menu
# Designer opens after the Explorer's is printed after MENU= as JSON, then closed unanswered: the model, its name, its
# entries, and the usages of view3d.EVERY_MODEL none of its channels takes (view3d._channel_entry). Designer's window
# on screen, each pick waited for on the view's frames
LISTED = dedent("""
    import json
    _cm_real_pick = _MenuPick.pick
    def _cm_entries(menu):
        rows = []
        for action in menu.actions():
            sub = action.menu()
            if sub is not None:
                sub.aboutToShow.emit()
            rows.append([action.text(), action.isSeparator(), None if sub is None else [a.text() for a in sub.actions()]])
        return rows
    def _cm_pick(self, menu):
        if menu is None or menu is self.before or not self.menus or not menu.isVisible():
            return _cm_real_pick(self, menu)
        rows = _cm_entries(menu)
        channels = [row[0] for row in rows if not row[1] and row[2] is None and row[0] != PANORAMA]
        missing = [u for u in EVERY_MODEL if _channel_entry(channels, [u]) is None]
        print('MENU=' + json.dumps({'model': _cm_model, 'name': menu.objectName(), 'entries': rows, 'missing': missing}))
        menu.close()
        return True
    _MenuPick.pick = _cm_pick
    _cm_graph = find_graph(%r)
    with _sf_on_screen() as (_frames, _screen):
        for _cm_model in %r:
            if _cm_model is not None:
                _sf_model(_frames, _cm_model)
                _screen.again()
            _cm_keep = []
            _cm_tree = _explorer_tree(_main_window(), _cm_keep)
            _menu_once(_cm_tree, _graph_point(_cm_tree, _cm_graph), _cm_keep)
""")
# the state file loaded, then the graph %r opened in the editor, Designer's window on screen, waited for on the view's
# frames: each menu that opens meanwhile made transparent (_MenuPick.fade, by a look at once as the shot's), closed
# unanswered, and its object name listed after MENUS=; then the state saved, copied to %r
OPENED = dedent("""
    _sf_load()
    _cm_before = QtWidgets.QApplication.activePopupWidget()
    _cm_fader = _MenuPick(VIEW_OUTPUTS, _cm_before)
    _cm_seen = []
    _cm_owner = QtCore.QObject()
    _cm_look = QtCore.QTimer(_cm_owner)
    _cm_look.setSingleShot(True)
    def _cm_watch():
        _cm_look.start(0)
        menu = QtWidgets.QApplication.activePopupWidget()
        menu = menu if isinstance(menu, QtWidgets.QMenu) else None
        if _cm_fader.fade(menu):
            _cm_seen.append(menu.objectName())
            menu.close()
    _cm_look.timeout.connect(_cm_watch)
    with _sf_on_screen() as (_frames, _screen):
        _cm_look.start(0)
        try:
            with _Waiting(_frames):
                _ui_mgr().openResourceInEditor(find_graph(%r))
        finally:
            _cm_look.stop()
            _cm_fader.unfade()
    print('MENUS=%%r' %% (_cm_seen,))
    shutil.copyfile(_sf_save(), %r)""")
# the aliases the shot reads Designer's channels by (view3d.CHANNEL_ALIASES), printed as a list of pairs after ALIASES=
ALIASES = dedent("""
    import json
    print('ALIASES=' + json.dumps(CHANNEL_ALIASES))""")
# a plain 3D shot to %r, then the state saved and copied to %r
SHOT_THEN_SAVED = dedent("""
    shoot_3d(%r)
    shutil.copyfile(_sf_save(), %r)""")
# the state file loaded, then the graph %r's outputs put on the mesh through the Explorer, Designer's window on screen,
# computed first so that a Save writes them: as graph= puts them (view3d._apply_outputs)
APPLIED_COMPUTED = dedent("""
    _sf_load()
    with _sf_on_screen() as (_frames, _screen):
        _cm_graph = find_graph(%r)
        _cm_graph.compute()
        _cm_keep = []
        with _Waiting(_frames):
            _apply_outputs(_explorer_tree(_main_window(), _cm_keep), _cm_graph, _cm_keep)
    _sf_save()""")


def alias_ops(usages: list[str]) -> Ops:
    """apply_edits' ops of a graph of white in one output of each of `usages`, its identifier `o_<usage>`."""
    ops: Ops = [
        {'op': 'add', 'definition': 'uniform', 'ref': 'w', 'position': [-300, 0], 'params': {'outputcolor': [1] * 4}}
    ]
    for i, usage in enumerate(usages):
        ops += [
            {'op': 'add', 'definition': 'output', 'ref': 'o%d' % i, 'usage': usage, 'identifier': 'o_' + usage},
            {'op': 'connect', 'from': 'w', 'to': 'o%d' % i, 'input': 'inputNodeOutput'},
        ]
    return ops


def textures(path: str) -> dict[str, dict[str, str]]:
    """Each material of the state file saved at `path`, by its name: its parameters naming a texture of the textures'
    folder, each to the texture's file name (state_file.Material.textures); {} when there is no file."""
    return {material.name: material.textures for material in state_file.saved_materials(path).values()}
