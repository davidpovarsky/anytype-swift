import pathlib,json,hashlib,base64,gzip,zlib,textwrap,copy,datetime,resource,ast
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
I=B/'pdf-shared-documents-core18-native-preparation-r1/source-stage-bound-r1/independent-r1'
parent=B/'pdf-original-callout-native10-preparation-r1/candidate/source-stage-bound-r1/independent-r1/source-full-package-freeze-r1.json'
sha=lambda b:hashlib.sha256(b).hexdigest()
def desc(p):
 b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':sha(b)}
raw=parent.read_bytes();assert len(raw)==2187049 and sha(raw)=='e80ca1ccf0651252457048331961ba277d45464c69c876e1bc7c91373dde386d'
originalValues=json.loads(raw)
reader=I/'source-independent-read-r1.py';launcher=I/'launch-source-independent-read-r1.py'
rs=reader.read_text();ls=launcher.read_text()
assert sha(reader.read_bytes())=='488995dbc466947000d1343d4a56336fda9f59c4dbc38af30aa533fa00a2b6b0'
assert sha(launcher.read_bytes())=='c00dd3bce7efc7a84414fb4f0bb665c50163280cac01c9ce3a4c86cf66e43af5'
def block(s,a,b):
 assert s.count(a)==s.count(b)==1
 return textwrap.dedent(s[s.index(a):s.index(b)+len(b)])
encoder=block(rs,'# BEGIN original lossless receipt wire encoding','# END original lossless receipt wire encoding')
decoder=block(ls,' # BEGIN bounded original lossless receipt wire decoding',' # END bounded original lossless receipt wire decoding')
ast.parse(encoder);ast.parse(decoder)
globalVars={'gzip':gzip,'zlib':zlib,'base64':base64,'hashlib':hashlib}
encodeEnv={**globalVars,'receiptRaw':raw};exec(compile(encoder,str(reader),'exec'),encodeEnv)
wire=encodeEnv['receiptWire'];binding={'bytes':len(raw),'sha256':sha(raw)}
def decode(value):
 env={**globalVars,'value':value,'receiptBinding':binding}
 try:exec(compile(decoder,str(launcher),'exec'),env)
 except Exception as error:return {'accepted':False,'errorType':type(error).__name__,'returnedBytes':len(env['receiptRaw'])if'receiptRaw'in env else None},env
 return {'accepted':True,'errorType':None,'returnedBytes':len(env['receiptRaw'])},env
out,env=decode({'sourceReceiptGzip':wire});assert out['accepted'] and env['receiptRaw']==raw and json.loads(env['receiptRaw'])==originalValues
cases=[{'case':'authentic_full_original_Callout_receipt_roundtrip','expectedAccepted':True,**out,'allRawBytesAndFullOriginalValuesEqual':True,'input':desc(parent),'compressedBytes':wire['compressedBytes'],'compressedSHA256':wire['compressedSHA256']}]
def negative(name,changed,outer=False,requireBound=False):
 value=changed if outer else {'sourceReceiptGzip':changed}
 result,environment=decode(value);assert result['accepted']is False,name
 if requireBound:assert result['returnedBytes']==len(raw)+1,(name,result)
 cases.append({'case':name,'expectedAccepted':False,**result,'boundedMaxLengthProven':requireBound})
def change(name,key,val):
 d=copy.deepcopy(wire);d[key]=val;negative(name,d)
