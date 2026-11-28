import os,stat,hashlib,json,base64,time,signal,resource,sys,datetime,re
from pathlib import Path
START=time.monotonic()
P=json.loads(base64.b64decode("eyJtZXRhZGF0YVJvb3QiOiIvdmFyL2xpYi9waW5raGEtdzEtc3RydWN0dXJhbC1jb21wb25lbnQtMjAyNjExMjgtbWV0YWRhdGExIiwib3V0cHV0Um9vdCI6Ii92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1pbnB1dHMyIiwicXVhbGlmaWVkU3Rkb3V0UmF3Ijoie1wiY29tbWFuZHNcIjogW3tcImFic2VuY2VPYnNlcnZlZEF0U2Vjb25kc1wiOiA1LjY1MzE1NDE5MzQyMzY4OCwgXCJhcmd2XCI6IFtcIi91c3IvYmluL3B5dGhvbjNcIiwgXCIvdmFyL2xpYi9waW5raGEtdzEtc3RydWN0dXJhbC1jb21wb25lbnQtMjAyNjExMjgtbWV0YWRhdGExL21vZHVsZV9jYWNoZV9yZWFkb25seS5weVwiLCBcIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1tZXRhZGF0YTFcIl0sIFwiY2xlYW51cEVycm9yc1wiOiBbXSwgXCJjd2RcIjogXCIvdmFyL2xpYi9waW5raGEtdzEtc3RydWN0dXJhbC1jb21wb25lbnQtMjAyNjExMjgtbWV0YWRhdGExL2NhbmRpZGF0ZVwiLCBcImV4aXRDb2RlXCI6IDAsIFwiZm9yY2VkQ2xlYW51cFwiOiBmYWxzZSwgXCJsb2dTSEEyNTZcIjogXCI3YjkyYjRlYjI0ZmM1ZWM3NTYwN2M2ZmUyYjkzY2FlYmNkOGJhOTI1MTM4YzlmZDk0NDBiYmMzN2RmZWMzNDA5XCIsIFwibWF4aW11bUFsbG9jYXRlZEJ5dGVzXCI6IDE1MTI2NTI4LCBcIm1heGltdW1FbnRyaWVzXCI6IDE1NDAsIFwibWF4aW11bVNhbXBsZWRHcm91cFJTU0J5dGVzXCI6IDMwMzA2MzA0LCBcInBnaWRcIjogMTI3MDU3MCwgXCJwaWRcIjogMTI3MDU3MCwgXCJwcm9jZXNzR3JvdXBBYnNlbnRcIjogdHJ1ZSwgXCJzZWNvbmRzXCI6IDUuNjUzMTU2MTEzODEwODM3LCBcInNpZ25hbHNcIjogW10sIFwic3RvcFJlYXNvblwiOiBudWxsLCBcInVucmVhcGVkTGVhZGVyRHVyaW5nR3JvdXBDbGVhbnVwXCI6IHRydWV9XSwgXCJjb250cm9sSW5wdXRBdWRpdFF1YWxpZmllZFwiOiB0cnVlLCBcImNvbnRyb2xsZXJcIjoge1wiYnl0ZXNcIjogNTY5NjQ1LCBcInNoYTI1NlwiOiBcIjMxMmZlZjdiMWU1Nzk1MDU1MGE3OWE0YmNkZmFmMmI2ZjJmMmE4N2UwNTI3NTEyMjg1NDRlYjM0MzUzYTVhZDRcIn0sIFwiZGVwZW5kZW5jeVBhY2thZ2VDb3VudFwiOiAxOTIsIFwiZXJyb3JzXCI6IFtdLCBcImZhaWx1cmVGYWxsYmFja1wiOiBudWxsLCBcIm1vZHVsZVZpZXdSZWNlaXB0XCI6IHtcImJ5dGVzXCI6IDQ5MDYsIFwiZ29FeGVjdXRpb25DbGFpbVwiOiBmYWxzZSwgXCJpZGVudGl0eVwiOiBbMjA0OSwgMjg4NjU1OCwgMzMxNTIsIDAsIDAsIDEsIDQ5MDYsIDE3OTU4ODQ4Mjk5MDIwMjE1MTUsIDE3OTU4ODQ4Mjk5MDI4OTMzMjAsIDE3OTU4ODQ4Mjk5MDI4OTMzMjBdLCBcImlzb2xhdGVkTmFtZXNwYWNlXCI6IHtcImRldmljZVwiOiA0LCBcImlub2RlXCI6IDQwMjY1MzQzNjZ9LCBcIm9yaWdpbmFsTmFtZXNwYWNlXCI6IHtcImRldmljZVwiOiA0LCBcImlub2RlXCI6IDQwMjY1MzE4MzJ9LCBcInBhdGhcIjogXCIvdmFyL2xpYi9waW5raGEtdzEtc3RydWN0dXJhbC1jb21wb25lbnQtMjAyNjExMjgtbWV0YWRhdGExL21vZHVsZS1jYWNoZS12aWV3LXJlY2VpcHQuanNvblwiLCBcInNoYTI1NlwiOiBcIjg4MTI5Zjk4ZDMwMjljOWM4NDYwMjY3NmJmNGM1YWU1MTg0M2Y0NGY4YTgwMjRhOGUyOGUwYmY2OTc1N2I2NzFcIiwgXCJzb3VyY2VWaWV3SWRlbnRpdHlcIjogWzIwNDksIDUyOTIzMSwgMTY4NzcsIDAsIDBdLCBcInZlcmlmaWVkTW91bnRcIjoge1wiZmlsZVN5c3RlbVR5cGVcIjogXCJleHQ0XCIsIFwibWFqb3JNaW5vclwiOiBcIjg6MVwiLCBcIm1vdW50SURcIjogMzQyNywgXCJtb3VudFBvaW50XCI6IFwiL3Zhci9saWIvcGlua2hhLXcxLXN0cnVjdHVyYWwtY29tcG9uZW50LTIwMjYxMTI4LW1ldGFkYXRhMS9tb2R1bGUtY2FjaGUtdmlld1wiLCBcIm1vdW50U291cmNlXCI6IFwiL2Rldi9zZGExXCIsIFwib3B0aW9uYWxGaWVsZHNcIjogW10sIFwib3B0aW9uc1wiOiBbXCJub2F0aW1lXCIsIFwibm9kZXZcIiwgXCJub2V4ZWNcIiwgXCJub3N1aWRcIiwgXCJyb1wiXSwgXCJwYXJlbnRJRFwiOiAzODksIFwicmF3XCI6IFwiMzQyNyAzODkgODoxIC9yb290L2dvL3BrZy9tb2QgL3Zhci9saWIvcGlua2hhLXcxLXN0cnVjdHVyYWwtY29tcG9uZW50LTIwMjYxMTI4LW1ldGFkYXRhMS9tb2R1bGUtY2FjaGUtdmlldyBybyxub3N1aWQsbm9kZXYsbm9leGVjLG5vYXRpbWUgLSBleHQ0IC9kZXYvc2RhMSBydyxkaXNjYXJkLGVycm9ycz1yZW1vdW50LXJvLGNvbW1pdD0zMFwiLCBcInJvb3RcIjogXCIvcm9vdC9nby9wa2cvbW9kXCIsIFwic3VwZXJPcHRpb25zXCI6IFtcImNvbW1pdD0zMFwiLCBcImRpc2NhcmRcIiwgXCJlcnJvcnM9cmVtb3VudC1yb1wiLCBcInJ3XCJdfX0sIFwibmFtZXNwYWNlQWZ0ZXJGaW5hbFJlY2VpcHRzXCI6IHtcImFsbG9jYXRlZEJ5dGVzXCI6IDE1MTY3NDg4LCBcImVudHJpZXNcIjogMTU0NCwgXCJpbmNsdWRlc0ZpbmFsUmVjZWlwdHNcIjogdHJ1ZX0sIFwibmFtZXNwYWNlQ3JlYXRlZFwiOiB0cnVlLCBcIm9yaWdpbmFsSW5wdXRBdWRpdFF1YWxpZmllZFwiOiB0cnVlLCBcIm91dHB1dFwiOiBcIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1tZXRhZGF0YTFcIiwgXCJwcmltYXJ5XCI6IHtcImFsbG9jYXRpb25DaGFyZ2VkQnl0ZXNcIjogMjA0ODAsIFwiYnl0ZXNcIjogMTgxMzEsIFwiY3VtdWxhdGl2ZUZpbmFsUmVjZWlwdENoYXJnZVwiOiAyMDQ4MCwgXCJwYXRoXCI6IFwiL3Zhci9saWIvcGlua2hhLXcxLXN0cnVjdHVyYWwtY29tcG9uZW50LTIwMjYxMTI4LW1ldGFkYXRhMS9yZXN1bHQuanNvblwiLCBcInJlc2VydmVkRGlyZWN0b3J5QW5kTWV0YWRhdGFCeXRlc1wiOiA2NTUzNiwgXCJzaGEyNTZcIjogXCI0M2UxNDJjZjM2ZDRiZWM2YjY5ODA3ZjQwOWYzZmMyZDhmMDA4N2Y0NzFiMzA1OTY0ZDJlNGRkMjY3Zjc4NzExXCJ9LCBcInJhd0xvZ1NIQTI1NlwiOiBcIjdiOTJiNGViMjRmYzVlYzc1NjA3YzZmZTJiOTNjYWViY2Q4YmE5MjUxMzhjOWZkOTQ0MGJiYzM3ZGZlYzM0MDlcIiwgXCJyZWFkb25seU1vZHVsZVZpZXdRdWFsaWZpZWRcIjogdHJ1ZSwgXCJyZXNvdXJjZXNBZnRlckZpbmFsUmVjZWlwdHNcIjoge1wiTWVtQXZhaWxhYmxlQnl0ZXNcIjogMzU3MjA2ODM1MiwgXCJkZXZlbG9wbWVudEZyZWVCeXRlc1wiOiA5MDY1NTk0ODgsIFwicm9vdEZyZWVCeXRlc1wiOiAxMTg0NDkzNTY4fSwgXCJzZWNvbmRzXCI6IDEyLjczNTQzMDUyNzQ3ODQ1NiwgXCJzb3VyY2VQYWNrZXRTSEEyNTZcIjogXCIxYmNhMDcwNzBmM2ViNzY1NmRiODFmMGVjOTkxOTk0NTBhMTkyZjg0YzBhMWU5MjQzZjUxM2RlOTIxOTc1OTVhXCIsIFwic3RhZ2VkSW5wdXRBdWRpdFF1YWxpZmllZFwiOiB0cnVlLCBcInN0YXRpc3RpY3NcIjoge1wibWF4aW11bUFsbG9jYXRlZEJ5dGVzXCI6IDE1MTY3NDg4LCBcIm1heGltdW1FbnRyaWVzXCI6IDE1NDQsIFwibWF4aW11bVNhbXBsZWRHcm91cFJTU0J5dGVzXCI6IDMwMzA2MzA0fSwgXCJzdGF0dXNcIjogXCJQQVNTX0dPX0RFUEVOREVOQ1lfTUVUQURBVEFfT05MWVwiLCBcInRlcm1pbmFsQ2FuZGlkYXRlXCI6IHtcImFsbG9jYXRpb25DaGFyZ2VkQnl0ZXNcIjogNDA5NiwgXCJieXRlc1wiOiAxMDU0LCBcImN1bXVsYXRpdmVGaW5hbFJlY2VpcHRDaGFyZ2VcIjogMjQ1NzYsIFwicGF0aFwiOiBcIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1tZXRhZGF0YTEvdGVybWluYWwtY2FuZGlkYXRlLmpzb25cIiwgXCJyZXNlcnZlZERpcmVjdG9yeUFuZE1ldGFkYXRhQnl0ZXNcIjogNjU1MzYsIFwic2hhMjU2XCI6IFwiOGEzYjgzMzZjNTc3NzczNTAyOWI1M2YxMGQ3M2MxMGNmYTZjOGYzMDg5MTM0ODU0OGRlMzdhYjE3MTFkMGVhM1wifSwgXCJ0ZXJtaW5hbFJlY2VpcHRRdWFsaWZpZWRcIjogdHJ1ZSwgXCJ0ZXN0TWV0aG9kc0V4ZWN1dGVkXCI6IDB9IiwicXVhbGlmaWVkU3Rkb3V0U0hBMjU2IjoiODA4MTA1ZTMwNmExMTNhMDA3MTY2M2Y2ODlhNjJkYTY5YWViNzgzMTAxN2MxODM1YzI2MjE0YjU4ZDcxNzJlMSIsInF1YWxpZmllZFN0ZG91dEJ5dGVzIjozNTc3LCJqb2JJZCI6ImpvYl9kYmRlZmUxZWE1MDEiLCJyYXdMb2dCeXRlcyI6NDY4MTM1LCJyYXdMb2dTSEEyNTYiOiI3YjkyYjRlYjI0ZmM1ZWM3NTYwN2M2ZmUyYjkzY2FlYmNkOGJhOTI1MTM4YzlmZDk0NDBiYmMzN2RmZWMzNDA5IiwicGFja2V0Qnl0ZXMiOjQwNDY0MSwicGFja2V0U0hBMjU2IjoiMWJjYTA3MDcwZjNlYjc2NTZkYjgxZjBlYzk5MTk5NDUwYTE5MmY4NGMwYTFlOTI0M2Y1MTNkZTkyMTk3NTk1YSIsImZpeGVkUGFja2FnZSI6ImdpdGh1Yi5jb20vYW55cHJvdG8vYW55LXN5bmMtc2RrL2ludGVybmFsL3N0cnVjdHVyYWwiLCJzZWxlY3RlZCI6WyJUZXN0TmF0aXZlRW52ZWxvcGVBbmRCaXJ0aFZlY3RvciIsIlRlc3RBdG9taWNHdWFyZEZhaWx1cmVQdWJsaXNoZXNOb1BhcnRpYWxFZmZlY3QiLCJUZXN0Q29uY3VycmVudEVkaXRWZXRvSXNEZWxpdmVyeUludmFyaWFudCIsIlRlc3RDb25jdXJyZW50U3RydWN0dXJhbENvbmZsaWN0QW5kRGlzam9pbnRDb21tdXRlIiwiVGVzdFJlamVjdGVkQmlydGhDYW5ub3RCZUVkaXRlZCIsIlRlc3RJbnZlcnNlUmVkb0tlZXBzTWFya2VyQW5kVXNlc0ZyZXNoTmF0aXZlSURzIiwiVGVzdEludmVyc2VQcmVzZXJ2ZXNVbnJlbGF0ZWRGaWVsZEFuZFJlZnVzZXNDaGFuZ2VkRmllbGQiLCJUZXN0UGVybWFuZW50RGVsZXRlQ29uY3VycmVudEFuZENhdXNhbFJ1bGVzIiwiVGVzdExlZ2FjeUVwb2NoQ29uZmxpY3RzTmV2ZXJNdXRhdGVQcm9qZWN0aW9uIiwiVGVzdE1pc3NpbmdBbmNlc3RyeVBlbmRpbmdBbmRQYXJlbnRSZWNvdmVyeSIsIlRlc3RJbW11dGFibGVDSURBbmRQZWVyTG9jYWxWZXJzaW9uSW5kZXBlbmRlbmNlIiwiVGVzdEZvcmVpZ25NYXJrZXJBbmRJbmNvbXBsZXRlTW92ZVJlZnVzZSIsIlRlc3RCb3VuZHNBbmRDaGVja3BvaW50UmVmdXNlV2l0aG91dFRydW5jYXRpb24iLCJUZXN0Q2Fub25pY2FsUGF5bG9hZEFuZE93bmVkSW52ZXJzZUJ5dGVzIiwiVGVzdEN5Y2xlQW5kQ2F1c2FsV3JpdGVyV2l0bmVzc1JlZnVzZSJdLCJnb1Jvb3QiOiIvbW50L2RldmVsb3BtZW50L3Rvb2xjaGFpbnMvZ28xLjI3LjQvZ28iLCJtb2R1bGVDYWNoZSI6Ii9yb290L2dvL3BrZy9tb2QiLCJsaW1pdHMiOnsibWFpblNlY29uZHMiOjYwLCJmaW5hbFNlY29uZHMiOjIwLCJhYnNvbHV0ZVNlY29uZHMiOjk1LCJtYXhpbXVtSW5wdXRzIjo0MDk2LCJtYXhpbXVtSW5wdXRCeXRlcyI6MjY4NDM1NDU2LCJtYXhpbXVtRmlsZUJ5dGVzIjo2NzEwODg2NCwib3V0cHV0Q2FwIjo4Mzg4NjA4LCJyb290SW5pdGlhbCI6MTA4MjEzMDQzMiwicm9vdFJlc2VydmUiOjEwNzM3NDE4MjQsIm1lbW9yeVJlc2VydmUiOjUzNjg3MDkxMn0sInRvb2xEaXJlY3RvcnlPYnNlcnZhdGlvbiI6eyJsYWJlbCI6ImFjdHVhbC10b29sLWludmVudG9yeSIsImdpdEJsb2JTSEEiOiJjM2YxMjkyYTgxYzU2OTFkNzdjODA1NWVkNGEzNDJlMjk3Yjk5YjBhIiwiYnl0ZXMiOjMxMTYsInNoYTI1NiI6IjNhMzNhNjlmNDExMGU5ZDMyZmI3YzFhODgyMTk3NTZiMDc1MWViOTcxMjdhZGZmNWI2YTE1ZDc2NzkxZGUyMzMiLCJyYXciOiJ7XCJjaGlsZHJlblwiOiAwLCBcImRpcmVjdG9yeUlkZW50aXR5RXhhY3RcIjogW1wiMjA2NFwiLCBcIjQ3MTg3MTZcIiwgXCIxNzkxN1wiLCBcIjEwMDFcIiwgXCIxMDAyXCIsIFwiMlwiLCBcIjQwOTZcIiwgXCIxNzk1ODE3ODMzNTUxMzkwMzkzXCIsIFwiMTc5MzY1MTc4MDAwMDAwMDAwMFwiLCBcIjE3OTUzOTA5MDkyMTg3MzYzOTlcIl0sIFwicGF0aFwiOiBcIi9tbnQvZGV2ZWxvcG1lbnQvdG9vbGNoYWlucy9nbzEuMjcuNC9nby9wa2cvdG9vbC9saW51eF9hcm02NFwiLCBcInByaW9ySW5wdXRzTmFtZXNwYWNlUHJlc2VudFwiOiBmYWxzZSwgXCJzZWNvbmRzXCI6IDAuMTMwNzExNDM3MjAyOTkwMDYsIFwic3RhdHVzXCI6IFwiUEFTU19FWEFDVF9MT0NBTF9UT09MX0RJUkVDVE9SWV9SRUFEX09OTFlcIiwgXCJ0b29sc1wiOiBbe1wiYnl0ZXNcIjogNTMwMjc1OSwgXCJpZGVudGl0eUV4YWN0XCI6IFtcIjIwNjRcIiwgXCI0NzE4NzE3XCIsIFwiMzMyNjFcIiwgXCIxMDAxXCIsIFwiMTAwMlwiLCBcIjFcIiwgXCI1MzAyNzU5XCIsIFwiMTc5NTgyNTQyNDkwMDM5NjUxNVwiLCBcIjE3OTM2NTE3ODAwMDAwMDAwMDBcIiwgXCIxNzk1MzkwOTA0OTMxNzEwOTYwXCJdLCBcIm5hbWVcIjogXCJhc21cIiwgXCJwYXRoXCI6IFwiL21udC9kZXZlbG9wbWVudC90b29sY2hhaW5zL2dvMS4yNy40L2dvL3BrZy90b29sL2xpbnV4X2FybTY0L2FzbVwiLCBcInNoYTI1NlwiOiBcIjZmMWM1YzZmY2JlNTY4MWYyM2I5Yjk3MTAzMGZhNzY2NzcyMWIzOTcyM2E0NGM3Y2M2MjQ2MmZmMTY3OGY2MjlcIn0sIHtcImJ5dGVzXCI6IDQyMTkxMjcsIFwiaWRlbnRpdHlFeGFjdFwiOiBbXCIyMDY0XCIsIFwiNDcxODcxOFwiLCBcIjMzMjYxXCIsIFwiMTAwMVwiLCBcIjEwMDJcIiwgXCIxXCIsIFwiNDIxOTEyN1wiLCBcIjE3OTU4MjU0MjU0MTYzOTk1MDVcIiwgXCIxNzkzNjUxNzgwMDAwMDAwMDAwXCIsIFwiMTc5NTM5MDkwNDk1NDcxMTA5N1wiXSwgXCJuYW1lXCI6IFwiY2dvXCIsIFwicGF0aFwiOiBcIi9tbnQvZGV2ZWxvcG1lbnQvdG9vbGNoYWlucy9nbzEuMjcuNC9nby9wa2cvdG9vbC9saW51eF9hcm02NC9jZ29cIiwgXCJzaGEyNTZcIjogXCJiMTJmZjllM2I0M2VlZjYwZjUzNTdhZDRjMTViYjdhY2JiOWFkYjBiMWI1MjNjYzQyY2VmNjQ3YWYxYmNlMDU3XCJ9LCB7XCJieXRlc1wiOiAyNjYwNjQzMCwgXCJpZGVudGl0eUV4YWN0XCI6IFtcIjIwNjRcIiwgXCI0NzE4NzE5XCIsIFwiMzMyNjFcIiwgXCIxMDAxXCIsIFwiMTAwMlwiLCBcIjFcIiwgXCIyNjYwNjQzMFwiLCBcIjE3OTU4MjU0MjQ4NjIzOTYyOTVcIiwgXCIxNzkzNjUxNzgwMDAwMDAwMDAwXCIsIFwiMTc5NTM5MDkwNTA2OTcxMTc3OVwiXSwgXCJuYW1lXCI6IFwiY29tcGlsZVwiLCBcInBhdGhcIjogXCIvbW50L2RldmVsb3BtZW50L3Rvb2xjaGFpbnMvZ28xLjI3LjQvZ28vcGtnL3Rvb2wvbGludXhfYXJtNjQvY29tcGlsZVwiLCBcInNoYTI1NlwiOiBcIjQwNzBlMGU3NDNiYTIzNjcyMjE5YTM2ODdhMWY5YmZiNDg5ZmE1Yzk1YmZiNjU4NGI0ZjMzOTMyMzM5ZjkyZWZcIn0sIHtcImJ5dGVzXCI6IDU1NjQyMjksIFwiaWRlbnRpdHlFeGFjdFwiOiBbXCIyMDY0XCIsIFwiNDcxODcyMFwiLCBcIjMzMjYxXCIsIFwiMTAwMVwiLCBcIjEwMDJcIiwgXCIxXCIsIFwiNTU2NDIyOVwiLCBcIjE3OTM2NTE3ODAwMDAwMDAwMDBcIiwgXCIxNzkzNjUxNzgwMDAwMDAwMDAwXCIsIFwiMTc5NTM5MDkwNTA5ODcxMTk1MVwiXSwgXCJuYW1lXCI6IFwiY292ZXJcIiwgXCJwYXRoXCI6IFwiL21udC9kZXZlbG9wbWVudC90b29sY2hhaW5zL2dvMS4yNy40L2dvL3BrZy90b29sL2xpbnV4X2FybTY0L2NvdmVyXCIsIFwic2hhMjU2XCI6IFwiOGNhMzBlNGRkNWQyYjIwZWE3NDJjZTAxZmMxMWY5NjQ1NDNjNjkxN2E5MjU1YTE1NWVhZDIwYTdhM2YzMDUwOFwifSwge1wiYnl0ZXNcIjogODk2NDQxNSwgXCJpZGVudGl0eUV4YWN0XCI6IFtcIjIwNjRcIiwgXCI0NzE4NzIxXCIsIFwiMzMyNjFcIiwgXCIxMDAxXCIsIFwiMTAwMlwiLCBcIjFcIiwgXCI4OTY0NDE1XCIsIFwiMTc5MzY1MTc4MDAwMDAwMDAwMFwiLCBcIjE3OTM2NTE3ODAwMDAwMDAwMDBcIiwgXCIxNzk1MzkwOTA1MTQ0NzEyMjI0XCJdLCBcIm5hbWVcIjogXCJmaXhcIiwgXCJwYXRoXCI6IFwiL21udC9kZXZlbG9wbWVudC90b29sY2hhaW5zL2dvMS4yNy40L2dvL3BrZy90b29sL2xpbnV4X2FybTY0L2ZpeFwiLCBcInNoYTI1NlwiOiBcIjVhMzFjOGY1ZTVjYjk5OGNlYWVlZTZjZDY4ZGRkZTc2ZjUyZmVhZWRjYjJiYjFjOWM2NTZhNTQxNGNjMzVmZTlcIn0sIHtcImJ5dGVzXCI6IDY4NTI4MDksIFwiaWRlbnRpdHlFeGFjdFwiOiBbXCIyMDY0XCIsIFwiNDcxODcyMlwiLCBcIjMzMjYxXCIsIFwiMTAwMVwiLCBcIjEwMDJcIiwgXCIxXCIsIFwiNjg1MjgwOVwiLCBcIjE3OTU4MjU0MjY3NTg0MDcyODBcIiwgXCIxNzkzNjUxNzgwMDAwMDAwMDAwXCIsIFwiMTc5NTM5MDkwNTE3OTcxMjQzMlwiXSwgXCJuYW1lXCI6IFwibGlua1wiLCBcInBhdGhcIjogXCIvbW50L2RldmVsb3BtZW50L3Rvb2xjaGFpbnMvZ28xLjI3LjQvZ28vcGtnL3Rvb2wvbGludXhfYXJtNjQvbGlua1wiLCBcInNoYTI1NlwiOiBcImMxMTliNjgyYTRjMWJhMTA3Mjc5ZmUzZWMwZjAzMTc1MThlNWQyMTkwMGYxZjc1OTQxNTI4YjY1YjhkNDc1OTBcIn0sIHtcImJ5dGVzXCI6IDIzMjQyNDgsIFwiaWRlbnRpdHlFeGFjdFwiOiBbXCIyMDY0XCIsIFwiNDcxODcyM1wiLCBcIjMzMjYxXCIsIFwiMTAwMVwiLCBcIjEwMDJcIiwgXCIxXCIsIFwiMjMyNDI0OFwiLCBcIjE3OTM2NTE3ODAwMDAwMDAwMDBcIiwgXCIxNzkzNjUxNzgwMDAwMDAwMDAwXCIsIFwiMTc5NTM5MDkwNTE5MTcxMjUwM1wiXSwgXCJuYW1lXCI6IFwicHJlcHJvZmlsZVwiLCBcInBhdGhcIjogXCIvbW50L2RldmVsb3BtZW50L3Rvb2xjaGFpbnMvZ28xLjI3LjQvZ28vcGtnL3Rvb2wvbGludXhfYXJtNjQvcHJlcHJvZmlsZVwiLCBcInNoYTI1NlwiOiBcIjdjYzllOGFlZDNlY2YwZjExM2JlOGVkODBjYjEyNDAyODU1NTJhZTczMjU2NzlhNjEzMTIxOTFlYzEwZTRkMGJcIn0sIHtcImJ5dGVzXCI6IDg2MzQzMTIsIFwiaWRlbnRpdHlFeGFjdFwiOiBbXCIyMDY0XCIsIFwiNDcxODcyNFwiLCBcIjMzMjYxXCIsIFwiMTAwMVwiLCBcIjEwMDJcIiwgXCIxXCIsIFwiODYzNDMxMlwiLCBcIjE3OTU4ODUyMDQ5MTkxOTg2NDhcIiwgXCIxNzkzNjUxNzgwMDAwMDAwMDAwXCIsIFwiMTc5NTM5MDkwNTIzNTcxMjc2NFwiXSwgXCJuYW1lXCI6IFwidmV0XCIsIFwicGF0aFwiOiBcIi9tbnQvZGV2ZWxvcG1lbnQvdG9vbGNoYWlucy9nbzEuMjcuNC9nby9wa2cvdG9vbC9saW51eF9hcm02NC92ZXRcIiwgXCJzaGEyNTZcIjogXCI2NDExN2EzNDJiYjNmZDYyZjcxNmVkNzBhNDRhYmFlY2NmMTA3YzI5OTJlZTMyODUwMGFmYmY1NDUwMTFkMzkyXCJ9XSwgXCJ3cml0ZXNcIjogMH0ifSwicHJpb3JDbG9zdXJlRmFpbHVyZSI6eyJsYWJlbCI6ImZhaWxlZC1hZG1pc3Npb24iLCJnaXRCbG9iU0hBIjoiNTdmMzg5ODQyYzg2ZTM3NGNjZTU4M2FiZWRhZjhhMTAxN2M4ODE5ZSIsImJ5dGVzIjozOTUsInNoYTI1NiI6IjI4NTY5MzJiMTQ4YTVlMWM4N2ZhNDc1Zjg3ZjBhMTNkZTEzNDY2NGRhNjIzZjY4M2MwMzEzNGJjYjFmNzg1OWYiLCJyYXciOiJ7XCJjaGlsZHJlblwiOiAwLCBcImVycm9yc1wiOiBbe1wibWVzc2FnZVwiOiBcIltFcnJubyAyXSBObyBzdWNoIGZpbGUgb3IgZGlyZWN0b3J5OiAnL21udC9kZXZlbG9wbWVudC90b29sY2hhaW5zL2dvMS4yNy40L2dvL3BrZy90b29sL2xpbnV4X2FybTY0L3BhY2snXCIsIFwicGhhc2VcIjogXCJtYWluXCIsIFwidHlwZVwiOiBcIkZpbGVOb3RGb3VuZEVycm9yXCJ9XSwgXCJuYXRpdmVJbnZvY2F0aW9uc1wiOiAwLCBcIm91dHB1dFwiOiBcIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1pbnB1dHMxXCIsIFwic3RhdHVzXCI6IFwiRkFJTF9TVFJVQ1RVUkFMX0FDVFVBTF9JTlBVVF9DTE9TVVJFXCIsIFwidGVybWluYWxSZWNlaXB0UXVhbGlmaWVkXCI6IGZhbHNlLCBcInRlc3RJbnZvY2F0aW9uc1wiOiAwfSIsImpvYiI6ImpvYl82NjJmOTQ3NmZhN2MiLCJzb3VyY2VHaXRCbG9iIjoiNTEwOTY3MzUwNDM4NWY4OGQ1ZmE5OGQ0NzdiNmQzNTJkNWNmZTVkNiJ9fQo=",validate=True))
META=Path(P["metadataRoot"]);OUT=Path(P["outputRoot"]);GOROOT=Path(P["goRoot"]);MODULE=Path(P["moduleCache"])
L=P["limits"];DEADLINE=START+L["mainSeconds"]
resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_AS,(268435456,268435456))
resource.setrlimit(resource.RLIMIT_CPU,(75,90));resource.setrlimit(resource.RLIMIT_FSIZE,(8388608,8388608))
os.umask(0o077)
def need(value,message):
 if not value:raise RuntimeError(message)
