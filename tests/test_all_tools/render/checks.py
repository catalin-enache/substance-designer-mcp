"""Output: export_outputs, sbsar_info, render_sbs (seeds, sizes, formats) and preview_maps."""

import os
import re
import shutil
import subprocess
from ast import literal_eval
from base64 import b64decode
from textwrap import dedent

from server_tools.core import SBSRENDER
from server_tools.output import RENDER_FORMATS
from test_all_tools.common import (
    TEST_GRAPH,
    Ctx,
    Json,
    ToolArgs,
    _mean_png,
    check,
    designer_script,
    exported_and_rendered,
    helpers_source,
    is_image,
    picture,
    refused,
    shown_by_output,
    text,
)
from test_all_tools.render.two_d_view import shown


async def run(ctx: Ctx) -> None:
    c, scratch, G, clouds, sbs = ctx.c, ctx.scratch, ctx.G, ctx.clouds, ctx.sbs
    t = text(await c('export_outputs', {'graph': TEST_GRAPH, 'output_dir': os.path.join(scratch, 'export')}))
    check('export_outputs', 'from Designer', 'height.png  512x512' in t, t)
    # an output node with nothing connected: exported, or named as computing no image; never left
    # out without a word (REVIEW.md HLP-48)
    empty = re.search(
        r'EMPTY=(\d+)',
        text(await designer_script(c, 'render/add_output', graph=TEST_GRAPH, identifier='mcp_empty', label='EMPTY')),
    )
    try:
        r_ = await c(
            'export_outputs',
            {
                'graph': TEST_GRAPH,
                'output_dir': os.path.join(scratch, 'export_empty'),
                'outputs': ['height', 'mcp_empty'],
            },
        )
        # exported: an unconnected output still computes an image, the fact HLP-48's "not reproduced"
        # rests on; the node must exist, or the check would measure nothing (REVIEW.md TST-100)
        check(
            'export_outputs',
            'an output with nothing connected still computes an image, and is exported',
            empty is not None and 'mcp_empty.png' in text(r_),
            text(r_).strip()[-200:],
        )
    finally:
        if empty:
            await c('apply_edits', {'ops': [{'op': 'delete', 'node': empty.group(1)}], **G})
    t = text(await c('sbsar_info', {'sbs_path': sbs}))
    check('sbsar_info', 'graph + output', 'pkg://%s' % TEST_GRAPH in t and 'OUTPUT height' in t, t.splitlines()[0])
    # the graph seed set with a set op is still a control of the cooked graph (REVIEW.md HLP-25)
    check(
        'sbsar_info',
        'the graph seed set with a set op is still exposed',
        'INPUT $randomseed' in t,
        ' / '.join(l for l in t.splitlines() if 'INPUT' in l),
    )
    # and an Absolute one is not (GUIDE.md): a copy saved with it Absolute, the graph put back;
    # changing the inheritance resets the value, so the value goes back after it
    abs_sbs = os.path.join(scratch, 'seed_absolute.sbs')
    await designer_script(c, 'render/absolute_seed_copy', graph=TEST_GRAPH, path=abs_sbs)
    t_abs = text(await c('sbsar_info', {'sbs_path': abs_sbs}))
    check(
        'designer facts',
        'an Absolute graph $randomseed is not exposed in a .sbsar (GUIDE.md)',
        'INPUT $outputsize' in t_abs and 'INPUT $randomseed' not in t_abs,
        ' / '.join(l for l in t_abs.splitlines() if 'INPUT' in l),
    )
    # the stored seed (5) reaches the .sbsar too, added to the seed a render sets (GUIDE.md: "its
    # value is added to its parent's seed"; REVIEW.md TST-39, TST-44): copies storing 0 and 3 to compare
    seed_copies = {}
    for stored_seed in (0, 3):  # copies of the graph storing another seed
        seed_copies[stored_seed] = os.path.join(scratch, 'seed_stored%d.sbs' % stored_seed)
        await designer_script(
            c, 'render/stored_seed_copy', graph=TEST_GRAPH, seed=stored_seed, path=seed_copies[stored_seed]
        )
    zero_sbs = seed_copies[0]
    # and one with the clouds node's seed made Absolute (REVIEW.md TST-52); the graph's untouched
    abs_node_sbs = os.path.join(scratch, 'seed_absolute_node.sbs')
    await designer_script(c, 'render/node_seed_absolute_copy', graph=TEST_GRAPH, node=clouds, path=abs_node_sbs)
    import numpy as np
    from PIL import Image

    # both count: the stored value (5 vs 0 at render seed 0) and the render seed (0 vs 5 for the
    # copy storing 0), so neither replaces the other (REVIEW.md TST-40)
    # the height maps' pixels, or None where a render made no file
    seed_maps: dict[str, np.ndarray[tuple[int, ...], np.dtype[np.int_]] | None] = {}
    render_said: dict[str, str] = {}
    for name, path, seed in (
        ('stored5_seed0', sbs, 0),
        ('stored0_seed0', zero_sbs, 0),
        ('stored0_seed5', zero_sbs, 5),
        ('stored3_seed2', seed_copies[3], 2),
        ('abs_node_seed0', abs_node_sbs, 0),
        ('abs_node_seed5', abs_node_sbs, 5),
    ):
        d = os.path.join(scratch, 'seed_render_' + name)
        t_r = text(
            await c(
                'render_sbs',
                {'sbs_path': path, 'output_dir': d, 'outputs': ['height'], 'params': {'$randomseed': seed}},
            )
        )
        render_said[name] = t_r
        f = os.path.join(d, 'height.png')
        seed_maps[name] = np.array(Image.open(f)).astype(int) if os.path.isfile(f) else None

    def apart(a: str, b: str) -> int:
        ma, mb = seed_maps[a], seed_maps[b]
        return int(np.abs(ma - mb).max()) if ma is not None and mb is not None and ma.shape == mb.shape else -1

    stored, override = apart('stored5_seed0', 'stored0_seed0'), apart('stored0_seed0', 'stored0_seed5')
    # added: 3 + 2 gives the image of 0 + 5, within the parallel render noise (8, as export vs
    # render); a pair without zeros, since 5 + 0 = 0 + 5 also fits max, OR or XOR (REVIEW.md TST-44)
    added = apart('stored3_seed2', 'stored0_seed5')
    check(
        'designer facts',
        'an inherited graph seed stored in the .sbsar is added to the render seed (GUIDE.md)',
        stored > 8 and override > 8 and 0 <= added <= 8,
        'max difference: stored value %d, render seed %d, 3+2 vs 0+5 %d (/65535)%s'
        % (stored, override, added, '' if min(stored, override, added) >= 0 else ' | ' + t_r[-150:]),
    )
    # a node seed made Absolute ignores the render's seed: its noise is the same at render seed 0
    # and 5 (the height output's only randomness is that clouds node), while the copy where it
    # follows the graph changes (REVIEW.md TST-52)
    frozen = apart('abs_node_seed0', 'abs_node_seed5')
    # and the render seed did reach that copy: render_sbs only warns when an input isn't exposed
    # (REVIEW.md TST-58)
    reached = not any('is not exposed' in render_said[k] for k in ('abs_node_seed0', 'abs_node_seed5'))
    check(
        'designer facts',
        "a node $randomseed made Absolute ignores the render's seed (GUIDE.md)",
        0 <= frozen <= 8 and override > 8 and reached,
        'max difference: Absolute node, render seed 0 vs 5: %d; '
        'inherited: %d (/65535); render seed exposed: %s' % (frozen, override, reached),
    )
    # and back to a new graph's seed for the later checks (REVIEW.md TST-37)
    t = text(await c('apply_edits', {'ops': [{'op': 'set', 'node': 'graph', 'params': {'$randomseed': 0}}], **G}))
    check('self-test', 'the graph seed checks put the seed back as it was', '5 -> 0' in t, t)
    render_dir = os.path.join(scratch, 'render')
    t = text(await c('render_sbs', {'sbs_path': sbs, 'output_dir': render_dir, 'outputs': ['height']}))
    check('render_sbs', 'png', 'height.png  512x512' in t, t)
    import numpy as np
    from PIL import Image

    exported = np.array(Image.open(os.path.join(scratch, 'export', 'height.png'))).astype(int)
    rendered = np.array(Image.open(os.path.join(render_dir, 'height.png'))).astype(int)
    # the same to within a few 16-bit steps at a few pixels (export_outputs' docstring; seen: 27 of
    # 262144 pixels off by <= 3/65535); parallel renders aren't bit-identical, so allow 8
    worst = np.abs(exported - rendered).max() if exported.shape == rendered.shape else -1
    check(
        'export_outputs',
        'matches render_sbs within 16-bit rounding',
        0 <= worst <= 8,
        'max difference %d/65535, %d pixel(s) differ' % (worst, int((exported != rendered).sum())),
    )
    t = text(
        await c(
            'export_outputs',
            {
                'graph': TEST_GRAPH,
                'output_dir': os.path.join(scratch, 'export_exr'),
                'outputs': ['height'],
                'file_format': 'exr',
            },
        )
    )
    check(
        'export_outputs',
        'subset + exr',
        'height.exr' in t and os.path.isfile(os.path.join(scratch, 'export_exr', 'height.exr')),
        t,
    )
    r_ = await c(
        'export_outputs', {'graph': TEST_GRAPH, 'output_dir': os.path.join(scratch, 'none'), 'outputs': ['nope']}
    )
    check('export_outputs', 'error on unknown output', r_.is_error and 'no outputs exported' in text(r_), text(r_))
    # a requested name that matches nothing is reported, and two outputs with one name are refused
    # rather than written to one file (REVIEW.md HLP-34)
    t = text(
        await c(
            'export_outputs',
            {'graph': TEST_GRAPH, 'output_dir': os.path.join(scratch, 'typo'), 'outputs': ['height', 'heigth']},
        )
    )
    check('export_outputs', 'a requested name that matches nothing is reported', 'height.png' in t and 'heigth' in t, t)
    # ...and when none matches, the error lists the outputs there are (REVIEW.md HLP-36)
    r_ = await c(
        'export_outputs', {'graph': TEST_GRAPH, 'output_dir': os.path.join(scratch, 'typo2'), 'outputs': ['heigth']}
    )
    check(
        'export_outputs',
        'a request matching nothing lists the outputs',
        r_.is_error and 'height' in text(r_).replace('heigth', ''),
        text(r_).strip()[-150:],
    )
    twin = text(await designer_script(c, 'render/add_output', graph=TEST_GRAPH, identifier='Height', label='TWIN'))
    twin_id = re.search(r'TWIN=(\S+)', twin)
    r_ = await c('export_outputs', {'graph': TEST_GRAPH, 'output_dir': os.path.join(scratch, 'twins')})
    # 'Height' and 'height': one file on macOS and Windows file systems (REVIEW.md HLP-36)
    check(
        'export_outputs',
        'two outputs with one name (in any case) are refused',
        r_.is_error
        and 'height' in text(r_).lower()
        and not os.path.exists(os.path.join(scratch, 'twins', 'height.png')),
        text(r_).strip()[-150:],
    )
    if twin_id:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': twin_id.group(1)}], **G})
    t = text(await c('sbsar_info', {'sbs_path': sbs}))
    check('sbsar_info', 'exposed input + size', 'INPUT floor FLOAT4' in t and 'INPUT $outputsize' in t, '')
    means = []
    for v in (0.1, 0.9):
        d = os.path.join(scratch, 'floor_%s' % v)
        t = text(
            await c('render_sbs', {'sbs_path': sbs, 'output_dir': d, 'size_log2': 7, 'params': {'floor': [v] * 4}})
        )
        means.append(t)
    check('render_sbs', 'size override 128', 'height.png  128x128' in means[0], means[0])
    check(
        'render_sbs',
        'exposed param changes output',
        _mean_png(os.path.join(scratch, 'floor_0.1', 'height.png')) + 0.3
        < _mean_png(os.path.join(scratch, 'floor_0.9', 'height.png')),
        '',
    )
    t = text(
        await c(
            'render_sbs', {'sbs_path': sbs, 'output_dir': render_dir, 'output_format': 'exr', 'params': {'nope': 1}}
        )
    )
    check('render_sbs', 'exr + unexposed warning', 'height.exr' in t and "input 'nope' is not exposed" in t, t)
    check(
        'render_sbs',
        'cooking leaves no .sbsar next to the .sbs',
        not os.path.exists(os.path.splitext(sbs)[0] + '.sbsar'),
        '',
    )
    sbsar = _cooked(sbs, os.path.join(scratch, 'cooked'))
    t = text(await c('sbsar_info', {'sbs_path': sbsar}))
    check('sbsar_info', 'reads a .sbsar', 'OUTPUT height' in t, t.splitlines()[0] if t else '')
    t = text(
        await c(
            'render_sbs',
            {
                'sbs_path': sbsar,
                'output_dir': os.path.join(scratch, 'from_sbsar'),
                'graph': TEST_GRAPH,
                'output_format': 'tga',
            },
        )
    )
    check('render_sbs', 'from a .sbsar, graph, tga', re.search(r'height\.tga  \d+x\d+', t) is not None, t)
    # cooking drops the graph's default parent size: a .sbsar keeps 256 px, and says so
    check(
        'render_sbs',
        '.sbsar: own default size, stated',
        'height.tga  256x256' in t and "the .sbsar's own default, 256 px" in t,
        t,
    )
    t = text(
        await c(
            'render_sbs', {'sbs_path': sbsar, 'output_dir': os.path.join(scratch, 'from_sbsar_512'), 'size_log2': 9}
        )
    )
    check('render_sbs', '.sbsar with size_log2', 'height.png  512x512' in t, t.splitlines()[-1])
    r_ = await c(
        'render_sbs', {'sbs_path': sbsar, 'output_dir': os.path.join(scratch, 'nope'), 'graph': 'no_such_graph'}
    )
    check('render_sbs', 'error on unknown graph', r_.is_error and 'no_such_graph' in text(r_), text(r_))
    # a ready-made material from a subfolder of the library, in a graph of its own (ROADMAP item 41): added by its
    # path, computed in Designer, saved, and cooked, since the saved file refers to it as sbs://materials/pbr/...
    mat = {'graph': TEST_GRAPH + '_material'}
    mat_sbs = os.path.join(scratch, 'uses_material.sbs')
    await c('create_graph', {'name': mat['graph'], 'save_path': mat_sbs, 'size_log2': 8})
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add', 'definition': 'materials/pbr/bricks_001', 'ref': 'm'},
                    {'op': 'add', 'definition': 'output', 'ref': 'o', 'position': [300, 0]},
                    {'op': 'connect', 'from': 'm', 'output': 'basecolor', 'to': 'o', 'input': 'inputNodeOutput'},
                ],
                **mat,
            },
        )
    )
    check(
        'apply_edits',
        'add: a material in a subfolder, its basecolor wired',
        'instance:bricks_001' in t
        and 'applied 3 op' in t
        and 'basecolor' in t.split('applied 3 op')[0].splitlines()[-1],
        t,
    )
    t = text(await c('export_outputs', {'output_dir': os.path.join(scratch, 'material'), **mat}))
    check('export_outputs', 'a material in a subfolder computes', 'exported 1 file(s)' in t, t)
    await c('save_package', {'graph_or_path': mat_sbs})
    with open(mat_sbs, encoding='utf-8') as mat_file:
        saved = mat_file.read()
    t = text(await c('render_sbs', {'sbs_path': mat_sbs, 'output_dir': os.path.join(scratch, 'material_render')}))
    check(
        'render_sbs',
        'a material in a subfolder cooks and renders',
        'sbs://materials/pbr/bricks_001.sbs' in saved and '.png' in t and 'ERROR' not in t,
        t[-300:],
    )
    # and it shows something: a real material isn't one flat colour
    rendered_material = np.array(Image.open(os.path.join(scratch, 'material_render', 'output.png'))).astype(float)
    check(
        'render_sbs',
        'a material in a subfolder renders an image with detail',
        bool(rendered_material[..., :3].std() > 1),
        str(rendered_material[..., :3].std()),
    )
    # a material's first output is `diffuse`, off by default and black on a metal, so a tool picking the first says so
    # (REVIEW.md HLP-65). GUIDE.md's library facts rely on these
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add', 'definition': 'materials/pbr/metal_003', 'ref': 'metal'},
                    {'op': 'add', 'definition': 'output', 'ref': 'o2', 'position': [300, 300]},
                    {'op': 'connect', 'from': 'metal', 'to': 'o2', 'input': 'inputNodeOutput'},
                ],
                **mat,
            },
        )
    )
    metal = re.search(r"ref 'metal' = (\d+)", t)
    output2 = re.search(r"ref 'o2' = (\d+)", t)
    check(
        'apply_edits',
        'connect takes the output tagged base colour, and says so',
        '.basecolor' in t and 'tagged base colour, of 9' in t,
        t[-300:],
    )
    metal_id = metal.group(1) if metal else ''
    r_ = await c('preview_node', {'node_id': metal_id, 'max_size': 64, **mat})
    check(
        'preview_node',
        'says which output it took',
        is_image(r_) and "'basecolor', tagged base colour, of 9" in text(r_),
        text(r_)[:200],
    )
    r_ = await c('preview_node', {'node_id': metal_id, 'output': 'basecolor', 'max_size': 64, **mat})
    check(
        'preview_node',
        'says nothing when told the output',
        is_image(r_) and 'no output given' not in text(r_),
        text(r_)[:200],
    )
    diffuse = text(await c('node_stats', {'node_id': metal_id, 'output': 'diffuse', **mat}))
    basecolor = text(await c('node_stats', {'node_id': metal_id, 'output': 'basecolor', **mat}))
    metal_means = [re.findall(r'mean[ =:]*([0-9.]+)', stats) for stats in (diffuse, basecolor)]
    check(
        'designer facts',
        "a metal's diffuse map is black, its basecolor isn't",
        bool(metal_means[0])
        and bool(metal_means[1])
        and max(map(float, metal_means[0][:3])) < 0.01
        and max(map(float, metal_means[1][:3])) > 0.3,
        diffuse[:150] + ' | ' + basecolor[:150],
    )
    t = text(await c('describe_node', {'definition': 'materials/pbr/metal_003'}))
    check(
        'designer facts',
        "a material's normal_format defaults to DirectX",
        re.search(r'normal_format\b.*\n.*0;|DirectX=0', t) is not None and 'OpenGL=1' in t,
        '\n'.join(l for l in t.splitlines() if 'irectX' in l or 'normal_format' in l)[:300],
    )
    # a sweep names the output it looks at (the normal map moves, the diffuse doesn't)
    r_ = await c(
        'sweep_param', {'node_id': metal_id, 'param': 'normal_intensity', 'values': [1], 'tile_size': 64, **mat}
    )
    check('sweep_param', 'says which output it took', 'tagged base colour, of 9' in text(r_), text(r_)[:250])
    # the tools that measure carry the same note, and measure the tagged map: not a black one (HLP-66)
    t = text(await c('node_stats', {'node_id': metal_id, **mat}))
    check(
        'node_stats',
        'with no output, the tagged map, and says so',
        'tagged base colour' in t and '.basecolor' in t,
        t[:200],
    )
    t = text(await c('check_tiling', {'node_id': metal_id, 'axis': 'horizontal', **mat}))
    check(
        'check_tiling',
        'with no output, the tagged map, and says so',
        'tagged base colour' in t and '.basecolor' in t,
        t[:200],
    )
    # diff_graph names a rewired output (REVIEW.md SRV-59)
    await c('save_package', {'graph_or_path': mat_sbs})
    await c(
        'apply_edits',
        {
            'ops': [
                {
                    'op': 'connect',
                    'from': metal_id,
                    'output': 'metallic',
                    'to': output2.group(1) if output2 else '',
                    'input': 'inputNodeOutput',
                }
            ],
            **mat,
        },
    )
    t = text(await c('diff_graph', mat))
    check('diff_graph', 'names a rewired output', '.metallic added' in t and '.basecolor removed' in t, t)
    # a custom package: its own name for the map, tagged by the user (not Designer's name, not its first output).
    # Two unsaved packages of their own, unloaded here and never saved: saving a graph that uses an unsaved package
    # makes Designer ask where to save it, in a dialog on the user's screen (REVIEW.md SRV-60)
    t = text(
        await c(
            'execute_designer_code',
            {
                'code': helpers_source()
                + (
                    dedent("""
                        from sd.api.sdvaluearray import SDValueArray
                        from sd.api.sdvaluestring import SDValueString
                        from sd.api.sdvalueusage import SDValueUsage
                        from sd.api.sdusage import SDUsage
                        from sd.api.sdtypeusage import SDTypeUsage
                        custom = SDSBSCompGraph.sNew(_PM.newUserPackage())
                        custom.setIdentifier('mcp_selftest_custom')
                        for ident, tag in (('mask', None), ('albedo', 'baseColor')):
                            o = custom.newNode('sbs::compositing::output')
                            o.setAnnotationPropertyValueFromId('identifier', SDValueString.sNew(ident))
                            if tag:
                                tags = SDValueArray.sNew(SDTypeUsage.sNew(), 0)
                                tags.pushBack(SDValueUsage.sNew(SDUsage.sNew(tag, 'RGBA', 'sRGB')))
                                o.setAnnotationPropertyValueFromId('usages', tags)
                        host = SDSBSCompGraph.sNew(_PM.newUserPackage())
                        host.setIdentifier('mcp_selftest_custom_host')
                        n = host.newInstanceNode(custom)
                        outs = [p.getId() for p in n.getProperties(SDPropertyCategory.Output)]
                        try:
                            print('CUSTOM=' + _output_note(_default_output(n, outs)[1]))
                        finally:
                            for g in (host, custom):
                                _PM.unloadUserPackage(g.getPackage())
                    """)
                )
            },
        )
    )
    check(
        'designer facts',
        "a custom package's tagged output is taken",
        "CUSTOM=no output given: 'albedo', tagged base colour, of 2" in t,
        t[-250:],
    )
    r_ = await c('preview_maps', {'map_dir': os.path.join(scratch, 'export')})
    check('preview_maps', 'all maps in a folder', is_image(r_), '' if is_image(r_) else text(r_))
    r_ = await c('preview_maps', {'map_dir': render_dir, 'names': ['height'], 'tile_size': 256})
    check('preview_maps', 'side by side', is_image(r_), '')
    r_ = await c('preview_maps', {'map_dir': render_dir, 'names': ['height'], 'crop': [0, 0, 128, 128]})
    check('preview_maps', 'crop', is_image(r_), '')
    await check_a_graph_in_a_folder_is_rendered(ctx)
    await check_a_graph_is_rendered_by_its_address(ctx)
    await check_a_format_sbsrender_doesnt_write_is_refused(ctx)
    await check_preview_maps_compares_a_folder_with_a_copy(ctx)
    await check_preview_maps_passes_a_graph_computed_again(ctx)
    await check_preview_maps_finds_a_map_a_parameter_changed(ctx)
    await check_a_cooked_noise_differs_from_designers_in_a_graph_sized_by_its_parent(ctx)