change('reject_unknown_codec','codec','zlib')
d=copy.deepcopy(wire);del d['codec'];negative('reject_missing_codec_field',d)
change('reject_unknown_envelope_field','unknown',1)
change('reject_boolean_raw_length','rawBytes',True)
change('reject_larger_declared_raw_length','rawBytes',len(raw)+1)
change('reject_smaller_declared_raw_length','rawBytes',len(raw)-1)
change('reject_wrong_declared_raw_hash','rawSHA256','0'*64)
change('reject_boolean_compressed_length','compressedBytes',True)
change('reject_zero_compressed_length','compressedBytes',0)
change('reject_compressed_length_over_existing_wire_cap','compressedBytes',3*1024**2+1)
change('reject_wrong_compressed_length','compressedBytes',wire['compressedBytes']+1)
change('reject_wrong_compressed_hash','compressedSHA256','0'*64)
change('reject_invalid_base64','base64','!'+wire['base64'][1:])
change('reject_non_string_base64','base64',1)
def compressedCase(name,data,requireBound=False):
 d=copy.deepcopy(wire);d.update(compressedBytes=len(data),compressedSHA256=sha(data),base64=base64.b64encode(data).decode())
 negative(name,d,requireBound=requireBound)
compressed=base64.b64decode(wire['base64'])
compressedCase('reject_non_gzip_even_with_matching_compressed_hash',b'NOTGZIP')
compressedCase('reject_truncated_header',compressed[:5])
compressedCase('reject_truncated_trailer',compressed[:-8])
bad=bytearray(compressed);bad[len(bad)//2]^=1;compressedCase('reject_corrupt_deflate_with_updated_transport_hash',bytes(bad))
bad=bytearray(compressed);bad[-8]^=1;compressedCase('reject_corrupt_crc_with_updated_transport_hash',bytes(bad))
compressedCase('reject_trailing_nonmember_bytes',compressed+b'JUNK')
compressedCase('reject_second_gzip_member',compressed+gzip.compress(b'extra',mtime=0))
changed=bytearray(raw);changed[len(changed)//2]^=1;compressedCase('reject_same_length_changed_raw_body',gzip.compress(bytes(changed),mtime=0))
compressedCase('reject_over_expansion_before_full_output_allocation',gzip.compress(raw*4,mtime=0),requireBound=True)
negative('reject_non_object_envelope',[])
negative('reject_absent_envelope',{},outer=True)
assert len(cases)==26 and sum(x['expectedAccepted']for x in cases)==1
assert parent.read_bytes()==raw and sha(reader.read_bytes())=='488995dbc466947000d1343d4a56336fda9f59c4dbc38af30aa533fa00a2b6b0' and sha(launcher.read_bytes())=='c00dd3bce7efc7a84414fb4f0bb665c50163280cac01c9ce3a4c86cf66e43af5'
proof={'schema':'pinkha-original-shared18-lossless-receipt-codec-source-controls/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'executedOn':'GCP Linux Python only; no Swift/Mac/Native','sourceReader':desc(reader),'sourceLauncher':desc(launcher),'encoderExactSourceSHA256':sha(encoder.encode()),'decoderExactSourceSHA256':sha(decoder.encode()),'originalRetainedRaw':desc(parent),'originalFullValuesEqual':True,'sourceControlsNotCurrentShared18RawIntake':True,'currentShared18PhysicalRawExpected':{'bytes':2421654,'sha256':'0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8','observed':'NOT_YET_IN_GCP; actual one Mac read still required'},'wireLimitUnchangedBytes':3*1024**2,'cases':cases,'passed':len(cases),'failed':0,'sourceHelpersAndLifecycleUnchanged':[2,4],'peakGCPRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'MacRSSClaim':False,'rawForeignBodiesEmbedded':False}
p=I/'actual-original-lossless-wire-codec-controls-r1.json';b=(json.dumps(proof,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode();p.open('xb').write(b)
print(json.dumps({'proof':{'path':str(p),'bytes':len(b),'sha256':sha(b)},'cases':len(cases),'passed':len(cases),'rawBytes':len(raw),'rawSHA256':sha(raw),'compressedBytes':wire['compressedBytes'],'overExpansionReturned':cases[-3]['returnedBytes'],'peakGCPRSSKiB':proof['peakGCPRSSKiB'],'sourceOnly':True,'Mac':False,'Native':False}))
