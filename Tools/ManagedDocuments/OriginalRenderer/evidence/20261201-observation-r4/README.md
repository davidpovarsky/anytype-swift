# Awaited native observation: focused Swift gate

Actual Mac Swift package result: PASS, two selected XCTest methods, zero failures.
Source was bb97828fb1cbafee91562cfbb891f0872fc37d55, incorporating upstream
1ceac293e7d31ff7275a869426038bb1bf43978a. The new awaited observation case took
0.082 seconds; the one affected existing stream-observation case took 0.532 seconds.
Swift build reported 10.60 seconds; the complete measured runner phase was
119.213 seconds, with exact resource observations retained.

The new case checks an in-flight native read, an awaited callback, cancellation
drainage, and propagated retirement. The affected compatibility case checks the
existing stream observer's metadata refresh and revoked-access termination.
No unrelated old tests were repeated. There were zero native builds and zero
native runtime invocations; this is component logic evidence, not renderer UI
or native cross-device synchronization acceptance.

| Evidence | SHA-256 |
| --- | --- |
| Closed exact ZIP, 9,383 bytes | 646ec6257be5890217c0d18412346c3acf545256e9d6f7bc9a9840d3f383d4c9 |
| Test/build log | 55e329c746bd703ffbd7cd2e780782d8a50ebec382289d35bf00feb8aef35cf3 |
| Result JSON | 4ce72630c6e382643e286e34841dfcca517128fd9614e0cff01c4fb2c8a82b55 |
| Runner source | 0fa9e2dde0bdb6a833a7c5ead66b840ef5b8db3693246ebd78de042d9fc2d726 |
| Resolved package lock | e8b31fc102e9db604e29d4e3b9cf580d2ce200e2b46a9a4d92f666e73b9b34f7 |

The closed ZIP retains the original input, exact previous source, test log,
result, resolver lock and runner. It was verified at both:

- Google: /mnt/development/projects/evidence/pro02-native-editor-20261201/source-swift-r4-exact-evidence.zip
- Mac: /Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/source-swift-r4-exact-evidence.zip

The adjacent result and input are exact copies of the original receipt bytes.
The retained runner is evidence of the completed invocation, not an instruction
to repeat passed inputs.
