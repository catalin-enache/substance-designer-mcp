"""Runs inside Designer: graph.compute() of a graph with an output node takes over 0.5 s, however small the graph and
with nothing changed since the last one (checks.py; GUIDE.md, Images). A package of its own, unloaded at the end. It
prints these lines, in this order:
- `SMALL=` twice, each with the seconds of one compute of a 3-node 4x4 graph: as built, then unchanged;
- `SIZE=WxH`, the size in pixels of the levels node's texture after those computes;
- `LARGER=`, the seconds of one more compute, unchanged, once 60 nodes were added and the graph computed once.

What the time is, measured on 2026-12-13, on macOS, with Designer 16.1.0, in a Designer an agent started:
- scratch probes, with Designer hidden: each compute of the 3-node 4x4 graph and of the 63-node one held 3 sleeps. The
  sleeps' length changed with Designer's state, for a cause not found. Each compute took 1.18 to 1.21 s while each
  sleep lasted 0.4 s, and 1.48 to 1.51 s while each lasted 0.5 s. A `sample` of Designer's main thread during computes
  found it in `Alg::Core::Threading::Sleep::msleep`, a timed wait of a QWaitCondition, under `SDSBSCompGraph_compute`,
  in 2105 of 2111 samples;
- other scratch probes: Designer ran its Qt events after each of the sleeps, so a script's 0 ms QTimer fired
  inside the compute. None of these shortened the sleeps: the plugin's tracer off, no undo transaction,
  the graph open in the editor or not, the 3D dock hidden, Designer on screen, no App Nap, events pumped from
  inside the compute;
- two scratch runs of the check: each compute took 0.91 to 0.92 s in one, and 1.47 to 1.53 s in the other."""

import time
from typing import cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdbasetypes import int2
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory, SDPropertyInheritanceMethod
from sd.api.sdtexture import SDTexture
from sd.api.sdvalueint2 import SDValueInt2
from sd.api.sdvaluetexture import SDValueTexture

pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
pkg = pm.newUserPackage()


def chain(g: SDSBSCompGraph) -> SDNode:
    """uniform -> levels -> output; returns the levels node."""
    uniform: SDNode = g.newNode('sbs::compositing::uniform')
    levels: SDNode = g.newNode('sbs::compositing::levels')
    uniform.newPropertyConnectionFromId('unique_filter_output', levels, 'input1')
    levels.newPropertyConnectionFromId('unique_filter_output', g.newNode('sbs::compositing::output'), 'inputNodeOutput')
    return levels


def timed(g: SDSBSCompGraph) -> str:
    """The seconds of one compute of `g`."""
    began = time.perf_counter()
    g.compute()
    return '%.3f' % (time.perf_counter() - began)


try:
    g = SDSBSCompGraph.sNew(pkg)
    g.setIdentifier('mcp_selftest_compute_floor')
    # absolute first: a new graph's size is relative to its parent, which made this one 1024 px (REVIEW.md TST-242)
    size = cast(SDProperty, g.getPropertyFromId('$outputsize', SDPropertyCategory.Input))
    g.setPropertyInheritanceMethod(size, SDPropertyInheritanceMethod.Absolute)
    g.setInputPropertyValueFromId('$outputsize', SDValueInt2.sNew(int2(2, 2)))
    levels = chain(g)
    for _ in range(2):
        print('SMALL=%s' % timed(g))
    texture = cast(
        SDValueTexture,
        levels.getPropertyValue(
            cast(SDProperty, levels.getPropertyFromId('unique_filter_output', SDPropertyCategory.Output))
        ),
    )
    pixels = cast(SDTexture, texture.get()).getSize()
    print('SIZE=%dx%d' % (pixels.x, pixels.y))
    for _ in range(20):
        chain(g)
    g.compute()
    print('LARGER=%s' % timed(g))
finally:
    pm.unloadUserPackage(pkg)