def _cooked(sbs: str, folder: str) -> str:
    """The .sbsar sbscooker makes of a .sbs in `folder`."""
    import server as mcp_server_module  # for the sbscooker path only

    os.makedirs(folder, exist_ok=True)  # sbscooker needs the folder to exist
    # SBSCOOKER: server_tools.core's, re-exported by server.py at runtime
    subprocess.run(
        [mcp_server_module.SBSCOOKER, '--inputs', sbs, '--output-path', folder],  # type: ignore[attr-defined]
        capture_output=True,
        timeout=300,
    )
    return os.path.join(folder, os.path.splitext(os.path.basename(sbs))[0] + '.sbsar')


# a saved package of two graphs of one identifier, a red one of 512 px at the root and a blue one of 128 px in a folder,
# their sizes overridable
TWO_WALLS = dedent("""
    from sd.api.sdbasetypes import ColorRGBA
    from sd.api.sdvaluecolorrgba import SDValueColorRGBA
    from sd.api.sdvaluestring import SDValueString
    pkg = _PM.newUserPackage()
    folder = SDResourceFolder.sNew(pkg)
    folder.setIdentifier(%r)
    for where, colour, log2 in ((pkg, (1, 0, 0, 1), 9), (folder, (0, 0, 1, 1), 7)):
        g = SDSBSCompGraph.sNew(where)
        g.setIdentifier(%r)
        set_graph_size(g, log2)
        uniform, out = (g.newNode('sbs::compositing::' + kind) for kind in ('uniform', 'output'))
        uniform.setInputPropertyValueFromId('outputcolor', SDValueColorRGBA.sNew(ColorRGBA(*colour)))
        out.setAnnotationPropertyValueFromId('identifier', SDValueString.sNew('out'))
        uniform.newPropertyConnectionFromId('unique_filter_output', out, 'inputNodeOutput')
    _PM.savePackageAs(pkg, %r)
    _PM.unloadUserPackage(pkg)""")


