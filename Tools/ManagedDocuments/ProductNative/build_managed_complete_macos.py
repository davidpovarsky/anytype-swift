#!/usr/bin/env python3
"""Select the exact complete source in the original combined macOS producer."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import materialize_managed_complete as packet
import build_managed_network_macos as original

ENGINE_SHA256 = "8cb7a6df60cfa4e2c5c4e4b19bc7d69cd249c867933bdf90c77df233b6e4c9d4"


def main():
    packet.require(packet.digest(Path(original.__file__)) == ENGINE_SHA256,
                   "original_complete_parameterized_producer_changed")
    identity = packet.profile
    original.main(packet=packet, source_commit=identity["aggregateGitCommit"],
                  profile_name=identity["selector"],
                  build_root_prefix=identity["buildRootPrefix"],
                  heart_version_prefix=identity["heartVersionPrefix"],
                  any_version_prefix=identity["anyVersionPrefix"],
                  runtime_wrapper="runtime_managed_complete_macos_go.py",
                  extra_tool_files=("materialize_managed_complete.py",
                                    "managed-complete-profile.json",
                                    "runtime_managed_network_macos_go.py"),
                  entrypoint=__file__)


if __name__ == "__main__":
    main()