def guard():need(time.monotonic()<DEADLINE,"bounded source closure deadline")
def interrupted(number,_frame):raise RuntimeError("source closure interrupted "+str(number))
signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted)
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def owner(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]
def read(path,size=None,sha=None,body=False):
 guard();path=Path(path)
 need(path.is_absolute() and path.resolve(strict=True)==path,"physical canonical source")
 f=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  s=os.fstat(f);need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=L["maximumFileBytes"],"finite single-link source")
  need(size is None or s.st_size==size,"fixed input size")
  h=hashlib.sha256();chunks=[];n=0
  while n<=s.st_size:
   guard();b=os.read(f,min(65536,s.st_size+1-n))
   if not b:break
   h.update(b);n+=len(b)
   if body:chunks.append(b)
  need(n==s.st_size and (sha is None or h.hexdigest()==sha),"whole input bytes/hash")
  need(ident(s)==ident(os.fstat(f))==ident(path.lstat()),"stable noatime source read")
  return {"path":str(path),"bytes":n,"sha256":h.hexdigest(),"identity":ident(s)},b"".join(chunks) if body else None
 finally:os.close(f)
def resources(initial=False):
 guard()
 v=os.statvfs("/var/lib");free=v.f_bavail*v.f_frsize
 need(free>=(L["rootInitial"] if initial else L["rootReserve"]),"ROOT data-only source-closure reserve")
 f=os.open("/proc/meminfo",os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:raw=os.read(f,65537)
 finally:os.close(f)
 need(len(raw)<=65536,"bounded memory metadata")
 mem=int(next(x.split()[1] for x in raw.splitlines() if x.startswith(b"MemAvailable:")))*1024
 need(mem>=L["memoryReserve"],"data-only memory reserve")
 v=os.statvfs("/mnt/development")
 return {"rootFreeBytes":free,"developmentFreeBytesObserved":v.f_bavail*v.f_frsize,"MemAvailableBytes":mem}
def pin_dir(path):
 guard();p=Path(path);need(p.resolve(strict=True)==p,"physical pinned directory")
 f=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  s=os.fstat(f);need(stat.S_ISDIR(s.st_mode) and ident(s)==ident(p.lstat()),"directory descriptor identity")
  return {"path":str(p),"identity":owner(s),"metadata":ident(s)}
 finally:os.close(f)
def physical(path):
 p=Path(path);view=META/"module-cache-view"
 if p.is_relative_to(view):p=MODULE/p.relative_to(view)
 need(any(p.is_relative_to(root) for root in (GOROOT,MODULE,META/"candidate",META/"cache")),"closed source category")
 need(p.is_absolute() and p.resolve(strict=True)==p,"physical metadata source path")
 return p
sources={};joins={};inputs=[];pins=[];sdk_specs=[];OUT_ID=None;artifacts={}
def add(path,role,expected=None):
 p=physical(path);key=str(p)
 if key not in sources:
  need(len(sources)<L["maximumInputs"],"bounded source count")
  row,_=read(p,expected.get("bytes") if expected else None,expected.get("sha256") if expected else None)
  row["roles"]=[];sources[key]=row
  need(sum(x["bytes"] for x in sources.values())<=L["maximumInputBytes"],"aggregate source bytes")
 elif expected:
  need(sources[key]["bytes"]==expected["bytes"] and sources[key]["sha256"]==expected["sha256"],"reused source whole identity")
 if role not in sources[key]["roles"]:sources[key]["roles"].append(role)
 return sources[key]
def write(name,raw):
 guard();need(OUT_ID is not None and owner(OUT.lstat())==OUT_ID,"owned evidence root")
 need(name in {"executed-controller.py","qualified-metadata-stdout.json","metadata-testmain.go","source-inputs.json","receipt.json"},"exact output allowlist")
 need(len(raw)<=4*1024*1024,"bounded artifact")
 f=os.open(OUT/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
 try:
  view=memoryview(raw)
  while view:
   guard();n=os.write(f,view);need(n>0,"write progress");view=view[n:]
  os.fsync(f)
 finally:os.close(f)
 d=os.open(OUT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:os.fsync(d)
 finally:os.close(d)
 row,_=read(OUT/name,len(raw),hashlib.sha256(raw).hexdigest());artifacts[name]=row
 used=OUT.lstat().st_blocks*512
 for entry in OUT.iterdir():
  s=entry.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and entry.name in artifacts,"closed flat outputs")
  used+=s.st_blocks*512
 need(used<=L["outputCap"],"whole source-closure output cap")
 return row
def encoded(value):return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
R={"schema":"pinkha-structural-observed-input-closure-result-v1","status":"PROVISIONAL_NO_ACCEPTANCE","startedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"children":0,"compilerInvocations":0,"testInvocations":0,"nativeInvocations":0,"developmentWrites":0,"errors":[],"sourceAuditAfterQualified":False,"outputCreated":False}
try:
 need(sys.flags.optimize==0,"guards enabled");R["resourcesBefore"]=resources(True)
 stdout=P["qualifiedStdoutRaw"].encode()
 need(len(stdout)==P["qualifiedStdoutBytes"] and hashlib.sha256(stdout).hexdigest()==P["qualifiedStdoutSHA256"],"exact actual metadata stdout")
 actual=json.loads(stdout)
 need(actual["status"]=="PASS_GO_DEPENDENCY_METADATA_ONLY" and actual["terminalReceiptQualified"] and not actual["errors"] and actual["testMethodsExecuted"]==0,"qualified metadata-only result")
 need(actual["controller"]=={"bytes":569645,"sha256":"312fef7b1e57950550a79a4bcdfaf2b6f2f2a87e052751228544eb34353a5ad4"},"exact executed metadata source")
 for flag in ("originalInputAuditQualified","stagedInputAuditQualified","controlInputAuditQualified","readonlyModuleViewQualified"):need(actual[flag] is True,"actual metadata guard "+flag)
 for label in ("primary","terminalCandidate","moduleViewReceipt"):
  spec=actual[label];row,raw=read(spec["path"],spec["bytes"],spec["sha256"],True);inputs.append(row)
  if label=="primary":primary=json.loads(raw)
  if label=="terminalCandidate":terminal=json.loads(raw)
 need(primary["status"]=="PROVISIONAL_NO_ACCEPTANCE" and primary["computedOutcome"]=="PASS_GO_DEPENDENCY_METADATA_ONLY" and not primary["errors"],"original provisional primary")
 need(terminal["computedOutcome"]=="PASS_GO_DEPENDENCY_METADATA_ONLY" and terminal["commandsNormallyClosed"] and terminal["testsExecuted"]==0,"qualified terminal candidate join")
 need(len(primary["commands"])==1,"one actual Go query")
 c=primary["commands"][0]
 need(c["exitCode"]==0 and c["processGroupAbsent"] and not c["signals"] and not c["forcedCleanup"] and not c["cleanupErrors"] and not c["stopReason"],"normal actual metadata closure")
 row,raw=read(META/"source-packet.json",P["packetBytes"],P["packetSHA256"],True);inputs.append(row);packet=json.loads(raw)
 need(packet["schema"]=="pinkha-structural-dependency-metadata-inputs-v1" and packet["selection"]["parents"]==P["selected"],"exact source packet and fifteen names")
 row,log=read(META/"commands/go-list/original.log",P["rawLogBytes"],P["rawLogSHA256"],True);inputs.append(row)
 need(c["logSHA256"]==P["rawLogSHA256"],"actual command log join")
 audit=primary["sourceInputBefore"];row,audit_raw=read(audit["path"],audit["bytes"],audit["sha256"],True);inputs.append(row)
 source_audit=json.loads(audit_raw);staged_before={x["path"]:x for x in source_audit["staged"]}
 need(len(staged_before)==754 and len(source_audit["originals"])==753,"complete actual source cohort")
 decoder=json.JSONDecoder();text=log.decode();position=0;packages=[]
 while position<len(text):
  guard()
  while position<len(text) and text[position].isspace():position+=1
  if position==len(text):break
  obj,position=decoder.raw_decode(text,position);need(isinstance(obj,dict) and not obj.get("Error") and not obj.get("DepsErrors"),"closed metadata object")
  packages.append(obj);need(len(packages)<=256,"bounded observed package count")
 need(len(packages)==192 and not any(p.get("CgoFiles") for p in packages),"actual192 package/noCgo boundary")
 package_rows=[];module_keys=set()
 fields=("GoFiles","CgoFiles","CFiles","CXXFiles","MFiles","HFiles","FFiles","SFiles","SwigFiles","SwigCXXFiles","SysoFiles","EmbedFiles")
 for p in packages:
  guard();name=p["ImportPath"];d=Path(p["Dir"]);files=[]
  for field in fields:
   for rel in p.get(field,[]):
    q=Path(rel)
    need(q.is_absolute() or all(part not in ("",".","..") for part in q.parts),"canonical metadata file component")
    source=q if q.is_absolute() else d/q
    row=add(source,"package:"+name+":"+field);files.append(row["path"])
  module=p.get("Module")
  if module:
   need(not module.get("Replace"),"no module replacements")
   module_keys.add((module["Path"],module.get("Version")))
   if module.get("GoMod"):add(module["GoMod"],"module-go-mod:"+module["Path"])
  package_rows.append({"importPath":name,"forTest":p.get("ForTest"),"name":p["Name"],"directory":str(physical(d)),"sourceFiles":sorted(set(files))})
 need(len(module_keys)==13,"actual13 modules")
 sdk_rows=[r for r in packet["originals"] if "relativePath" in r]
 need(len(sdk_rows)==750 and sum(r["bytes"] for r in sdk_rows)==6824536,"full original SDK750 slice")
 for spec in sdk_rows:
  path=META/"candidate"/spec["relativePath"];row=add(path,"sdk-staging-context",spec)
  need(stat.S_IMODE(row["identity"][2])==0o600,"exact privately copied SDK mode")
  prior=staged_before[str(path)];need(prior["bytes"]==row["bytes"] and prior["sha256"]==row["sha256"],"original SDK staged payload join")
  before=list(prior["identity"]);after=list(row["identity"]);before[7]=after[7]
  need(before==after,"metadata staged source content/identity unchanged apart from permitted Go access")
  sdk_specs.append({"relativePath":spec["relativePath"],"sourcePath":str(path),"bytes":row["bytes"],"sha256":row["sha256"]})
 for spec in packet["files"]:
  path=META/spec["path"];row=add(path,"corrected-structural-v2",spec)
  prior=staged_before[str(path)];before=list(prior["identity"]);after=list(row["identity"]);before[7]=after[7]
  need(before==after and prior["sha256"]==row["sha256"],"corrected native source full staged identity")
  sdk_specs.append({"relativePath":str(Path(spec["path"]).relative_to("candidate")),"sourcePath":str(path),"bytes":row["bytes"],"sha256":row["sha256"],"gitBlobSHA":spec["gitBlobSHA"]})
 need(len(sdk_specs)==754 and len({x["relativePath"] for x in sdk_specs})==754,"complete distinct754 staged files")
 inventory_spec=P["toolDirectoryObservation"];inventory_raw=inventory_spec["raw"].encode()
 need(len(inventory_raw)==inventory_spec["bytes"] and hashlib.sha256(inventory_raw).hexdigest()==inventory_spec["sha256"],"exact actual local tool inventory")
 inventory=json.loads(inventory_raw)
 need(inventory["status"]=="PASS_EXACT_LOCAL_TOOL_DIRECTORY_READ_ONLY" and inventory["children"]==0 and inventory["writes"]==0 and inventory["priorInputsNamespacePresent"] is False,"actual read-only tool observation and previous absent output")
 need(inventory["path"]==str(GOROOT/"pkg/tool/linux_arm64") and [x["name"] for x in inventory["tools"]]==["asm","cgo","compile","cover","fix","link","preprofile","vet"],"actual complete eight-tool directory")
 for spec in inventory["tools"]:
  need(spec["path"]==str(GOROOT/"pkg/tool/linux_arm64"/spec["name"]),"fixed observed tool path")
  row=add(spec["path"],"observed-local-go-toolchain",spec)
  need([str(x) for x in row["identity"]]==spec["identityExact"],"exact observed tool whole identity")
 tool_pin=pin_dir(inventory["path"]);need([str(x) for x in tool_pin["metadata"]]==inventory["directoryIdentityExact"],"exact observed tool directory")
 pins.append(tool_pin)
 for rel in ("bin/go","VERSION"):add(GOROOT/rel,"local-go-toolchain")
 for spec in packet["originals"]:
  if spec["path"].startswith(str(GOROOT)+"/"):
   row=sources[spec["path"]];need(row["bytes"]==spec["bytes"] and row["sha256"]==spec["sha256"],"original3 executed tool pins")
 _,version=read(GOROOT/"VERSION",body=True);need(version.splitlines()[0]==b"go1.27.4","pinned local Go version")
 target=P["fixedPackage"];mains=[p for p in packages if p["ImportPath"]==target+".test"]
 need(len(mains)==1 and mains[0]["Name"]=="main" and len(mains[0]["GoFiles"])==1,"one exact generated test main")
 main_path=physical(mains[0]["GoFiles"][0]);testmain,body=read(main_path,body=True)
 pairs=re.findall(rb'\{"(Test[A-Za-z0-9_]+)",\s*_test\.(Test[A-Za-z0-9_]+)\}',body)
 need([a.decode() for a,b in pairs]==P["selected"] and all(a==b for a,b in pairs),"generated real test main contains exact15 declared methods")
 need(b"_test.TestMain" not in body,"no custom test main override")
 for p in (META,META/"candidate",MODULE,GOROOT):
  pins.append(pin_dir(p))
 need(pins[1]["identity"]==primary["namespaceOwnedIdentity"] and pins[2]["identity"]==primary["candidateIdentity"] and pins[3]["identity"]==primary["moduleCacheBefore"],"actual metadata source directory pins")
 self_row,self_raw=read(Path(__file__).absolute(),body=True);need(len(self_raw)<=65536,"bounded observer source")
 R["executedSource"]={k:self_row[k] for k in ("bytes","sha256")}
 R["resourcesBeforeOutput"]=resources(True)
 need(OUT.parent.resolve(strict=True)==OUT.parent and not os.path.lexists(OUT),"new exact private output namespace")
 previous=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGTERM,signal.SIGINT})
 try:
  os.mkdir(OUT,0o700);OUT_ID=owner(OUT.lstat());R["outputCreated"]=True;R["outputIdentity"]=OUT_ID
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,previous)
 need(OUT_ID[0]==2049 and OUT_ID[2:]==[16832,0,0],"private ROOT evidence owner")
 write("executed-controller.py",self_raw)
 write("qualified-metadata-stdout.json",stdout)
 main_copy=write("metadata-testmain.go",body)
 manifest={"schema":"pinkha-go-structural-observed-input-closure-v1","metadataJob":P["jobId"],"metadataPackages":192,"moduleCount":13,"packagesWithCgo":[],"fixedConfiguration":{"GOOS":"linux","GOARCH":"arm64","CGO_ENABLED":"1","GOVERSION":"go1.27.4"},"sourceCount":len(sources),"sourceBytes":sum(x["bytes"] for x in sources.values()),"sources":[sources[k] for k in sorted(sources)],"directoryPins":pins,"packages":package_rows,"sdkFiles":sdk_specs,"selectedParents":P["selected"],"metadataTestMain":{"source":testmain,"retainedCopy":main_copy},"metadataInputs":inputs,"qualifiedMetadataStdout":{"bytes":len(stdout),"sha256":hashlib.sha256(stdout).hexdigest()},"map":packet["sourceMap"],"sourceContract":{k:v for k,v in packet["sourceContract"].items() if k!="raw"},"proofScope":"Actual Go metadata-selected package sources, complete private SDK staging context, module files and local Go tools. No claim of a hermetic system-library or whole-cache closure; no compiler/test/native invocation."}
 manifest["observedToolDirectory"]={k:v for k,v in P["toolDirectoryObservation"].items() if k!="raw"}
 manifest["preservedPriorAdmissionFailure"]={k:v for k,v in P["priorClosureFailure"].items() if k!="raw"}
 manifest_row=write("source-inputs.json",encoded(manifest));R["manifest"]=manifest_row
 R["sourceCount"]=manifest["sourceCount"];R["sourceBytes"]=manifest["sourceBytes"];R["metadataPackages"]=192;R["moduleCount"]=13;R["generatedTestMain"]=testmain
