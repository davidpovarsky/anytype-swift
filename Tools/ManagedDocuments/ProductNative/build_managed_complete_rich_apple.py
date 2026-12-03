#!/usr/bin/env python3
"""Select the exact rich source in the original combined iOS producer."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import materialize_managed_complete_rich as packet
import build_managed_network_apple as original

ENGINE_SHA256 = "392f159a931f905cb3721190680149a08fb4e357e03d275172df4f6bb3d56951"


def main():
    packet.require(packet.digest(Path(original.__file__)) == ENGINE_SHA256,
                   "original_complete_parameterized_producer_changed")
    identity = packet.profile
    original.main(packet=packet, source_commit=identity["aggregateGitCommit"],
                  profile_name=identity["selector"],
                  build_root_prefix=identity["buildRootPrefix"],
                  heart_version_prefix=identity["heartVersionPrefix"],
                  any_version_prefix=identity["anyVersionPrefix"],
                  runtime_wrapper="runtime_managed_complete_rich_go.py",
                  extra_tool_files=("materialize_managed_complete.py",
                                    "managed-complete-profile.json",
                                    "runtime_managed_network_go.py",
                                    "materialize_managed_complete_rich.py",
                                    "managed-complete-rich-profile.json"),
                  entrypoint=__file__)


if __name__ == "__main__":
    main()
