"""What the FX-Map variables read where fx_maps' check of the variables measures them (checks.py,
check_what_an_fx_maps_variables_read): the expected lines of fx_maps/designer_scripts/fx_map_graphs.py, part
`variables`, each value as the script decodes it from the pixels, with three decimals, in the order of its points."""

from typing import Literal

# where a node read sits (the script's Place), and the kind of what its function shows (the script's Kind)
type Place = Literal['at the root', 'at depth 1', 'at depth 2', "in an Iterate's 4 copies"]
type Kind = Literal['float1', 'float2']
# whose parameter a function is on, the FX-Map variables, and what a function returns, as the script says them (its
# Reader, FxVariable and Verdict)
type Reader = Literal['a Quadrant', 'a Switch', 'an Iterate']
type FxVariable = Literal['$number', '$depth', '$depthpow2', '$pos']
type Verdict = Literal["each copy's own", "each node's own", 'the same value everywhere', 'neither', 'nothing told']
ROOT: Place = 'at the root'
DEPTH_1: Place = 'at depth 1'
DEPTH_2: Place = 'at depth 2'
COPIES: Place = "in an Iterate's 4 copies"
# the nodes whose function reads each variable: a Quadrant's opacity directly; a Switch's switch and an Iterate's
# numberadded through a variable of the function's own, set there and read in the Quadrant below (the script's
# docstring). An Iterate inside an Iterate's copies is measured apart (NESTED)
READERS: tuple[Reader, ...] = ('a Quadrant', 'a Switch', 'an Iterate')
# the points read: the root's one, depth 1's four quarters, five of depth 2's sixteenths, the four copies' strips
QUARTERS = ('(0.250, 0.250)', '(0.750, 0.250)', '(0.250, 0.750)', '(0.750, 0.750)')
SIXTEENTHS = ('(0.125, 0.125)', '(0.375, 0.125)', '(0.625, 0.125)', '(0.125, 0.375)', '(0.875, 0.875)')
READS: dict[FxVariable, dict[Place, tuple[str, ...]]] = {
    '$depth': {ROOT: ('0.000',), DEPTH_1: ('1.000',) * 4, DEPTH_2: ('2.000',) * 5, COPIES: ('0.000',) * 4},
    '$depthpow2': {ROOT: ('1.000',), DEPTH_1: ('0.500',) * 4, DEPTH_2: ('0.250',) * 5, COPIES: ('1.000',) * 4},
    '$number': {
        ROOT: ('0.000',),
        DEPTH_1: ('0.000',) * 4,
        DEPTH_2: ('0.000',) * 5,
        COPIES: ('0.000', '1.000', '2.000', '3.000'),
    },
    '$pos': {ROOT: ('(0.500, 0.500)',), DEPTH_1: QUARTERS, DEPTH_2: SIXTEENTHS, COPIES: ('(0.500, 0.500)',) * 4},
}
# what samplecol and samplelum read at $pos at depth 1, of an input image of pixels ($pos.x, $pos.y, 0, 1): the script's
# `drawing` part, and the functions set_fx_map builds (checks.py)
SAMPLED_AT = {
    'sample': '(0.258, 0.258), (0.758, 0.258), (0.258, 0.758), (0.758, 0.758)',
    'sample_lum': '0.172, 0.339, 0.339, 0.505',
}
# $number below Iterates: an Iterate's own numberadded reads the outer Iterate's copy, and a Quadrant reads the inner
# Iterate's (the outer's would sum to 9). A Quadrant under a Quadrant in an Iterate's copies reads the copy (0 in every
# copy would sum to 4)
NESTED = {
    "$number read in an Iterate's numberadded, int($number) + 1, in an outer Iterate's 4 copies: the copies drawn": '10',
    "$number + 1 read in a Quadrant under an Iterate of 3 copies, itself in an Iterate's 2 copies: the sum": '12.000',
    "$number + 1 read in a Quadrant under a Quadrant in an Iterate's 4 copies: the sum": '10.000',
}


FX_VARIABLES: tuple[FxVariable, ...] = ('$number', '$depth', '$depthpow2', '$pos')
PARAMETERS: dict[Reader, tuple[str, ...]] = {
    'a Quadrant': (
        'opacity',
        'branchoffset',
        'patterntype',
        'frameoffset',
        'patternsize',
        'patternrotation',
        'patternsuppl',
        'blendingmode',
        'randomseed',
        'randominherited',
        'imageindex',
        'imagepremul',
        'imagefiltering',
    ),
    'a Switch': ('switch', 'randomseed', 'randominherited'),
    'an Iterate': ('numberadded', 'randomseed', 'randominherited'),
}


def own(variable: FxVariable) -> Verdict:
    """What a function reading `variable` returns where it gives each its own: each copy's, or each node's."""
    return "each copy's own" if variable == '$number' else "each node's own"


# the parameters whose function gives every copy and every node the same value, whatever FX-Map variable it reads (what
# else reads so: the script's verdict), and not the value a loop of its own computes
SAME_EVERYWHERE: dict[Reader, tuple[str, ...]] = {
    'a Quadrant': ('patterntype', 'blendingmode', 'randominherited', 'imagepremul', 'imagefiltering'),
    'a Switch': ('randominherited',),
    'an Iterate': ('randominherited',),
}
# what each parameter's function returns, choosing between two values by each variable it reads (checks.py,
# check_what_each_parameters_function_returns): each value seen in what the FX-Map draws, against the values held.
# Each copy its own $number, each node its own $depth, $depthpow2 and $pos, but on SAME_EVERYWHERE
RETURNS: dict[Reader, dict[str, dict[FxVariable, Verdict]]] = {
    reader: {
        pid: {v: 'the same value everywhere' if pid in SAME_EVERYWHERE[reader] else own(v) for v in FX_VARIABLES}
        for pid in pids
    }
    for reader, pids in PARAMETERS.items()
}
# what a seed's function drew by $number, on each copy's strip: with seed 0 held, with seed 3 held, then the function
# giving copies 2 and 3 seed 3. Each copy draws its own: the function's strips are those of the seed each copy gets. A
# Quadrant's and a Switch's draw alike. int($number), a seed per copy, is unsettled (designer_helpers/fx_maps.py, What
# each function returns)
SEEDED_LEAF = '0.671 0.215 0.628 0.954; 0.320 0.863 0.276 0.603; 0.671 0.215 0.276 0.603'
SEED_STRIPS: dict[Reader, str] = {
    'a Quadrant': SEEDED_LEAF,
    'a Switch': SEEDED_LEAF,
    'an Iterate': '0.215 0.628 0.954 0.371; 0.186 0.599 0.926 0.342; 0.215 0.628 0.926 0.342',
}
# what blendingmode's function drew by $number, in 3 copies blended (the script's blended)
BLENDED_BY_NUMBER = '0.500'


def variable_lines() -> dict[str, str]:
    """Every line the `variables` part prints, {label: what it must say}."""
    return {
        '%s read in %s %s' % (variable, reader, context): ', '.join(values)
        for variable, by_context in READS.items()
        for context, values in by_context.items()
        for reader in (READERS[:2] if context == COPIES else READERS)
    } | NESTED
