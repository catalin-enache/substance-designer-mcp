"""
Asks a fresh Claude a user's question about a material open in a real Designer, and prints what it answered, what it
did, what that cost and what changed in the material. It judges nothing: whoever runs it does.

    mcp_server/venv/bin/python tests/qa_review MATERIAL QUESTION [--then MESSAGE ...] [--times N] [--port PORT]
                                               [--results FOLDER] [--model MODEL] [--budget DOLLARS] [--close]
    mcp_server/venv/bin/python tests/qa_review --build FOLDER [--port PORT]
    mcp_server/venv/bin/python tests/qa_review --close [--port PORT]

`--build` asks nothing: it builds in FOLDER the materials that questions.toml asks about (materials.py).

It runs only when the user asks: each time is a session of `claude -p` on their Claude plan or account.

It runs on macOS only: elsewhere, no Designer is recorded as an agent's, so the one it starts would count as the user's.
It needs `claude` on the PATH and logged in, and the user's Designer closed. It asks in a Designer an agent started, on
the port: it starts one, hidden, if none answers there, keeps it open for the next command, and says so as it ends.
`--close` ends it, and what is unsaved in it is lost. After a question, it leaves a Designer that was refused for its
open packages, which can be another agent's work. If the Designer that was asked in is gone when the session has ended,
nothing is done in one on the port that no agent started: it is the user's.

Each time gets a folder of its own outside the repository, with a plain name, as the fresh Claude sees its path. The
folder holds a copy of the material, with the folders beside it that hold its images (`<name>.resources`) and the
packages it uses (`dependencies`). The copy is opened in Designer. When the session has ended, the packages open there
are closed without saving, and the folder is removed. The material itself is only read.

The fresh Claude works in an empty folder, with none of the user's settings, servers, skills or memory. It has this
repository's server, as the installer registers it, and may call every tool of it but the two that start and end a
Designer. It knows nothing of this project, but `designer_status` tells it that an agent started its Designer, and
names this repository's folder.

What is printed for each time: its answers, the model, its calls in order, the cost, the time, and what `diff_graph`
finds between the copy as it was once opened and as the session left it. `diff_graph` doesn't compare frames, comments
or the graph's attributes. A session that failed is said to have failed, with no final answer: Claude Code's own error, a
server that did not connect, the budget reached, a session that ended before its answer, or a Designer that no longer
answered. The exit code is 0 when each time gave its answers, else 1.

What Claude Code printed of each session, one JSON event a line, stays in the results' folder: 1.jsonl, 2.jsonl and so
on. It can hold the user's e-mail address, which the text printed here leaves out.

When a change was found, the results' folder also keeps the material as the fresh Claude left it, in a folder of the
time's number (1/, 2/), with the two folders beside it, for the judge to open or render. Designer first saves the copy,
and the packages of its folder left open, with the changes that the session never saved. The text says what the file may
lack:
- another package left open, saved elsewhere or never;
- the changes of a session that closed the copy, or saved it under another name;
- what Designer warned about as it saved.
When no change was found, or the copy can't be saved, the text says so, and nothing is kept."""

import os
import sys

# `python tests/qa_review` puts this package's folder first, where its modules' names could shadow others: the folder
# that holds the package instead
sys.path.pop(0)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qa_review.command import main

if __name__ == '__main__':
    main()
