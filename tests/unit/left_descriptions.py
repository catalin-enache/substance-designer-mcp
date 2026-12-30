"""What the descriptions of the five largest tools held until they were made short, by the entry of the guide's section
that holds it now (test_guide.py): a session loads a tool whole, and most calls don't need it (the user, with the
shorter descriptions: "Yes, build it", 2026-12-28, "Yes, build them", 2026-12-29). In the words that it had there, or as
the section's entry gives them once cut into a list. LEFT_DESCRIPTIONS gives each tool's, by its name."""

from server_tools.image_reading import REFERENCE_ORIENTATION

# apply_edits', until 2026-12-28: those of its parameter `ops` too, as the others' hold their parameters'
LEFT_APPLY_EDITS = {
    'The call': (
        'a string other than "graph"',
        "Every field's name, every node, frame and comment an op names, and every position, is checked before any op runs.",
        "a field the op doesn't take, a field it needs left out, an unknown id, a ref not added by an earlier op",
        "nodes that isn't a non-empty list, a bad size, colour or at, or an edit of nothing",
        'or identical copies all taken by earlier ops of the call',
        "a node, input or function op's bad value, a wrong connector or parameter id, a function graph still called",
        "If that Undo can't be made, the error says what stays applied, with the nodes added; if it was sent but not seen "
        'landing, the error says to look first.',
        'nothing before the failing op was applied',
    ),
    'add': (
        "('tile_generator', 'hbao.sbs/hbao', 'materials/pbr/bricks_001', 'instance:arc_pavement', as describe_node takes "
        'it)',
        'by default to the right of the existing nodes',
        'a bad one refuses the whole add, so no node is left',
    ),
    'identifier, label, usage': (
        "an output node's, on add or set",
        '(letters, digits, _ and -)',
        'which replaces any tag it had (RGBA; sRGB for baseColor, diffuse, emissive and specular, otherwise Linear)',
        'On another node, with params on a set op, or badly formed, they refuse the whole batch',
        'identifier another output has, in any case, is refused when its op runs',
        'Renaming an output that existed before this call can break a closed graph using it: the result says so, tell the '
        'user.',
    ),
    'set': (
        "(an overridable graph's size is refused: use set_graph_size)",
        "enums by id or number ('max', 5 or '5')",
        'Every value is checked before any is set.',
        'or replace the function with set_function; so is one with a function that has no output node',
        'On "graph" itself, a value replaces a function, unless it is the one shown',
        'is made Absolute so its value takes effect ($format and $outputsize ignore theirs while inherited)',
        "inherited, its value counts (added to the parent's seed), and only an inherited seed follows the graph's seed and "
        "the cooked .sbsar's Random Seed",
        'To fix a seed on purpose, change its inheritance with execute_designer_code.',
        'above 13 or below 0 is refused',  # REVIEW.md HLP-87
        'position 0 to 1, alpha 1 if left out; an optional third item is the midpoint, 0 if left out',
        'is linear at 0, its default, where midpoints change nothing, eases at 1, where they act, and at 3 holds each '
        "key's colour up to the next",
        # REVIEW.md SRV-245: what an agent setting a hard edge needs. The `params` check of keys measures it at the
        # default interpmode alone (tests/test_all_tools/params/checks.py), so the sentence names that mode, and so does
        # the one on a colour input, measured there too (REVIEW.md SRV-246)
        'At interpmode 0, of two keys at one position, the first listed shows.',
        'At interpmode 0, a colour input gave every pixel the colour of the key at position 0',
        'joined by straight lines; [[x, y], [left x, y], [right x, y]] gives a point Bezier handles, as absolute points',
        'Only curveluminance acts on a grey input. On a colour one it acts on R, G and B after curvered',
        'the list replaces every key, [] removes them',
        "a whole graph's listing gives their count, and node_ids on the node gives every key",
    ),
    'connect': (
        'the output tagged base colour, else the first; the result says which',
        '(a letter after the #)',
        "It is made with the output's type if missing",
        'each appears once the one before it has a connection',
    ),
    'disconnect': ("the connection(s) going into the node's input connector",),
    'delete': ('the node and its connections',),
    'copy': (
        "their functions with the comments and frames in them, an FX-Map's own graph, its input values",
        'Nothing reads the copy until a connect op links it to something.',
        "the copy isn't docked, its links show as wires, and each node of its FX-Map graph has a parameter set of its own",
        'an output or an input node, as each needs an identifier of its own',
        "The node's functions keep reading it.",
        'a colour takes all 4 numbers',
        'The text that a function keeps then starts with a line for each of them it reads',
        'A function graph that the functions call is shared, so nothing is put in it.',
        'a name that none of the functions reads',
        'a size in pixels that a function gives $outputsize, which takes its log2',
        'these may show only as the copy op runs',
    ),
    'bitmap': (
        '(png, jpg, tga, exr, tif, psd...)',
        '(output connector unique_filter_output)',
        '(an existing link to the same file is reused)',
        'copies it into <package>.resources/ (into a temp folder until the package is saved)',
        'Embedding the image in the .sbs is not available through the API.',
        'each side rounded up to a power of 2, 8192 px at most',
        '(default: the file name)',
    ),
    'expose': (
        '(same type as the parameter; enums become ints)',
        "an int's min, max and step are whole numbers; a bool or a string takes none of the three",
        'the input shows up in sbsar_info and can be set with render_sbs(params=...)',
        'Refuses a parameter that already has a function with nodes (replacing it would lose that logic).',
    ),
    'add_input': (
        'ColorRGBA (Designer holds it as a float4)',
        'It starts at zero, false or an empty text unless default is given (a list for a vector or a colour).',
        'Designer changes some ids ("a b" to a_b): the result gives the one to use',
        'A .sbsar leaves the input out until a node feeding an output reads it.',
    ),
    'delete_function': (
        "by its identifier or address, as set_function's function takes it",
        'it is refused, naming each caller',
        "It doesn't see a caller in another package.",
        "it reads the functions on graphs' own parameters from the package's file, as last saved",
        'its view in the editor stays closed',
    ),
    'Frames and comments': (
        "a frame's or comment's top-left corner, as describe_graph lists them",
        'An op names a frame by its exact title, a comment by its exact text',
        'rounded as the listing rounds',
        'no match, or several that differ, refuses the call',
        '"copy 2 of 2 identical"',
        "A frame or comment added in a call can't be named in it",
        "edit_comment's and delete_comment's on a node id",
    ),
    'add_frame': (
        '(40 out, 30 more on top)',
        'position and size set it, over what nodes gave',
        'A size must be at least 1, and Designer keeps whole units of it.',
        'without color, it is (0.1, 0.55, 1, 0.25)',
        'The description is the text shown in the frame.',
        'for a graph not in the editor, the fit takes each node as 96 units square and each comment as its top-left corner',
        "as every comment while Designer's Home screen hides the view",
        'names the 96-unit squares and counts the corners when it took them',
    ),
    'edit_frame': ('the fields given, at least one; nodes refits the frame around them, as add_frame fits it',),
    'add_comment': (
        'which it moves and is deleted with',
        "its left edge on the node's, unless position places it",
        'For a graph not in the editor it goes below a 96-unit node, and a taller one may hide its top.',
    ),
    'edit_comment': ("its text, or its position; a node's comment stays that node's",),
    'delete_frame, delete_comment': ('the one named',),
}
# screenshot_designer's, until 2026-12-29
LEFT_SCREENSHOT = {
    'The graph shown': (
        "a 'window', 'graph', '2d' or 'parameters' shot says which graph is in the editor",
        "says when it shows the graph's outputs as they are now: until an edit, the same shot looks the same",
    ),
    "Designer's window": (
        "transparent so the user doesn't see it, never taking focus, then puts it back as it was, and says so",
        'It is left up if the user switched to Designer during the shot',
    ),
    'What to tell the user': (
        "that a backup of their default 3D state it couldn't put back was removed, or that their 3D view no longer follows",
        'Scene > Reset Scene then loads the default 3D state, not the view they had',
    ),
    'When to shoot again': (
        'a render identical to the one before is said',
        'the change may show nothing: shoot again only if a difference was expected',
        "shoot again with the same set-up, as when the result says the 3D view hadn't settled within 3 s",
        'a 3D shot lacking the mesh or view the call set may be an old frame',
        "a mesh file that didn't import within 30 s is said so: shooting again won't help, and read_designer_log says if",
    ),
    "The view's count": (
        "the result also gives the view's count if below 8 (off screen, as last drawn) and what may hold it there",
        "the Rasterizer's Samples below 8 or its accumulation antialiasing off (Renderer > Edit settings)",
    ),
    'Designer computing': (
        "a '2d', '3d', 'graph' or 'window' shot that finds Designer computing, as after an edit, waits until",
        'then it says Designer was still computing, and the next shot waits for it again',
    ),
    'The set-up': (
        '(stopped partway, the steps it began)',
        'so each call starts from the view the user left',
        "a view that showed a graph's outputs gets the editor's graph's back after each load, on the materials that showed",
        'this selects that graph there, expanding its package, and turns the Properties panel to it',
        "go through Designer's default 3D state file, which the call writes and puts back",
    ),
    'panel': (
        '(no title bar or toolbars)',
        # the one place that explains the value parameters, and the title of the panel with nothing in it
        "'parameters' shows the Properties panel, titled PARAMETERS while nothing is in it",
    ),
    'max_size': ('An image of 1000 x 700 is about 930 tokens.',),
    'graph': (
        "(outputs added to the graph open in the editor don't reach it by themselves)",
        "The channels they don't feed show as a material at rest.",
        "goes in the material's channel named after its usage; with no usage, or one the shader model has no channel for, it",
    ),
    'mesh': (
        "framed as Designer's Frame frames it, unless the view shows it already",
        'as relief, but not under UsdPreviewSurface',
    ),
    'view': ("framed as Designer's Frame frames the mesh",),
    'zoom': (
        "x1.11 closer, or x1.1 away, from view's framing, a new mesh's framing, or else the user's view",
        'it comes closer to what is in the middle',
    ),
    'pan': ('(nearer parts move more)',),
    'tiling, height_scale and shader_model': (
        'a mesh using more than one material is refused',
        "only with the material's Override Material on: one off is turned on for the render, which says so",
    ),
    'height_scale': (
        'Cube and Plane, of few polygons, stay flat at tessellation 1 and show the relief coarsely at 16',
    ),
    'tessellation': (
        # REVIEW.md TST-1564: the section named the path tracer alone
        'refused on a mesh file, and with the GPU path tracer for the memory it takes there: height_scale alone then sets '
        'none, which the result says',
        'It changes nothing with the OpenGL renderer.',
        'says when Designer showed another level than the one set',
    ),
    'environment': ('such as studio_white_soft_light or studio_black_soft_light',),
    'environment_rotation': ('not added to the angle before, unlike orbit',),
    'shader_model': ("the shader model of the mesh's material, as Materials > the material lists it",),
    'aov': (
        "The user's AOV comes back after the render.",
        'Refused under the OpenGL renderer, which lists none.',
    ),
    'as_text': (
        'Takes no set-up option, no crop and no reference',
        'the lines mesh, tiling, environment, environment_rotation, environment_exposure, shader_model, height_scale, '
        'tessellation and aov give each value as that option takes it',
        'a shader model or a height scale on a material whose Override Material is off, which the shot turns on, and a',
        "Where it isn't refused, give height_scale back with tessellation, or the tessellation becomes 16",
        "a map not of Designer's own is said by its URL instead",
        "A field that can't be read says why",
        '(Override Material: Body on, Joints off)',
        'The aov, renderer and Override Material lines are left out where Designer gives none',
        "it saves the session's state to the default 3D state file to read it, then puts the user's file back",
        'A backup an earlier call left is put back, or removed, before the Save, and said first',
    ),
    'reference_path': ('the shot on the left and the picture on the right, each side at most max_size',),
    'reference_region': ('the area that crop shows of the shot, for a close-up of both', REFERENCE_ORIENTATION),
}
# set_function's, until 2026-12-29
LEFT_EXPRESSIONS = {
    'The call': (
        'says how many nodes were built',
        "how a Pixel Processor's colorswitch shows it",
        "A name the function's result doesn't use, or a loop giving only such names, is no mistake: it gets no nodes, and a "
        'warning says which and where',
        'kept in the file as given, its comments too',
    ),
    "The result's type": (
        'one that drives input values must give their type (give it its function before connecting it)',
    ),
    'Input values and images': (
        'an input value read must have a value of its type connected',
        "A parameter's function refuses one with nothing, and a processor's result says it has nothing (a float one reads 0)",
        'the result says so, of each node calling a function graph too',
    ),
    'Where a value is lost': (
        "a loop, a called function graph's too, and an input value are refused on the parameters where they are lost",
    ),
    'A $ parameter': (
        "each but $randomseed is made Absolute, as apply_edits' set makes it",
        'a constant above 13 is refused',
    ),
    'Statements': ('Every name and type is checked before anything is built, and a mistake names its column.',),
    'Loops': (
        'which the next pass and what follows the loop read',
        'A name first bound inside lives for one pass.',
        'Start a float sum at 0.0, as 0 is an int.',
    ),
    'Lists': ('but for an int graph input below 0 in a Pixel Processor',),
    'Values': (
        'numbers, int or float as their use needs (alone, a float); true, false',
        '(a colour is a float4, an enum an int)',
        'each a value connected into it (apply_edits\' connect to input "#name")',
    ),
    'Variables': (
        'a call of a function graph is refused when a variable it reads, directly or through its calls, is refused in the '
        "caller's function or in a function graph's",
        "refused in a Value Processor's or a parameter's function, where it isn't the pixel's",
        "$physicalsize, a float3: the graph's physical size; refused in a function graph",
        "the node's own $pixelratio, 0 stretch, 1 square; in a function graph, the calling node's",
        "are an FX-Map's: only set_fx_map's functions read them",
        '$normalformat, which reads 0 in Designer, is refused',
    ),
    'Constants': (
        'first lines such as k: const = float(0.5) or #x: const = float4(1, 0, 0, 1), one for each name',
        'in place of every read of an input',
    ),
    'Casts and swizzles': ('a cast of one value, or components that add up', '.x, .xy, .zyx, .rgba'),
    'Operators': (
        'unary -',
        'A float times a float vector scales it; in + - /, a float with a float vector acts on each component.',
        'the message naming the cast or swizzle to write',
        '(a negative int number is refused)',
    ),
    'Functions': (
        'log (natural)',
        "in a Pixel Processor's function, varying from pixel to pixel; in an FX-Map's, as the section FX-Map node lists "
        'says',
    ),
    "The package's function graphs": (
        "such as paint(uv, 0.5), their arguments of their inputs' types, in order",
        "A function graph can't call itself, directly or through others.",
    ),
    "The functions of Designer's library": (
        'library("3d_sdf_sphere", 0.3, p_input=float3($pos, 0))',
        "one that can't be written or that a function above has too",
        'a call that leaves out another, gives too many or names none of them is refused with the list',
        'The result names the variables these functions write, which one computed later can read, and those they read, '
        'untested, that nothing in the expression wrote.',
    ),
    'Sampling': (
        "in a Pixel or Value Processor's function, in set_fx_map's, and in the function graphs they call",
        "in set_fx_map's, the FX-Map node's, 0 for inputpattern",
        'gives its grey, the mean of R, G and B, a float',
        "filter='nearest' (the default) or 'bilinear', wrap='repeat' (the default) or 'clamp'",
    ),
    'function': (
        "so it can't be one of the grammar's functions or casts",
        'also taken by its address, which makes none',
        'names what calls it when its inputs or output changed',
        "where its loop's value is lost, or where a graph input has the name of a variable it now writes",
        'If a function graph it replaces fails to take its new inputs',
    ),
    'inputs': ('a new one gets none: to have one with none, make it under another identifier',),
    'changes': (
        'for a function that keeps none, in the one describe_graph writes from its nodes',
        'as the changes before it left the text',
        "Refused too where the text kept compiles to other nodes than the function's",
        "a change by hand can't be told then, and is lost",
        'A change whose new holds its old is made again if sent again.',
    ),
}
# describe_graph's, until 2026-12-29
LEFT_READING = {
    "A node's line": (
        'instance:<graph>, bitmap:<image> or svg:<image>',
        'A graph sharing its name goes by its address if theirs differ, a library one by its definition.',
        "feeds outside: 1590417 blend (frame 'Base colour')",
    ),
    'Frames and comments': (
        'its title, top-left corner, size and colour (r, g, b, a)',
        'Titles and texts are JSON strings.',
        'rounded to whole units',
        "Pins aren't listed.",
    ),
    "The package's function graphs": ("with its inputs and its output's type",),
    "The graph's own parameters": (
        "when a function computes the graph's size, shown as stored, or another of the graph's own parameters, as last saved",
    ),
    'A function': (
        'its node count and output node',
        "after a line giving the compiler's reason: correct it before giving it back",
        # what the section Functions said of the same lines
        'An input or a function graph it names is gone or takes other inputs, or a graph input took a name it binds.',
        'as a save can do, is shown too: given back, it calls what has that name now',
        'when that text compiles back to the same nodes',
        'it builds one get node of each name and leaves out the nodes feeding nothing the output reads',
        "each with its constant and its output's types",
    ),
    'What a function reads': (
        "a line gives the labels and groups of the graph's inputs that the function reads",
        'has a line saying what feeds it, so that one left reading another type, or nothing, shows',
    ),
    'A function on a $ parameter': (
        "each but one on $randomseed says when the parameter isn't Absolute",
        'which changes what a function on $outputsize or $format computes',
    ),
    'An FX-Map': (
        'a child under several inputs named at each',
        'A function no text gives back is {"kept": true}, kept as Designer holds it, and a line before the list says why.',
        'what building a function from its expression changes in its nodes, which set_fx_map does only for a changed',
        'a change of one changes the other',
    ),
    'graph': (
        "'invert.sbs/invert_grayscale'",
        "('instance:bevel')",
        "A graph of the user's with that name comes first.",
    ),
    'node_ids': ('ids that name no node are listed as not found',),
    'include_params': (
        "param <- graph input 'x' or param <- a function",
        "A function with no output node drives nothing and is noted beside the parameter's value.",
        "An FX-Map's inner functions are listed too. A function's nodes always show their constant.",
        'A parameter whose identifier reads as its label has none after it.',
        'show as their count, unless node_ids focuses on the node',
    ),
    'limit': ("limit cuts only the graph's nodes that list_nodes adds after it",),
    'node_id': ("shows a Pixel or Value Processor's own function, or with parameter any parameter's",),
    'function': ("the function graph's inputs come before",),
    'list_nodes': (
        'the nodes of each function its list keeps, or gives as a text to be corrected',
        'shown with no text lists them anyway',
    ),
    'selected': (
        'Then it counts the frames, comments and pins selected too',
        'A graph given must be the one in the editor. Opening another graph in the editor drops the selection.',
    ),
    'frame': (
        'its title exactly, else in any case',
        "A docked node counts by its own centre: the API doesn't say which nodes are docked.",
        "names the frame and the nodes' count",
    ),
    'upstream_of': ('so that limit keeps the nearest', 'how many steps back the walk went'),
    'summary': (
        "each output's identifier, node and usages, and the node feeding it",
        "each frame's node count, as frame lists them, and the nodes in none",
        "the functions of Designer's library that the nodes' functions call",
        "may still be used by a function on the graph's own parameter, whose calls aren't looked at",
        'the nodes feeding nothing, output nodes left out, up to limit',
    ),
    "What doesn't go together": (
        'selected, frame, upstream_of and summary go neither with one another nor with node_ids, node_id, parameter or '
        'function, and summary not with include_params',
        'nor list_nodes with node_ids, which lists only the nodes asked for',
    ),
}
# set_fx_map's, until 2026-12-29
LEFT_FX_MAP_LISTS = {
    'What a call changes': (
        'only what differs from the list is set: its parameters, its functions, its children, and the root',
        'new nodes are laid out in a row for each depth below the root',
        'compiled from its set_function expression, which is kept in the file as set_function keeps it',
        'the same list given again may undo the change of one',
        'A list of new names given to an existing FX-Map rebuilds it: its result keeps none.',
        'deletes the one quadrant there unless it names its id',
    ),
    'What is refused': (
        'an unknown type, parameter or child, or a child naming no node of the list',
        'a cycle, or no root',
        'one reading an input value with nothing or another type connected',
        'where no function is held, or a change set_function would refuse',
    ),
    'The result': (
        'with the comments made by hand in those and on the nodes deleted',
        "A deleted node's functions aren't counted, as a node that stays may share them.",
        'naming the node, the parameter, what is read, what was measured and what to give instead',
        "It gives the lines that changes changed in a function's text.",
    ),
    'Children': (
        "a switch's if_false is drawn while its switch parameter is false",
        'A node under several inputs or parents is drawn under each.',
    ),
    'Parameters': ("by Designer's ids, as constants, a list for a vector",),
    'functions': (
        'may hold loops and lists too',
        'One that lost a call takes the text its line gives instead, which calls what has that name now.',
    ),
    'What a function reads': (
        "as measured on a quadrant's opacity, a switch's switch and an iterate's numberadded",
        '0 at the root; a switch and an iterate add none',
        "An iterate's own function reads the copy of the iterate above it",
        "(0.5, 0.5) at the root and in each copy, a quarter's centre at depth 1",
        "the other variables as a Pixel Processor's function reads them",
        'inputpattern also in a function graph the function calls',
    ),
    "Where a function doesn't vary": (
        'gives each copy its own $number, and each node its own $depth, $depthpow2 and $pos, as measured on every '
        'parameter of the three types, but on two sets of parameters',
        "those four read 0; the other variables weren't measured there",
        # refused there (REVIEW.md SRV-410)
        "On both sets a loop, its own or a called function graph's, or an input value gives no value, and is refused.",
    ),
    'rand(max)': (
        "draws anew in each copy and follows the graph's random seed, with randominherited on, as made. It needs no "
        'randomseed. On the two sets of parameters above it gives 0.',
    ),
    'randomseed': (
        'These were measured wrong. set_fx_map and set_function build such a function and warn',
        'int($number) gives copy 1 the seed 1065353216, the bits of 1.0',
        '+ of two floats',
        '*, / and % of an int',
        'Leave them out, in a condition too, and choose between ints, such as int(13) if $number < 32 else int(7932)',
    ),
    'patternsize and frameoffset': ('the section FX-Maps, Parameters',),
    'patternrotation': ('in turns, clockwise: 0.125 is 45 degrees',),
    'Colour and grey': (
        "(the FX-Map node's colorswitch on), a pattern draws each channel of its opacity times its fourth, its alpha",
        'a stored opacity draws the mean of its first three components, and one from a function its fourth',
    ),
    'blendingmode': (
        "adds each pattern's colour times its alpha (in grey, the value it draws) to what is drawn below it",
        'drew alike in every case measured: in colour, the pattern over what is drawn, by its alpha; in grey, the larger',
    ),
    'hurst': (
        'draws h^d / (1 + h + ... + h^D) of what its opacity gives',
        'the greatest $depth of any quadrant reached from the root, drawn or not',
        "At 0 this doesn't hold: each drew in full.",
    ),
}

LEFT_DESCRIPTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    'apply_edits': LEFT_APPLY_EDITS,
    'screenshot_designer': LEFT_SCREENSHOT,
    'set_function': LEFT_EXPRESSIONS,
    'describe_graph': LEFT_READING,
    'set_fx_map': LEFT_FX_MAP_LISTS,
}
