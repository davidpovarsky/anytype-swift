"""Exact two-record Go -x/-json background prelude; no runtime authority."""
import re


def need(value, message):
    if not value:
        raise RuntimeError(message)


def admit_global_build_prelude(event, record_number, completed, work, work_parent):
    """Return immutable next state for the two observed background records.

    The caller binds work_parent to its admitted owned GOTMPDIR, increments
    record_number for every actual JSON Action event, and requires completed==2
    before every nonempty-package event and at end of the complete original log.
    Nonempty package identities remain an independent exact-variant gate.
    """
    need(type(record_number) is int and type(completed) is int and
         completed in (0, 1) and record_number == completed + 1,
         'global build prelude occurs only as the first two JSON events')
    need(type(work_parent) is str and work_parent.startswith('/') and
         len(work_parent) <= 4096 and '\\' not in work_parent and
         '\0' not in work_parent and
         all(p not in ('', '.', '..') for p in work_parent.split('/')[1:]),
         'caller supplies its exact canonical owned work parent')
    need(type(event) is dict and
         set(event) == {'ImportPath', 'Action', 'Output'} and
         event['ImportPath'] == '' and event['Action'] == 'build-output' and
         type(event['Output']) is str,
         'closed genuine background build-output record')
    pattern = re.escape(work_parent) + r'/go-build[0-9]+'
    if completed == 0:
        need(work is None and
             re.fullmatch('WORK=' + pattern + '\n', event['Output']) is not None,
             'one exact fresh owned WORK declaration')
        return 1, event['Output'][5:-1]
    need(type(work) is str and re.fullmatch(pattern, work) is not None and
         event['Output'] == 'mkdir -p $WORK/b001/\n',
         'one exact generated test-directory prelude after WORK')
    return 2, work