async def check_a_graph_in_a_folder_is_rendered(ctx: Ctx) -> None:
    """Beside one at the root, and named by its path (REVIEW.md SRV-442, SRV-443)."""
    from PIL import Image

    c, name = ctx.c, 'mcp_selftest_wall'
    sbs = os.path.join(ctx.scratch, 'two_walls.sbs')
    if refused(await c('execute_designer_code', {'code': ctx.helper_source + TWO_WALLS % ('mats', name, sbs)})):
        return
    red, blue = (255, 0, 0), (0, 0, 255)
    cases: list[tuple[str, ToolArgs, dict[str, tuple[int, int, int]]]] = [
        ('every graph, one in a folder', {}, {name + '_out.png': red, 'mats/%s_out.png' % name: blue}),
        ('one in a folder, by its path', {'graph': 'mats/' + name}, {'out.png': blue}),
    ]
    for k, (what, graph, files) in enumerate(cases):
        out = os.path.join(ctx.scratch, 'two_walls_%d' % k)
        for again in ('', ', over the files there'):
            t = text(await c('render_sbs', {'sbs_path': sbs, 'output_dir': out, **graph}))
            listed = re.findall(r'^(\S+\.png)  \d+x\d+$', t, re.M)
            got = {f: Image.open(os.path.join(out, f)).convert('RGB').getpixel((0, 0)) for f in listed}
            ok = got == files and 'Rendered %d file(s)' % len(files) in t
            check('render_sbs', what + again, ok, '%s | %s' % (got, t[-400:]))


