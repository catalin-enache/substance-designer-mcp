"""What a .sbs file's XML holds, for the modules that read one outside Designer: its graphs and function graphs by their
paths, the types it names by numbers, and the text an element holds."""

import html
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator

# How a .sbs names the type of an input, and of a function graph's output (measured in Designer 16.1.2; the images' in its
# library)
TYPES = {
    '1': 'colour image',
    '2': 'grey image',
    '4': 'bool',
    '16': 'int',
    '32': 'int2',
    '64': 'int3',
    '128': 'int4',
    '256': 'float',
    '512': 'float2',
    '1024': 'float3',
    '2048': 'float4',
    '16384': 'string',
    '65536': 'none',
}


def graphs_in(
    element: ET.Element, groups: tuple[str, ...] = (), tag: str = 'graph'
) -> Iterator[tuple[str, ET.Element]]:
    """(the graph's path through its groups, the graph) for every graph under element, or with `tag` 'function' for
    every function graph."""
    for child in element:
        ident = child.find('identifier')
        name = ident.get('v') if ident is not None else None
        if child.tag == tag:
            if name is not None:
                yield '/'.join((*groups, name)), child
        else:
            yield from graphs_in(child, (*groups, name) if child.tag == 'group' and name else groups, tag)


def text_at(el: ET.Element, path: str) -> str:
    """The v of the element at `path` in `el`, '' for none."""
    found = el.find(path)
    return found.get('v', '') if found is not None else ''


def flat(description: str) -> str:
    """A description of Designer's, its HTML tags taken out, then its entities read as the characters they stand for
    (REVIEW.md HLP-246), on one line."""
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', description))).strip()
