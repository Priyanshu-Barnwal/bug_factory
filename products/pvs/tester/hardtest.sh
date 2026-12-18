#!/bin/bash
# Hard-testing command for a Test-tab batch (products/pvs/tester/hardtest.py). Tester sessions in a hard-testing batch are
# allowed to run exactly this script; the batch's environment comes from BF_TEST_RUN, never from the caller.
HERE="$(cd "$(dirname "$0")/../../.." && pwd)"     # products/pvs/tester/ → the Bug Factory folder
export PYTHONPATH="${PYTHONPATH:-$(dirname "$HERE")}"
exec "$HERE/.venv/bin/python" -m pvs_bug_factory.products.pvs.tester.hardtest "$@"
