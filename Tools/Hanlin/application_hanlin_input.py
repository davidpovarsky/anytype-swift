"""Read the complete original application SDK intake; never create acceptance."""
import os
from pathlib import Path
from prepare_application_sdk import ROOT, DESTINATION, inputs, verified_snapshot, require

def verify(directory):
    directory = Path(directory)
    require(directory == ROOT / DESTINATION and directory.resolve() == directory,
            'Application Hanlin verification requires the owned physical producer checkout')
    names = ('OTZARIA_APPLICATION_SDK_VALIDATOR', 'OTZARIA_APPLICATION_SDK_PROOF',
             'OTZARIA_APPLICATION_SDK_SOURCE')
    require(all(os.environ.get(name) for name in names),
            'All three authenticated original application inputs are required')
    context = inputs(*(Path(os.environ[name]) for name in names))
    return verified_snapshot(ROOT, DESTINATION, context)
