"""The 3D view's AOV menu, its "3D render AOVs" button's (scene3d.AOV), for facts' checks of it (ROADMAP item 81): the
Designer code they send. What the checks re-measure, as measured on macOS in Designers an agent started (Designer
16.0.7, 2026-11-29; designer_helpers/scene3d.py):

- Once the 3D view has drawn with the Rasterizer, the menu lists 8 checkable entries (AOVS), Beauty checked. It lists
  the same 8 under each shader model. Each entry picked is then the one checked.
- The GPU Pathtracer lists the same 8 once it has drawn, and the Rasterizer lists the same 8 again once it is set back.
- An entry picked with Designer's window on screen restarts the view's sample count, which counts back to 8: 34 of 34
  picks with the Rasterizer.
- With Designer hidden, the menu still lists its entries, once the view has drawn. An entry picked there is the one
  checked. The view asks for a frame (an UpdateRequest) and draws none, so its render is the one before the pick
  (10 of 10). On screen again, its render was the one drawn on screen after that entry's pick (10 of 10).
- The Explorer's View Outputs In 3D View keeps the AOV: on a graph of two outputs (4 of 4), and on a graph of one
  output, through Designer's menu of the channels (2 of 2). So does the set-up's relink after a load (scene3d._relinked,
  3 of 3).
- With OpenGL set, the 3D panel's title names it, as the set-up reads the renderer (scene3d._renderer_shown); the
  renderer set back lists the 8 again. aov= is refused under OpenGL before anything changes, as Adobe's 3D view page
  gives AOVs to the Rasterizer and the GPU path tracer only (designer_helpers/scene3d.py's docstring).

Measured by probes, not checked here:
- each hidden pick brought one UpdateRequest (10 of 10). A hidden wait with no pick, then a render and the menu's
  read, brought none and no paint (3 of 3);
- an entry picked with the GPU Pathtracer, on screen, restarts the count, which counts back to 8 (6 of 6);
- the entry checked, picked again on screen, restarted nothing (3 of 3), so its wait would run to NO_RESTART: the
  set-up doesn't pick it;
- with Designer's window minimized, as with Designer hidden: the menu listed its entries, and each pick asked for a
  frame and drew none, the render the one before (4 of 4);
- View Outputs In 3D View on the project's OBJ, of two materials, kept the AOV too (2 of 2);
- with OpenGL the button is disabled, and the menu lists no entry after a load and hidden then shown again too;
- on screen, switched from the Rasterizer to OpenGL (3 of 3 each): the view painted 0.04 s after the 3D panel's title
  named OpenGL and showed no count. Its renders were alike 0.29 to 0.32 s after, on a watch made then (_Frames.rested,
  which compares renders where no count shows). The menu was empty at each, and still empty SETTLE_LIMIT later. Set
  back, the Rasterizer's view settled 0.40 to 0.41 s after its switch (_Frames.settled: the count restarted, then came
  back to the count at rest), its menu still empty then. It listed its 8 entries later: 0.57 to 2.27 s after the
  switch, on screen (7 of 7; REVIEW.md TST-1107). So neither the view drawn nor the view at rest tells OpenGL's empty
  menu from one not filled yet (REVIEW.md TST-1100);
- switched back from OpenGL to the Rasterizer, the menu lists its 8 entries with none checked, until a load checks
  Beauty;
- right after a renderer switch, to the GPU Pathtracer or back to the Rasterizer, on screen or with Designer hidden,
  the menu is empty and the button disabled. With the GPU Pathtracer it listed its entries 0.53 to 0.58 s after the
  switch, about 10 frames (6 of 6). Back on the Rasterizer from the GPU Pathtracer, on screen, it listed them 0.54
  to 0.64 s after the switch, after 11 paints, its count at 8 (7 of 7; REVIEW.md TST-1107): later than its view
  settled (the bullet on OpenGL above). So each check waits for the menu's entries first, as a check before it may
  leave the menu empty: the check of a load's AOV sets the renderer back with Designer hidden;
- in a Designer just started, hidden, before any 3D shot, the menu is empty and the button disabled (3 of 3);
- at each look of a 3D shot of a hidden Designer (shot3d._Screen.again), and at each of the set-up's reads of the AOV
  after a load (scene3d._aov_back), the menu listed its 8 entries. Measured over the first shot in each of 3 Designers
  just started, 6 shots right after a switch back to the Rasterizer, and 5 shots with the user's AOV at Material
  roughness: the project's OBJ twice, Designer's box.fbx, the Sphere and a tiling. After each of those 5, the user's
  AOV was shown again.
"""