async def check_a_graph_is_rendered_by_its_address(ctx: Ctx) -> None:
    """Named by its path, by its address as sbsar_info prints it (pkg://) or as Designer and the other tools do
    (pkg:///), the same graph renders, at the same default size, from a .sbs and from a .sbsar."""
    from PIL import Image

    name = 'mcp_selftest_wall'
    sbs = os.path.join(ctx.scratch, 'addressed_walls.sbs')
    if refused(await ctx.c('execute_designer_code', {'code': ctx.helper_source + TWO_WALLS % ('mats', name, sbs)})):
        return
    of_sbs, of_sbsar = "using the graph's default parent size, %d px", "the .sbsar's own default, %d px"
    red, blue = (255, 0, 0), (0, 0, 255)
    for file, note, sizes in ((sbs, of_sbs, (512, 128)), (_cooked(sbs, ctx.scratch), of_sbsar, (256, 256))):
        kind = os.path.splitext(file)[1]
        for path, colour, size in zip((name, 'mats/' + name), (red, blue), sizes, strict=True):
            for k, start in enumerate(('', 'pkg://', 'pkg:///')):
                out = os.path.join(ctx.scratch, 'addressed', kind, str(size), os.path.dirname(path), str(k))
                r_ = await ctx.c('render_sbs', {'sbs_path': file, 'output_dir': out, 'graph': start + path})
                t, got = text(r_), None
                if not r_.is_error:
                    image = Image.open(os.path.join(out, 'out.png')).convert('RGB')
                    got = image.size, image.getpixel((0, 0))
                ok = got == ((size, size), colour) and note % size in t
                check('render_sbs', '%s, the graph given as %s' % (kind, start + path), ok, '%s | %s' % (got, t[-400:]))


