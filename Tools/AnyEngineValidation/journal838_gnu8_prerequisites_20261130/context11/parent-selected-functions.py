def need(value, message):
    if not value:
        raise RuntimeError(message)

def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()

def close_prerequisites(require_complete=False):
    global PR_CLOSE,CALLER_FAILED
    if PR is None:
        need(not require_complete,'no positive closure without the prerequisite owner')
        return None
    try:
        PR_CLOSE=PR.close()
        need(type(PR_CLOSE) is dict and
             PR_CLOSE['schema']=='pinkha-journal68-sdk838-gnu8-prerequisites-close-v1' and
             PR_CLOSE['closed'] is True and PR_CLOSE['allClosed'] is True and
             PR_CLOSE['closeErrors']==[],
             'explicit positive closure of shared Reader and borrowed SDK iterator')
        if PR_CLOSE['failed']:
            CALLER_FAILED=True
        if require_complete:
            need(not CALLER_FAILED and PR_CLOSE['failed'] is False and
                 PR_CLOSE['completedPairs']==1 and PR_CLOSE['awaitingAfter'] is False and
                 PR_CLOSE['cachePairComplete'] is True and
                 PR_CLOSE['readerDescriptorCustody']['closed'] is True and
                 PR_CLOSE['readerDescriptorCustody']['allClosed'] is True and
                 PR_CLOSE['readerDescriptorCustody']['failed'] is False and
                 PR_CLOSE['sdkIteratorCustody']['allClosed'] is True,
                 'closed successful original cache/current-input pair without uncertainty')
        return copy.deepcopy(PR_CLOSE)
    except BaseException:
        CALLER_FAILED=True
        raise

def failure_retention(error):
    global PHASE,DEADLINE,CALLER_FAILED,PAIR_FINAL_ATTEMPTED
    CALLER_FAILED=True
    failed_phase=PHASE
    prerequisite_exception_custody=copy.deepcopy(
        getattr(error,'journal_prerequisite_custody',None))
    PHASE='failure retention'
    DEADLINE=min(time.monotonic()+60,ABSOLUTE)
    if B is not None:B.DEADLINE=DEADLINE
    pair_error=None
    if PR is not None and BEFORE_PAIR and PR.needs_after and not PAIR_FINAL_ATTEMPTED:
        PAIR_FINAL_ATTEMPTED=True
        try:
            PR.verify_after()
        except BaseException as exc:
            pair_error=(type(exc).__name__+': '+str(exc))[:1024]
    close_error=None
    try:
        close_prerequisites()
    except BaseException as exc:
        close_error=(type(exc).__name__+': '+str(exc))[:1024]
    commands=[{k:r.get(k) for k in ('pid','pgid','exitCode','stopReason','processGroupAbsent',
        'forcedCleanup','signals','cleanupErrors','seconds')} for r in LEDGER[:1]]
    observed={'schema':'pinkha-journal68-terminal-failure-v2','status':'FAIL_UNQUALIFIED',
        'failure':(type(error).__name__+': '+str(error))[:2048],
        'phase':failed_phase[:256],'commands':commands,
        'resourcePeaksObserved':dict(PEAKS),'lastResourceSample':LAST_SAMPLE,
        'completedInputAudits':copy.deepcopy(INPUT_AUDITS),
        'observedUnqualifiedTestCounts':dict(AUDIT.OBSERVED_TEST_COUNTS) if AUDIT else {},
        'primary':PRIMARY,'terminalCandidate':TERMINAL,
        'requiredPairAttempted':PAIR_FINAL_ATTEMPTED,'requiredPairError':pair_error,
        'prerequisites':PR.summary() if PR is not None else None,
        'prerequisiteExceptionCustody':prerequisite_exception_custody,
        'prerequisiteClose':copy.deepcopy(PR_CLOSE),'prerequisiteCloseError':close_error,
        'allLaunchedGroupsPositivelyAbsent':all(r.get('processGroupAbsent') is True for r in LEDGER),
        'createdPaths':CREATED[:2048],'allObservedTestsUnqualified':True,
        'scope':'Failure evidence only; no method/package/native acceptance.',
        'seconds':time.monotonic()-START}
    saved=None;retention_error=None
    if OUTPUT_CREATED:
        try:
            raw=canonical(observed)
            need(len(raw)<=262144,'bounded complete failure-only diagnostics')
            saved=write_new(OUTPUT/'terminal-failure.json',raw,262144,failure=True)
        except BaseException as exc:
            retention_error=(type(exc).__name__+': '+str(exc))[:1024]
    return {'schema':'pinkha-journal68-qualified-controller-stdout-v2',
        'status':'FAIL_UNQUALIFIED','phase':failed_phase,
        'failure':observed['failure'],'terminalFailure':saved,'retentionError':retention_error,
        'requiredPairAttempted':PAIR_FINAL_ATTEMPTED,'requiredPairError':pair_error,
        'allLaunchedGroupsPositivelyAbsent':observed['allLaunchedGroupsPositivelyAbsent'],
        'launchedGroups':len(LEDGER),'primary':PRIMARY,'terminalCandidate':TERMINAL,
        'prerequisiteExceptionCustody':prerequisite_exception_custody,
        'prerequisiteClose':copy.deepcopy(PR_CLOSE),'prerequisiteCloseError':close_error,
        'futureNativeGrant':False}

