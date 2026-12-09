# Original Object/File retained-delete correction

The original list now binds its delete callback to the immutable rows and consumer context that were actually rendered. A callback from an older list is rejected before an index is interpreted or a destructive confirmation is opened.

## Exact source

Source commit: 9574f9fbc5fe9ed007e4a140ec23f015034a376e  
Tree: a91987e86b3298e1cd87e0cd3fa3e500291be3ea  
Normal parent: f995c51d21af5480783709025d27526b6206184b  
Branch: codex/chatgpt-wave15-next-original-object-file-property-workflow-20261209-r3

The previous R3 source d20ec5 and final f995 remain ancestors. Its independent SOURCE_BLOCKED verdict records a real source finding; it is not erased by this successor.

## Behavior and evidence

ObjectPropertyListView captures one snapshot before constructing Group and ForEach. The displayed rows and the onDelete closure use that same value. ObjectPropertyListViewModel compares its complete options, raw object and Space identifiers, actual SearchKey/presentation and consumer availability before resolving IndexSet. A changed list displays an explicit message and requires a new choice. The original option-specific deletion restriction, permission, uncertainty, confirmation and native archive/unlink paths are preserved.

The synchronous convenience overload remains for immediate original callers and unchanged fixtures. The actual rendered View uses the explicit snapshot overload; it never reconstructs a snapshot inside a retained callback. No producer, service, editor, SDK, DI, target or permission mechanism is replaced.

Seven new real-VM regression methods retain the production callback input before genuine controlled search or presentation changes. They cover reordered rows; replaced rows with the same SearchKey; changed row contents with the same identifiers; a changed query; a new presentation; the exact valid row through confirmation/archive/unlink; and readonly inspection. All 69 earlier method bodies remain byte-exact. There are now 76 authored App methods: 20 search, 34 operation and 22 confirmation.

Four complete forward/inverse chains cover the VM, View, existing operation fixture and append-only register. The other four Swift bodies and all 34 original contracts are unchanged. Full immutable Git readback verified all four changed bodies (250561 bytes), 22 complete canonical trees, their exact four changed leaves and normal parent ancestry. The original 182279-byte register is an exact prefix; this correction adds 2548 bytes.

## Acceptance limits

All 76 App methods, Swift compilation, mounted UI, Hebrew/RTL, devices, storage/reopen and Native acceptance remain NOT_RUN. The source counterexample was not a runtime reproduction. Independent corrective semantic review is separate from the author's source-integrity verification and was pending when these source documents were sealed.

Original optimistic/partial producer outcomes and cross-session recovery remain OPEN. Search, reopening, or this correspondence guard does not establish authoritative persistence or safe mutation retry.

The Root owns integration into the current combined product candidate. It must preserve all newer product bodies and both original exception appendices; this isolated author branch never changes the shared candidate.