async def check_a_format_sbsrender_doesnt_write_is_refused(ctx: Ctx) -> None:
    """A file named after an output, in the folder rendered to, stays as it is, a package or another file: sbsrender
    empties it before it refuses the format (REVIEW.md HLP-455, SRV-465). The formats taken are those that sbsrender's
    help lists, in upper case too."""
    stated = subprocess.run([str(SBSRENDER), 'render', '--help'], capture_output=True, text=True, timeout=60).stdout
    listed = re.search(r'Formats Supported: ([^.]*)\.', stated)
    formats = ' '.join(listed[1].split()) if listed else ''
    check('render_sbs', "the formats taken are those of sbsrender's help", formats == RENDER_FORMATS, formats)
    out = os.path.join(ctx.scratch, 'files_there')
    t = text(await ctx.c('render_sbs', {'sbs_path': ctx.sbs, 'output_dir': out, 'output_format': 'TGA'}))
    check('render_sbs', 'a format in upper case', 'height.TGA  512x512' in t, t)
    for kind in ('sbs', 'sbsar', 'gif', ''):
        there = os.path.join(out, 'height' + (kind and '.' + kind))
        with open(there, 'w', encoding='utf-8') as f:
            f.write('a file there')
        r = await ctx.c('render_sbs', {'sbs_path': ctx.sbs, 'output_dir': out, 'output_format': kind})
        with open(there, encoding='utf-8') as f:
            left = f.read()
        said = "render_sbs doesn't write the format '%s', so nothing was rendered. It writes surface, dds, " % kind
        what = 'refuses the format %r, a file of that name left as it is' % kind
        ok = r.is_error and said in text(r) and left == 'a file there'
        check('render_sbs', what, ok, '%r | %s' % (left, text(r)[:300]))


