#!/usr/bin/env python3
"""Pass the complete source to the original generated-module MVS wrapper."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import materialize_managed_complete as packet
import runtime_managed_network_go as original

ENGINE_SHA256 = "b11793220a6a85a564805f543f09e41056c91a01ac4aeaa5e5e8052423749555"


if __name__ == "__main__":
    packet.require(packet.digest(Path(original.__file__)) == ENGINE_SHA256,
                   "original_complete_generated_module_wrapper_changed")
    original.main(packet=packet)
