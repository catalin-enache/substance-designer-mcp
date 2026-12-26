"""The editor: opening graphs, the Home screen, fitting the view, create_graph, move_nodes."""

from .core import (
    _APP,
    _PM,
    APIException,
    QtWidgets,
    SDApplicationPath,
    SDGraph,
    SDNode,
    SDSBSCompGraph,
    Sequence,
    _changed,
    _current_graph,
    _function_definitions,
    _graph_name,
    _graph_to_edit,
    _graph_view_id,
    _main_window,
    _nodes,
    _path_to_save,
    _position,
    _qt_app,
    _refuse_bad_size,
    _same_graph,
    _shown_as,
    _size_property,
    _ui_mgr,
    _xy,
    cast,
    find_graph,
    node_kind,
    os,
)
from .describe import _package_uids, _unload_new_packages
from .edits import _graph_node, _node, atomic_definition_ids
from .function_nodes import _shared_functions
from .functions import _function_graph
from .graph_inputs import _fx_map_graph
from .layout import (
    _around,
    _bounds,
    _comment_boxes,
    _drawn_objects,
    _frame_area,
    _nodes_bbox,
    _undrawn,
    _with_comments,
)
from .screenshots import _PANEL_AREAS, _graph_view, _visible_dock


def _process_events(n: int = 10) -> None:
    for _ in range(n):
        _qt_app().processEvents()


def _fit_graph_view() -> bool:
    """Trigger the graph view's own 'Fit in view (selection)' (F): it fits the user's selection, or
    the whole graph when nothing is selected. Returns False if the action can't be found. Not used
    by open_graph, which fits all nodes by wheel zoom (REVIEW.md HLP-32); the self-test measures it."""
    mw = _main_window()
    dock = _visible_dock(mw, _PANEL_AREAS['graph'])
    if dock is None:
        return False
    for bar in dock.findChildren(QtWidgets.QToolBar):
        for action in bar.actions():
            if action.text() == 'Fit in view (selection)':
                action.trigger()
                _process_events()
                return True
    return False


def _home_screen() -> tuple[QtWidgets.QStackedWidget, QtWidgets.QWidget, QtWidgets.QAbstractButton] | None:
    """Designer's window is a stack: the main window (panels) and the Home screen. While Home
    is showing, every panel counts as invisible. Returns (stack, home page, its 'Close home
    screen' button), or None. Keep all three referenced while using the button, or PySide
    reports it as already deleted."""
    for top in _qt_app().topLevelWidgets():
        if isinstance(top, QtWidgets.QStackedWidget) and top.isVisible():
            page = top.currentWidget()
            for button in page.findChildren(QtWidgets.QAbstractButton) if page is not None else []:
                if button.objectName() == 'close_btn':
                    return top, page, button
    return None


def _visible_panels() -> int:
    count = 0
    for d in _qt_app().allWidgets():
        try:
            count += isinstance(d, QtWidgets.QDockWidget) and d.objectName().startswith('area') and d.isVisible()
        except RuntimeError:  # a wrapper whose widget is gone (GUIDE.md, Designer UI)
            pass
    return count


def leave_home_screen() -> None:
    home = _home_screen()
    if home is None:
        return
    stack, page, button = home
    before = _visible_panels()  # 0 while Home shows (GUIDE.md; measured here, REVIEW.md TST-64)
    button.click()  # Designer's own "Close home screen"
    _process_events()
    if stack.currentWidget() is page:
        raise RuntimeError("could not close Designer's Home screen")
    print('closed the Home screen; panels visible: %d before, %d after' % (before, _visible_panels()))


