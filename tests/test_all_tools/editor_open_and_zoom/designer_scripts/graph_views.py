"""Runs inside Designer: how many graph views there are, every graph's, and the graph of each, in getGraphViewIDAt's
order (checks.py, the designer facts of the graph views, read in the calls after the one that opened them). It prints
`VIEWS=<count> <the graphs' identifiers>`."""

from typing import cast

import sd
from sd.api.sduimgr import SDUIMgr

# sd's getUIMgr() gives None only without Designer's UI
editor = cast(SDUIMgr, sd.getContext().getSDApplication().getUIMgr())
graphs = [editor.getGraphFromGraphViewID(editor.getGraphViewIDAt(i)) for i in range(editor.getGraphViewIDCount())]
print('VIEWS=%d %s' % (len(graphs), [g.getIdentifier() if g else None for g in graphs]))
