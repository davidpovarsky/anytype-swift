PINKHA-NEXT-COMPLETION-PRO / IDEA09 — הקצאת כניסה ישירה להשוואת שני קישורי מקור קיימים במסמך.
Conversation conv-255b921ab603498188a57fe1ea49dfdb; agent agent-30674a23edc04dc3b3771c6d255c64dd; HB chat-b7578f4c020e43849da5337f9fd906ab.
Root אישר את התחום אחרי בדיקת חמשת הנתיבים; בסיס מוסמך 5a11a929ec4a5e4127b1c4e0872dd16ac315f58c. מקור בלבד 64MiB disk/128MiB RAM; native0.

פער המקור: WorkspaceView e2ce733dabba0b6a38b4ad0b716b1395b4482a09 ו-ComparisonView a93466f11dc7661de7b265ada689ea8bee69ff48 מציעים השוואה דרך model.sources שבסל בלבד. הקורא המקורי readQuestionTopics/readNative כבר מחזיר רשומות קנוניות מלאות של המסמך. התוספת תציג אותן בעקבות Read מפורש, תשמר סדר/כפילויות/מיקום/provenance ומהדורה מקוריים, ותאפשר בחירת שני מופעים לפתיחה במסך ההשוואה המקורי לאחר קריאה חוזרת מלאה. אין איסוף/כתיבה לסל. PinkhaCollectedSource ישמש carrier זמני בלבד, ללא excerpt/שימור טקסט; UUID וזמן יצירת presentation אינם provenance קנוני או אירוע איסוף. המקור והמהדורה ייקראו באמצעות TorahAssociationInspectorSelection/Pane/Repository המקוריים. אין API מהדורות חדש, renderer/provider/schema/store חלופי או שינוי בדיפ/Find/alignment/insert.

התחום המדויק:
NEW Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaDocumentReferenceComparison.swift
NEW Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaDocumentReferenceComparisonTests.swift
NEW Anytype/Sources/Pinkha/Authoring/Research/PinkhaDocumentReferenceComparisonView.swift
Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift
Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift
ועדות ממוקדות בלבד.

בעלות טרייה 17:19–17:23 UTC:
Mac1 261 rows/86 scoped/161 common dirs,0 scoped dirty; SHA bcf9e712d47f708b8a17c2aa7bb1982c778dedcf73d7dc9d1522025b785c073e.
Mac2 281/40/228,0 dirty; SHA fb9085b8a8e32aea57bf54ef781014313a27666a8bf7bd55c1761eb506ba97a4.
GCP 487/4/110,0 dirty; SHA 8be455d0d06144f9a5b96e5cd04e9fe4592f2e797f69e1f9b9747f0479f3982c.
Missing registrations 9/0/261, bare/error/discovery limits נשמרים UNKNOWN; אין קובץ scope פיזי באף שורת שגיאה. אין שינוי לבעלות/מכשירים/lease/מקורות זרים.
Evidence dirs: Mac1 /Users/m1/builds/pinkha-next-255b921a/document-comparison-preclaim/; Mac2 /Users/m1/builds/pinkha-next-research-255b921a/document-comparison-preclaim/; GCP /mnt/development/projects/evidence/pinkha-next-255b921a/document-comparison-preclaim/.
HB1065/474 relevant,0errors SHA38f178396e5c436e97147950ec50fc0eda9a4634e555db3e1f02a5adea88c8c6; canonical inbox46 SHA a5852fb3cc30025205ad078162662456d3a6326a7f2bd0a92d05911b68994cc3.
GitHub98 NEXT refs+5 original comparison refs+2 unrelated open PRs; current five existing original blobs verified at5a11.
All9 map own16:34 + root complete219 reread17:08 (delta364663608f2542b90b4e1ea7a8f95827a9ce87679f14fe8a319cb16918a8621b / base124d3215) preserved; IDEA09 parent+5children reread directly. One child API network_error retained; same child's original full data verified in root hash-bound all219 reread, unchanged. SDK/editor/T5/revisions/naming and original comparison producers remain held. Engine explicitly confirms no overlapping claim.

תכנון בדיקות: full original-record witness/order/duplicate identity/sourceContext and malformed provenance, explicit two-occurrence selection, generation/permission/cancel/stale completion and full reread before Compare/Open. מקור/fixtures יפורסמו לביקורות לפני native. App typecheck/mounted/provider/reader/clipboard/device אינם קבלת Core. כל9 ההורים ו-IDEA09 נשארים פתוחים.