def _fit_area(
    g: SDGraph, node_ids: list[str] | None = None, frame: str | None = None, rect: Sequence[float] | None = None
) -> tuple[float, float, float, float, str]:
    """(x, y, w, h) in graph units, then what it holds: a frame (by title), the box around the nodes and their comments
    (_comment_boxes; REVIEW.md HLP-387), counting those the graph view doesn't draw (HLP-389), or rect."""
    if frame is not None:
        x, y, w, h, title = _frame_area(g, frame)
        return x, y, w, h, 'frame %r' % title
    if node_ids:
        nodes, bodies = _nodes_bbox(g, node_ids)
        # open_graph closed Designer's Home screen first, so the graph view shows the comments (REVIEW.md HLP-388)
        (left, top, right, bottom), comments, undrawn = _with_comments(g, nodes, bodies, _drawn_objects())
        return left, top, right - left, bottom - top, _around(len(nodes), comments) + _undrawn(undrawn)
    x, y, w, h = (float(v) for v in cast(Sequence[float], rect))  # the callers pass one of the three
    if w <= 0 or h <= 0:
        raise RuntimeError('rect is [x, y, width, height] with a positive width and height')
    return x, y, w, h, 'rect'


FIT_MAX_ZOOM = 1.0  # 100 %: a node at its normal size, never larger
FIT_PADDING = 0.05  # of the fitted area, on every side


