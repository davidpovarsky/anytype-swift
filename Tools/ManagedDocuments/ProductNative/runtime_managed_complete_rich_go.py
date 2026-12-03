#!/usr/bin/env python3
"""Pass the rich source to the original generated-module MVS wrapper."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import materialize_managed_complete_rich as packet
import runtime_managed_network_go as original

ENGINE_SHA256 = "541d3e1b52493f4e4cd5c7d31c6b033ff7055c0e4da3f29c488a15979e670953"


if __name__ == "__main__":
    packet.require(packet.digest(Path(original.__file__)) == ENGINE_SHA256,
                   "original_complete_generated_module_wrapper_changed")
    original.main(packet=packet)
