"""Runs inside Designer (run_designer_script), for check_where_a_loop_gives_no_value (functions/loop_parameters.py): the
parameters of the atomic nodes whose function gives an enum, an int to int4 or a bool, printed as one line of JSON,
`PARAMETERS=[...]`: the `$` ones, which every node has, by their id, and the others as `node.id`, such as
blend.blendingmode. Read on a new node of each definition, as some aren't in the definition's own list. The package
holding the nodes is unloaded."""

import json

import sd
from sd.api.apiexception import APIException
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdproperty import SDPropertyCategory
from sd.api.sdtypeenum import SDTypeEnum

ATOMIC = 'sbs::compositing::'
WHOLE = ('bool', 'int', 'int2', 'int3', 'int4')

manager = sd.getContext().getSDApplication().getPackageMgr()
package = manager.newUserPackage()
found: set[str] = set()
try:
    graph = SDSBSCompGraph.sNew(package)
    graph.setIdentifier('mcp_selftest_whole_parameters')
    for definition in graph.getNodeDefinitions():
        name = definition.getId()
        if not name.startswith(ATOMIC):
            continue
        try:
            node = graph.newNode(name)
        except APIException:
            continue  # one made from a resource, or of another graph
        for p in node.getProperties(SDPropertyCategory.Input) if node else []:
            kind = p.getType()
            if p.isConnectable() or kind is None or not (isinstance(kind, SDTypeEnum) or kind.getId() in WHOLE):
                continue
            pid = p.getId()
            found.add(pid if pid.startswith('$') else '%s.%s' % (name.removeprefix(ATOMIC), pid))
finally:
    manager.unloadUserPackage(package)
print('PARAMETERS=' + json.dumps(sorted(found)))