def _wheel_zoom(view: QtWidgets.QGraphicsView, notches: int) -> None:
    """Zoom the graph view by mouse-wheel notches (positive: in), through Designer's own wheel
    handling: one wheel event a notch at the middle of its viewport, as Designer takes them from the mouse. Designer
    keeps its own zoom level besides the view's transform: setting the transform directly (fitInView, scale) leaves
    that level stale, and the user's next wheel step jumps from it. Wheel events keep the two in step (Designer 16:
    1.2x per notch)."""
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import QApplication

    viewport = view.viewport()
    centre = QPointF(viewport.width() / 2.0, viewport.height() / 2.0)
    for _ in range(abs(notches)):
        event = QWheelEvent(
            centre,
            QPointF(viewport.mapToGlobal(centre.toPoint())),
            QPoint(0, 0),
            QPoint(0, 120 if notches > 0 else -120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        QApplication.sendEvent(viewport, event)
        _process_events(2)


def _whole_graph_rect(g: SDGraph) -> tuple[float, float, float, float, str] | None:
    """(x, y, w, h, description) around every node, frame and comment of g, or None for an empty graph. A comment counts
    as the graph view draws it, in the graph's coordinates, a node's comment too, or as a box of one unit at its corner
    when the view doesn't draw it, which the description counts (_comment_boxes; REVIEW.md HLP-39, HLP-384, HLP-387,
    HLP-389, HLP-390)."""
    from sd.api.sdgraphobjectcomment import SDGraphObjectComment
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame

    nodes = _nodes(g)
    objects = list(g.getGraphObjects())
    frames = [o for o in objects if isinstance(o, SDGraphObjectFrame)]
    comments = [o for o in objects if isinstance(o, SDGraphObjectComment)]
    boxes, undrawn = _comment_boxes(comments, _drawn_objects() if comments else None)  # Home closed, as for _fit_area
    if nodes:
        boxes.append(_nodes_bbox(g, [n.getIdentifier() for n in nodes])[1])
    for f in frames:
        (x, y), (w, h) = _xy(f.getPosition()), _xy(f.getSize())
        boxes.append((x, y, x + w, y + h))
    if not boxes:
        return None
    left, top, right, bottom = _bounds(boxes)
    return (
        left,
        top,
        right - left,
        bottom - top,
        'the whole graph (%d node(s), %d frame(s), %d comment(s)%s)'
        % (len(nodes), len(frames), len(comments), _undrawn(undrawn)),
    )


def _fit_view_to(
    g: SDGraph,
    node_ids: list[str] | None = None,
    frame: str | None = None,
    rect: Sequence[float] | None = None,
    what: str | None = None,
) -> None:
    """Fit the graph view to part of g, zooming only with wheel notches (see _wheel_zoom): the
    largest zoom, at most FIT_MAX_ZOOM, at which the area fits; then pan to its centre. The
    view found is whichever graph view is visible, so first make sure the editor's current
    graph is g (_same_graph)."""
    from PySide6.QtCore import QRectF
    from PySide6.QtWidgets import QApplication

    current = _current_graph()
    if not _same_graph(current, g):  # told apart by file first (REVIEW.md HLP-53)
        raise RuntimeError(
            'the graph in the editor is %s, not %s; not fitting the wrong view' % (_shown_as(current), _shown_as(g))
        )
    x, y, w, h, area_name = _fit_area(g, node_ids, frame, rect)
    what = what or area_name
    # keeps the view's wrappers alive
    mw = _main_window()
    view = _graph_view(mw)
    if view is None:
        raise RuntimeError('the graph view is not visible in Designer')
    pad = max(w, h) * FIT_PADDING + 20.0
    area = QRectF(x - pad, y - pad, w + 2 * pad, h + 2 * pad)
    viewport = view.viewport()
    target = min(FIT_MAX_ZOOM, viewport.width() / area.width(), viewport.height() / area.height())

    def zoom() -> float:
        return view.transform().m11()

    for _ in range(80):  # out until it fits (a stuck zoom ends the loop)
        before = zoom()
        if before <= target * 1.001:
            break
        _wheel_zoom(view, -1)
        if zoom() == before:
            break
    for _ in range(80):  # in while the next notch still fits
        before = zoom()
        _wheel_zoom(view, 1)
        if zoom() > target * 1.001:
            _wheel_zoom(view, -1)
            break
        if zoom() == before:
            break
    view.centerOn(area.center())  # panning leaves the zoom level alone
    _process_events()
    seen = view.mapToScene(viewport.rect()).boundingRect()
    # by what shows, not the padded area: an area in view at the smallest zoom (5 %) is fitted (REVIEW.md HLP-59).
    # Once, a whole self-test run's wheel steps did nothing, cause unknown: the view's state is for that (HLP-56).
    # A view not fitted is a result, not an error: the graph is open either way
    state = "view %dx%d, Designer's window active: %s" % (
        viewport.width(),
        viewport.height(),
        QApplication.activeWindow() is not None,
    )
    if not (seen.left() <= x and seen.top() <= y and seen.right() >= x + w and seen.bottom() >= y + h):
        result = 'could not fit %s in the view (it would need %.1f%%; %s)' % (what, target * 100, state)
    elif zoom() > FIT_MAX_ZOOM * 1.001:
        result = 'fitted %s, above 100 %% (the view ignored the zoom steps; %s)' % (what, state)
    else:
        result = 'fitted %s' % what
    print(
        '%s: zoom %d%%, visible %d,%d to %d,%d'
        % (result, round(zoom() * 100), seen.left(), seen.top(), seen.right(), seen.bottom())
    )


def open_graph(
    identifier: str | SDSBSCompGraph | None,
    node_id: str | None = None,
    node_ids: list[str] | None = None,
    frame: str | None = None,
    rect: Sequence[float] | None = None,
    function: str | None = None,
) -> None:
    """Open a graph in Designer's graph editor, or the function graph `function` of its package; fit the view to a
    frame, nodes or a rectangle, or centre it on one node; by default fit the whole graph. openResourceInEditor opens a
    function graph of the package, but a node's function it opens as the node's graph (the functions category's facts),
    so the server refuses that one. No call opens an FX-Map's own graph (the fx_maps category's facts), so centred on an
    FX-Map node, or fitted to nodes including one, it says so (_say_fx_maps_not_opened)."""
    graph = find_graph(identifier)
    g: SDGraph = _function_graph(graph, function)[1] if function else graph
    leave_home_screen()  # otherwise the graph opens behind it
    ui = _ui_mgr()
    ui.openResourceInEditor(g)
    _process_events()
    print('opened function graph' if function else 'opened', _shown_as(g))
    if node_ids or frame is not None or rect is not None:
        _fit_view_to(g, node_ids, frame, rect)
        _say_fx_maps_not_opened(g, [_graph_node(g, nid) for nid in node_ids or []])
        return
    if not node_id:
        # every node and frame, by wheel zoom: Designer's own "Fit in view (selection)" fits only the
        # user's selection when there is one (REVIEW.md HLP-32). The graph is open whatever the fit
        # does, so a failed fit is reported, not raised (HLP-35)
        current = _current_graph()
        if not _same_graph(current, g):
            # the open didn't do what was asked: an error, not a fit to report (REVIEW.md HLP-38)
            raise RuntimeError(
                'the graph in the editor is %s, not %s, after opening it' % (_shown_as(current), _shown_as(g))
            )
        area = _whole_graph_rect(g)
        if area:
            try:
                _fit_view_to(g, rect=area[:4], what=area[4])
            except (Exception, APIException) as e:
                print('could not fit the view: %s' % e)
    if node_id:
        node = _graph_node(g, node_id)  # never the graph: focusGraphNode with it crashed Designer (REVIEW.md HLP-41)
        view = _graph_view_id(g)  # the one shown (the editor_open_and_zoom check of the graph views)
        if view is None:
            raise RuntimeError('graph opened but no graph view shows it')
        ui.focusGraphNode(view, node)
        _process_events()
        shared = _shared_functions([node], graph.getPackage()) if function else None
        print('focused node %s %s' % (node.getIdentifier(), node_kind(node, shared)))
        _say_fx_maps_not_opened(g, [node])


def _say_fx_maps_not_opened(g: SDGraph, nodes: list[SDNode]) -> None:
    """Prints, for each FX-Map among `nodes`, nodes of g open_graph showed, that its own graph isn't opened, and how
    to read it instead."""
    for node in nodes:
        if _fx_map_graph(node) is not None:
            nid = node.getIdentifier()
            print(
                "Node %s is an FX-Map. Its own graph isn't opened from Python: openResourceInEditor opens the graph "
                'holding it instead. describe_graph(graph=%r, node_id=%r) lists it, or the user opens it in Designer.'
                % (nid, _graph_name(g), nid)
            )


def create_graph(name: str, save_path: str | None = None, size_log2: int = 11) -> None:
    """New package with one compositing graph (fixed output size 2^size_log2)."""
    from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
    from sd.api.sdbasetypes import int2
    from sd.api.sdproperty import SDPropertyInheritanceMethod
    from sd.api.sdvalueint2 import SDValueInt2

    _refuse_bad_size('size_log2', [size_log2], size_log2)
    if save_path:
        save_path = _path_to_save(save_path, 'no graph was created')
    pkg = _PM.newUserPackage()
    g = SDSBSCompGraph.sNew(pkg)
    g.setIdentifier(name)
    prop = _size_property(g)
    g.setPropertyInheritanceMethod(prop, SDPropertyInheritanceMethod.Absolute)
    g.setPropertyValue(prop, SDValueInt2.sNew(int2(size_log2, size_log2)))
    made = g.getIdentifier()
    print('created graph %s (%d px)%s' % (_graph_name(g), 2**size_log2, _changed('name', name, made)))
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        _PM.savePackageAs(pkg, save_path)
        print('saved package as', save_path)


def move_nodes(identifier: str | SDSBSCompGraph | None, positions: dict[str, Sequence[float]]) -> None:
    from sd.api.sdbasetypes import float2

    g = _graph_to_edit(identifier)
    # every node found and every position checked before any moves (REVIEW.md HLP-4, HLP-46)
    moves = [(nid, _node(g, nid), *_position(xy)) for nid, xy in positions.items()]
    for nid, node, x, y in moves:
        node.setPosition(float2(float(x), float(y)))
        print('moved %s to (%d, %d)' % (nid, x, y))


def list_atomic() -> None:
    g = _current_graph()
    if not isinstance(g, SDSBSCompGraph):  # a function graph lists sbs::function::* instead
        g = None
    before = _package_uids()
    try:
        try:
            if g is None:
                g = SDSBSCompGraph.sNew(_PM.newUserPackage())
            ids = sorted(atomic_definition_ids(g))
            print('RESOURCES_DIR=' + _APP.getPath(SDApplicationPath.DefaultResourcesDir))
            for i in ids:
                print('ATOMIC=' + i)
            # Designer's function nodes: each definition, label and description, on one line
            for definition, found in _function_definitions().items():
                texts = (definition, found.label, found.description)
                print('FUNCTION=' + '\t'.join(' '.join(text.split()) for text in texts))
        finally:
            _unload_new_packages(before)
    except BaseException:
        # untraced after an abort, which fires once: as describe_node's (REVIEW.md HLP-177)
        _unload_new_packages(before)
        raise