from textwrap import dedent

# s at most for the AOV menu to list its entries (_am_filled), a safety net. After a renderer switch the menu listed
# them up to 2.27 s later, back on the Rasterizer from OpenGL: too close to SETTLE_LIMIT's 3 s, the limit before (the
# module docstring's probes; REVIEW.md TST-1107)
FILL_LIMIT = 10.0

# the AOV menu's entries, as it lists them once the 3D view has drawn with the Rasterizer or the GPU path tracer
AOVS = [
    'Beauty',
    'Material albedo',
    'Material IOR',
    'Material metalness',
    'Material roughness',
    'Material transmission',
    'Shading normal',
    'World position',
]

# Designer's side, after the helpers' text and state_file.STATE, whose _sf_aovs reads the menu and _sf_aov its entries
# checked: the names of the menu's entries; a wait for the menu to list any, on the watch `frames`, FILL_LIMIT at
# most, as it lists none for a while after a renderer switch, past the view's settle (the module docstring's probes);
# and an entry picked, waited for on `frames` as a step of the set-up waits (_Waiting), the mark taken before it
# returned. One checked already is neither picked nor waited for, as the set-up skips a value shown already
AOV = '_AM_FILL_LIMIT = %r\n' % FILL_LIMIT + dedent("""
    import json


    def _am_names():
        entries, keep = _sf_aovs()
        return [a.text() for a in entries]


    def _am_filled(frames):
        frames.until(lambda: bool(_am_names()), _AM_FILL_LIMIT)


    def _am_pick(frames, name):
        entries, keep = _sf_aovs()
        action = next(a for a in entries if a.text() == name)
        with _Waiting(frames) as waiting:
            waiting.needed = not action.isChecked()
            if waiting.needed:
                action.trigger()
        return waiting.since
""")
# The renderer checked printed after RENDERER=. Then Designer's window on screen, the menu listing its entries: each
# shader model of %r picked for the material the mesh uses, then the AOV menu's entries and those checked printed
# after LISTED=, then each entry picked in the reverse order, Beauty last, and the entries checked after each printed
# after PICKED=, both with the model. Then the GPU path tracer set, the renderer checked and its entries printed after
# GPU= once it lists any; then the renderer set back, the renderer checked and its entries printed after BACK= once
# it lists any. Each pick
# waited for on the view's frames. A Renderer menu lacking the GPU path tracer raises (view3d._menu_action), which
# prints neither
LISTED = AOV + dedent("""
    _am_was = _sf_checked('Renderer')
    _am_back = _am_was[0] if _am_was else 'Rasterizer'
    print('RENDERER=' + json.dumps(_am_was))
    try:
        with _sf_on_screen() as (_frames, _screen):
            _am_filled(_frames)  # a check before may leave it empty, setting the renderer back
            for _am_model in %r:
                _screen.again()
                _sf_model(_frames, _am_model)
                _am_listed = _am_names()
                print('LISTED=' + json.dumps([_am_model, _am_listed, _sf_aov()]))
                _am_picked = []
                for _am_name in reversed(_am_listed):
                    _screen.again()
                    _am_pick(_frames, _am_name)
                    _am_picked.append(_sf_aov())
                print('PICKED=' + json.dumps([_am_model, _am_picked]))
            _screen.again()
            _sf_renderer('GPU path tracer')
            _am_filled(_frames)
            print('GPU=' + json.dumps([_sf_checked('Renderer'), _am_names()]))  # the renderer set (REVIEW.md TST-1106)
            _sf_renderer(_am_back)
            _am_filled(_frames)
            print('BACK=' + json.dumps([_sf_checked('Renderer'), _am_names()]))
    finally:
        if _sf_checked('Renderer') != [_am_back]:  # set back already, unless the snippet stopped before
            _sf_renderer(_am_back)
""")
# Designer's window on screen, the menu listing its entries: each AOV of %r picked in turn, whether the view's count
# restarted since the pick and counted back to 8 (_Counts.settled) printed after ON= with it, then the render taken.
# Then Designer hidden, as the self-test keeps it, and each picked again, the view's frames watched from before it,
# printed after HIDDEN= with it: the entries checked, whether the view is off screen, and whether it asked for a frame
# and drew none by the pick's wait's end, then whether its render is the one before the pick. Then on screen again,
# whether the render is the one taken on screen after that AOV's pick, printed after SHOWN= with it. Each pick waited
# for on the view's frames
PICKS = AOV + dedent("""
    _am_mw = _main_window()
    _am_pair = %r
    _am_drawn = {}  # each AOV's render on screen once the view has settled after its pick
    with _sf_on_screen() as (_frames, _screen):
        _am_filled(_frames)
        for _am_name in _am_pair:
            _screen.again()
            _am_since = _am_pick(_frames, _am_name)
            _am_counts = _frames._counts
            print('ON=' + json.dumps([_am_name, _am_counts is not None and _am_counts.settled(_am_since[0])]))
            _am_drawn[_am_name] = _3d_render(_am_mw)
    for _am_name in _am_pair:
        _am_frames = _frames_of(_am_mw, _viewport(_3d_dock(_am_mw)))
        try:
            _am_before = _3d_render(_am_mw)
            _am_since = _am_pick(_am_frames, _am_name)
            _am_now = _am_frames.mark()  # before the render and the menu's read run Designer's events
            _am_after = _3d_render(_am_mw)
            print('HIDDEN=' + json.dumps([
                _am_name,
                _sf_aov(),
                _am_frames.off_screen(),
                _am_now[1] > _am_since[1],
                _am_now[0] == _am_since[0],
                _am_after == _am_before,
            ]))
        finally:
            _am_frames.close()
        with _sf_on_screen():
            print('SHOWN=' + json.dumps([_am_name, _3d_render(_am_mw) == _am_drawn[_am_name]]))
""")
# Designer's window on screen, the menu listing its entries: the AOV %r picked, then the outputs of each graph of %r
# put on the mesh through the Explorer, as graph= puts them (view3d._apply_outputs), each waited for on the view's
# frames; then the state file loaded (_state_load), the AOV picked again, and the editor's graph relinked as the set-up
# relinks it after a load (scene3d._relinked). The entries checked after each graph, after the load and after the
# relink printed as a list after KEPT=, then what the relink said after RELINKED=, each as JSON. Then Beauty picked
# again
KEPT = AOV + dedent("""
    _am_bar, _am_keep = _sf_bar()
    _am_aov = %r
    _am_kept = []
    with _sf_on_screen() as (_frames, _screen):
        _am_filled(_frames)
        _am_tree = _explorer_tree(_main_window(), _am_keep)
        for _am_graph in %r:
            _screen.again()
            _am_pick(_frames, _am_aov)
            _screen.again()
            with _Waiting(_frames):
                _apply_outputs(_am_tree, find_graph(_am_graph), _am_keep)
            _am_kept.append(_sf_aov())
        _screen.again()
        _state_load(_am_bar, _am_keep, _frames)()
        _am_kept.append(_sf_aov())
        _screen.again()
        _am_pick(_frames, _am_aov)
        _screen.again()
        with _Waiting(_frames):
            _am_relinked = _relinked(_am_tree, _am_keep, [])
        _am_kept.append(_sf_aov())
        _screen.again()
        _am_pick(_frames, 'Beauty')
    print('KEPT=' + json.dumps(_am_kept))
    print('RELINKED=' + json.dumps(_am_relinked))
""")
# The renderer checked printed after RENDERER=, the Rasterizer if none. Then OpenGL set, and the renderer the 3D
# panel's title names (scene3d._renderer_shown) printed after OPENGL=. OpenGL is left set, for a shot under it:
# RENDERER_BACK sets the renderer back
OPENGL = dedent("""
    print('RENDERER=' + (_sf_checked('Renderer') or ['Rasterizer'])[0])
    _sf_renderer('OpenGL')
    print('OPENGL=%s' % _renderer_shown(_3d_dock(_main_window())))
""")
# Designer's window on screen, the renderer %r set, and the menu's entries printed after BACK= once it lists any
RENDERER_BACK = AOV + dedent("""
    with _sf_on_screen() as (_frames, _screen):
        _sf_renderer(%r)
        _am_filled(_frames)
        print('BACK=' + json.dumps(_am_names()))
""")
