def observed_methods(native):
 path=WORK/'native-test.log'
 raw=bytes_checked(path) if path.exists() else b''
 if path.exists():documents['native-test.log']=raw
 value=raw.decode()
 events=re.findall(r"Test Case '-\[(?:\w+\.)?(\w+) (test\w+)\]' (started|passed|failed)",value)
 expected=[(x['class'],x['method']) for x in spec['methodPairs']]
 assert len(expected)==10 and len(set(expected))==10
 assert all((c,m) in expected for c,m,event in events),events
 pairs={event:[(c,m) for c,m,e in events if e==event] for event in ['started','passed','failed']}
 for event,key in [('started','startedMethods'),('passed','passedMethods'),('failed','failedMethods')]:
  assert [m for c,m in pairs[event]]==native[key],(event,native[key],pairs[event])
  assert len(pairs[event])==len(set(pairs[event])),(event,'duplicate case event')
 assert set(pairs['passed']).isdisjoint(pairs['failed'])
 assert set(pairs['passed'])|set(pairs['failed'])<=set(pairs['started'])
 summaries=re.findall(r'Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)',value)
 assert [list(row) for row in summaries]==native['nativeCaseSummaries']
 # Per-class and overall summaries are retained verbatim; none is silently
 # replaced with a ten-method total, or counted as a distinct native method.
 failures=[line for line in value.splitlines() if 'error:' in line or 'XCTAssert' in line or 'threw error' in line]
 exact=(collections.Counter(pairs['started'])==collections.Counter(expected) and
        collections.Counter(pairs['passed'])==collections.Counter(expected) and not pairs['failed'])
 if native['cancellationSignal'] is not None:outcome='CANCELLED_NO_ACCEPTANCE'
 elif not pairs['started'] and native['testExit'] is None:outcome='RESOLVE_ONLY_NO_METHODS'
 elif not pairs['started']:outcome='COMPILE_OR_DISCOVERY_ONLY_NO_METHODS'
 elif pairs['failed']:outcome='METHOD_FAILURES_RETAINED'
 elif exact:outcome='TEN_METHODS_PASSED_PENDING_REMAINING_GUARDS'
 else:outcome='PARTIAL_METHOD_EXECUTION_NO_ACCEPTANCE'
 return {'events':[{'class':c,'method':m,'event':e} for c,m,e in events],
  'counts':{key:len(rows) for key,rows in pairs.items()},'rawCaseSummaries':[list(row) for row in summaries],
  'failureLines':failures,'allTenMethodsPassed':exact,'observedOutcome':outcome,
  'log':record(path) if path.exists() else {'path':str(path),'absent':True}}