except BaseException as e:
 R["errors"].append({"phase":"main","type":type(e).__name__,"message":str(e)})
finally:
 DEADLINE=min(START+L["absoluteSeconds"],time.monotonic()+L["finalSeconds"])
 try:
  for row in list(sources.values())+inputs:
   now,_=read(row["path"],row["bytes"],row["sha256"]);need(now["identity"]==row["identity"],"final full input identity unchanged")
  for pin in pins:need(pin_dir(pin["path"])==pin,"final exact source directory unchanged")
  R["sourceAuditAfterQualified"]=R.get("sourceCount",0)==len(sources) and len(sources)>0 and not R["errors"]
 except BaseException as e:R["errors"].append({"phase":"final-source-audit","type":type(e).__name__,"message":str(e)})
 try:R["resourcesAfter"]=resources()
 except BaseException as e:R["errors"].append({"phase":"final-resources","type":type(e).__name__,"message":str(e)})
 R["computedOutcome"]="PASS_STRUCTURAL_ACTUAL_INPUT_CLOSURE" if not R["errors"] and R["sourceAuditAfterQualified"] else "FAIL_STRUCTURAL_ACTUAL_INPUT_CLOSURE"
 R["finishedAtUTC"]=datetime.datetime.now(datetime.timezone.utc).isoformat();R["seconds"]=time.monotonic()-START;R["artifacts"]=dict(artifacts)
 terminal={"status":"FAIL_STRUCTURAL_ACTUAL_INPUT_CLOSURE","terminalReceiptQualified":False,"output":str(OUT),"errors":R["errors"],"children":0,"testInvocations":0,"nativeInvocations":0}
 if OUT_ID is not None:
  try:
   receipt=write("receipt.json",encoded(R));resources();guard()
   terminal.update({"status":R["computedOutcome"],"terminalReceiptQualified":not R["errors"] and R["sourceAuditAfterQualified"],"receipt":receipt,"manifest":R.get("manifest"),"sourceCount":R.get("sourceCount"),"sourceBytes":R.get("sourceBytes"),"metadataPackages":R.get("metadataPackages"),"moduleCount":R.get("moduleCount"),"generatedTestMain":R.get("generatedTestMain"),"resourcesAfterReceipt":resources(),"executedSource":R.get("executedSource"),"seconds":time.monotonic()-START})
  except BaseException as e:terminal["qualificationError"]={"type":type(e).__name__,"message":str(e)}
 print(json.dumps(terminal,sort_keys=True),flush=True)
if terminal["status"]!="PASS_STRUCTURAL_ACTUAL_INPUT_CLOSURE":raise SystemExit(1)