async def check_preview_maps_compares_a_folder_with_a_copy(ctx: Ctx) -> None:
    # compare_to (ROADMAP.md item 1): a folder of exported maps against a copy of itself, which no render noise reaches
    before = os.path.join(ctx.scratch, 'compare_before')
    await ctx.c('export_outputs', {'graph': TEST_GRAPH, 'output_dir': before})
    copy = os.path.join(ctx.scratch, 'compare_copy')
    shutil.copytree(before, copy)
    r_ = await ctx.c('preview_maps', {'map_dir': before, 'compare_to': copy})
    lines = text(r_).splitlines()
    kinds = [content.type for content in r_.content]
    check(
        'preview_maps',
        'compare_to: a folder against a copy of itself, every map identical, its text then an image',
        not r_.is_error
        and kinds == ['text', 'image']
        and len(lines) == 2
        and lines[0].startswith('1 of 1 maps match')
        and lines[1].startswith('PASS  height: identical'),
        '%s | %s' % (kinds, ' / '.join(lines)),
    )


async def check_preview_maps_passes_a_graph_computed_again(ctx: Ctx) -> None:
    # compare_to (ROADMAP.md item 1): two exports of the graph, computed again between them, pass at the default
    # tolerance, which such noise set (REVIEW.md TST-1323). Two exports back to back are byte-identical, as Designer
    # reuses its result (ROADMAP.md item 17), so the size changes and is set back between them. The check can't require
    # the maps to differ: a graph computed again so gave identical maps in some runs (REVIEW.md TST-1323), so a
    # difference proves nothing reliable. Its detail says whether they differed, and by how much
    c, G = ctx.c, ctx.G
    first, again = os.path.join(ctx.scratch, 'again_first'), os.path.join(ctx.scratch, 'again_second')
    await c('export_outputs', {'graph': TEST_GRAPH, 'output_dir': first})
    t = text(await c('list_graph_inputs', G))
    size = re.search(r'^size: overridable, default (\d+) px', t, re.M)  # as the preparation made it
    check('self-test', 'the render graph has an overridable size', size is not None, t)
    if size is None:
        return
    log2 = int(size.group(1)).bit_length() - 1
    try:  # computed again: its size changed, then set back
        t = text(await c('set_graph_size', {'size_log2': log2 - 1, 'overridable': True, **G}))
        halved = 'size: overridable, default %d px' % 2 ** (log2 - 1) in t  # else the exports are back to back
        check('self-test', 'the compare_to check halves the size, so the graph computes again', halved, t)
    finally:
        t = text(await c('set_graph_size', {'size_log2': log2, 'overridable': True, **G}))
        check('self-test', 'the compare_to check puts the size back as it was', size.group(0) in t, t)
    if not halved:
        return
    await c('export_outputs', {'graph': TEST_GRAPH, 'output_dir': again})
    t = text(await c('preview_maps', {'map_dir': again, 'compare_to': first}))
    passed = re.search(r'^PASS  height: (identical|max \d+/65535)', t, re.M)  # identical, or the largest difference
    check(
        'preview_maps',
        'compare_to: an export of the graph computed again passes at the default tolerance',
        passed is not None,
        passed.group(0) if passed else t,
    )


