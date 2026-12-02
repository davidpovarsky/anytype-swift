#!/usr/bin/env python3
"""Pass the complete source to the original generated-module MVS wrapper."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import materialize_managed_complete as packet
import runtime_managed_network_macos_go as original

ENGINE_SHA256 = "102240a497ca0634ea45ad4ff12fac31d3b4c7824dd59915c1c7e22c90ed584b"


if __name__ == "__main__":
    packet.require(packet.digest(Path(original.__file__)) == ENGINE_SHA256,
                   "original_complete_generated_module_wrapper_changed")
    original.main(packet=packet)