async def check_preview_maps_finds_a_map_a_parameter_changed(ctx: Ctx) -> None:
    # compare_to (ROADMAP.md item 1): an export after a change of the graph's input `floor` against the export before it
    # fails on the height map it changes, and passes with a tolerance above its largest difference: the same two
    # folders, so no render noise decides either
    c, G = ctx.c, ctx.G
    before, after = os.path.join(ctx.scratch, 'floor_before'), os.path.join(ctx.scratch, 'floor_after')
    await c('export_outputs', {'graph': TEST_GRAPH, 'output_dir': before})
    t = text(await c('apply_edits', {'ops': [{'op': 'set', 'node': 'graph', 'params': {'floor': [0.6] * 4}}], **G}))
    was = re.search(r'^graph\.floor[^:]*: (.+) -> ', t, re.M)  # the set op's old -> new
    check('self-test', "the set op answers floor's value before it", was is not None, t)
    if was is None:
        return
    try:
        await c('export_outputs', {'graph': TEST_GRAPH, 'output_dir': after})
    finally:  # floor as it was, for the checks after this one (REVIEW.md TST-1326)
        floor = [float(v) for v in literal_eval(was.group(1))]
        back = text(await c('apply_edits', {'ops': [{'op': 'set', 'node': 'graph', 'params': {'floor': floor}}], **G}))
        check(
            'self-test',
            'the compare_to check puts floor back as it was',
            re.search(r'^graph\.floor[^:]*: .* -> %s$' % re.escape(was.group(1)), back, re.M) is not None,
            back,
        )
    t = text(await c('preview_maps', {'map_dir': after, 'compare_to': before}))
    largest = re.search(r'^FAIL  height: max (\d+)/65535', t, re.M)
    check('preview_maps', 'compare_to: a map a parameter changed fails', largest is not None, t)
    if largest is None:
        return
    above = (int(largest.group(1)) + 1) / 65535
    t = text(await c('preview_maps', {'map_dir': after, 'compare_to': before, 'tolerance': above}))
    check(
        'preview_maps',
        'tolerance: above the largest difference, the changed map passes',
        re.search(r'^PASS  height: max %s/65535' % largest.group(1), t, re.M) is not None,
        t,
    )


async def check_a_cooked_noise_differs_from_designers_in_a_graph_sized_by_its_parent(ctx: Ctx) -> None:
    """The library's fractal_sum_base_2 computes a size inside it with the library's function non_square_output_size.
    In a graph whose size follows its parent, the cooked render, which a .sbsar gives, follows that computation, and
    Designer's own compute doesn't: export_outputs and the 2D view show one noise, render_sbs another. With the graph's
    size fixed, all three show one (export_outputs' and render_sbs' docstrings)."""
    import numpy as np
    from PIL import Image

    c = ctx.c
    noise: dict[str, Json] = {
        'op': 'add',
        'definition': 'noise_fractal_sum_base.sbs/fractal_sum_base_2',
        'ref': 'noise',
        'params': {'MinLevel': 6, 'MaxLevel': 7},
    }
    for name, by_parent, said in (
        ('mcp_selftest_fixed', False, 'a graph of a fixed size: one noise exported, cooked and in the 2D view'),
        (
            'mcp_selftest_by_parent',
            True,
            'a graph sized by its parent: the exported noise in the 2D view, another cooked',
        ),
    ):
        graph = {'graph': name}
        if refused(await c('create_graph', {'name': name, 'size_log2': 9})):
            return
        if refused(await c('apply_edits', {'ops': [noise, *shown_by_output('noise')], **graph})):
            return
        if refused(await c('set_graph_size', {'size_log2': 9, 'overridable': by_parent, **graph})):
            return
        folders = await exported_and_rendered(ctx, name)
        if folders is None or refused(await c('open_graph', graph)):
            return
        shot = b64decode(picture(await c('screenshot_designer', {'panel': '2d', 'max_size': 500})))
        exported, cooked = (np.array(Image.open(os.path.join(f, 'noise.png'))).astype(int) for f in folders)
        worst = int(np.abs(exported - cooked).max())
        in_view, cooked_in_view = (shown(shot, (side / 257).astype(np.uint8)) for side in (exported, cooked))
        # 8/65535: what a parallel render differs by (above). A shot of the image matched 0.998, of the other noise 0.39
        one, another = cooked_in_view > 0.9 and worst <= 8, cooked_in_view < 0.5 and worst > 6553
        check(
            'designer facts',
            said,
            in_view > 0.9 and (another if by_parent else one),
            'export and render differ by %d/65535 at most; the 2D view matches the export %.3f, the render %.3f'
            % (worst, in_view, cooked_in_view),
        )
