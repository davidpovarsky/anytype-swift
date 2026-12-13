"""Additive public ABI qualification for the real unified native producer.
Preserve all old public Objective-C declarations and exact native exports, then
typecheck both actual consumer adapters. No runtime or LAN claim is made.
"""
from __future__ import annotations
import base64,collections,hashlib,re
from pathlib import Path
import hosted_native_inputs as I
PINS={
 'Service.objc.h':'c26fcf9a7e866352ac950934f32c0a9669dea9d69072a135f1b5e2e1aaa80bc6',
 'Core.objc.h':'5e6932c77f8ce26fc71d3d2379680492e7eeffb44b63a26a49cdc71302cde5ed',
 'Mobile.objc.h':'215d79a3e53ac08c1d7c366dbda7c1e609728681b14f2b598b3deb7f75fe21a6',
}
CONSUMER='4728c190ce6372abf673cd24cdbaf3549c01c282'
NEW_EXPORTS=('ServiceAccountGlobalP2PSet','MobileSetDiscoveryProxy')
STATUS='PASS_ORIGINAL_PUBLIC_DECLARATIONS_AND_CONSUMERS_NOT_RUNTIME'
LEX=re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|[A-Za-z_]\w*|[0-9]+|[^\s]',re.S)
BLOCK=re.compile(r'@(interface|protocol)\s+(\w+)([^\n;]*)\n(.*?)@end',re.S)
def require(ok,why):
 if not ok:raise ValueError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def tokens(text):
 return tuple(m.group() for m in LEX.finditer(text) if not m.group().startswith(('//','/*')))
def uncomment(text):
 return re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"',lambda m:m.group() if m.group().startswith('"') else ' ',text,flags=re.S)
def preprocessor(text):
 lines=[line.strip() for line in text.splitlines() if line.strip()]
 require(len(lines)>=3,'bounded_original_header')
 first=re.fullmatch(r'#ifndef\s+([A-Za-z_]\w*)',lines[0])
 require(first is not None and lines[1]=='#define '+first.group(1)
         and lines[-1]=='#endif','one_outer_original_header_guard')
 public_started=False;directives=[tokens(lines[0]),tokens(lines[1])]
 for line in lines[2:-1]:
  if line.startswith('#'):
   require(not public_started and re.fullmatch(r'#include\s+"[A-Za-z0-9_.]+"',line) is not None,
           'no_conditional_or_directive_inside_public_api')
   directives.append(tokens(line))
  elif not line.startswith('@import '):
   public_started=True
 directives.append(tokens(lines[-1]));return directives
def member_key(text):
 text=text.strip()
 if text.startswith('@property'):
  found=re.search(r'([A-Za-z_]\w*)\s*;$',text);require(found is not None,'property_name')
  return 'property:'+found.group(1)
 require(text.startswith(('-','+')),'unexpected_objc_member')
 found=re.match(r'([+-])\s*\([^)]*\)\s*(.*)',text,re.S);require(found is not None,'method_return')
 tail=found.group(2)
 labels=re.findall(r'\b([A-Za-z_]\w*)\s*:',tail)
 if labels:return found.group(1)+':'.join(labels)+':'
 name=re.match(r'([A-Za-z_]\w*)\s*;',tail);require(name is not None,'method_name')
 return found.group(1)+name.group(1)
def surface(raw):
 text=uncomment(raw.decode('utf-8'));expected_directives=preprocessor(text);blocks={};spans=[]
 for m in BLOCK.finditer(text):
  key=m.group(1)+':'+m.group(2);require(key not in blocks,'duplicate_objc_block')
  header='@'+m.group(1)+' '+m.group(2)+m.group(3)
  body=m.group(4).strip()
  if header.rstrip().endswith('{'):
   end=body.find('}');require(end>=0,'unclosed_ivar_block')
   header+='\n'+body[:end+1];body=body[end+1:].strip()
  members={}
  for statement in body.split(';')[:-1]:
   statement=statement.strip()+';';mk=member_key(statement)
   require(mk not in members,'duplicate_objc_member:'+key+':'+mk);members[mk]=tokens(statement)
  require(not body or body.rstrip().endswith(';'),'unterminated_objc_body')
  blocks[key]={'header':tokens(header),'members':members};spans.append(m.span())
 for start,end in reversed(spans):text=text[:start]+text[end:]
 directives=[];rest=[]
 for line in text.splitlines():
  if line.lstrip().startswith('#'):directives.append(tokens(line))
  else:rest.append(line)
 require(directives==expected_directives,'public_block_cannot_hide_preprocessor')
 tail='\n'.join(rest)
 require('@end' not in tail and '@interface' not in tail,'unparsed_objc_block')
 declarations={};declaration_counts=collections.Counter();exports=[]
 for part in tail.split(';')[:-1]:
  part=part.strip()
  if not part:continue
  declaration=part+';'
  if part.startswith('FOUNDATION_EXPORT'):
   found=re.search(r'\b([A-Za-z_]\w*)\s*\(',part)
   require(found is not None,'unsupported_export_declaration')
   key='export:'+found.group(1);exports.append(found.group(1))
  else:
   require(part.startswith(('@import ','@class ','@protocol ')),'unknown_header_declaration')
   key='forward:'+''.join(tokens(part))
  normalized=tokens(declaration)
  # gobind repeats identical forward class declarations in its original header.
  # Retain their count; conflicting declarations and duplicate exports fail.
  require(key not in declarations or (key.startswith('forward:') and declarations[key]==normalized),'duplicate_header_declaration:'+key)
  declarations[key]=normalized;declaration_counts[key]+=1
 require(not tail.strip() or tail.rstrip().endswith(';'),'unparsed_header_tail')
 return {'blocks':blocks,'directives':directives,'declarations':declarations,'declarationCounts':declaration_counts,'exports':exports}
def compare(original,candidate,symbols):
 old,new=surface(original),surface(candidate)
 require(all(key in new['declarations'] and value==new['declarations'][key]
             for key,value in old['declarations'].items()),'original_public_declaration_changed')
 require(not (old['declarationCounts']-new['declarationCounts']),'original_public_declaration_count_changed')
 require(old['directives']==new['directives'],'original_header_directive_changed')
 member_count=0
 for key,block in old['blocks'].items():
  current=new['blocks'].get(key);require(current is not None and current['header']==block['header'],'original_objc_block_changed:'+key)
  require(all(current['members'].get(k)==v for k,v in block['members'].items()),'original_objc_member_changed:'+key)
  member_count+=len(block['members'])
 for name in old['exports']:require(symbols['_'+name]==1,'original_native_export_missing_or_duplicated:'+name)
 return {'oldPublicBlocks':len(old['blocks']),'oldPublicMembers':member_count,
         'oldTopLevelDeclarations':len(old['declarations']),'oldExports':len(old['exports']),
         'addedBlocks':sorted(set(new['blocks'])-set(old['blocks'])),
         'addedExports':sorted(set(new['exports'])-set(old['exports']))}
def qualify(context,binding,root,framework,run,environment,sdk,swift_target,budget,symbol_text):
 raw=I.read_ref(Path(context['inputsRoot']),binding['source']['abiContract'],body=True,maximum=2*I.MIB,pulse=budget.check_live)
 contract=I.decode(raw)
 require(contract['schema']=='pinkha-v3-unified-public-abi-v1' and contract['consumerCommit']==CONSUMER
         and contract['newExports']==list(NEW_EXPORTS) and set(contract['headers'])==set(PINS),'exact_public_abi_contract')
 out=root/'evidence/native-public-abi';out.mkdir(mode=0o700)
 I.write_bytes(out/'contract.original.json',raw)
 symbols=collections.Counter(line.split()[-1] for line in symbol_text.splitlines() if line.split())
 proofs={}
 for name,pin in PINS.items():
  row=contract['headers'][name];original=base64.b64decode(row['base64'],validate=True)
  require(len(original)==row['bytes'] and sha(original)==row['sha256']==pin,'original_public_header_pin')
  current=framework/'Headers'/name
  ref=I.file_ref(current,maximum=512*1024,pulse=budget.check_live)
  candidate=current.read_bytes();require(len(candidate)==ref['bytes'] and sha(candidate)==ref['sha256'],'current_header_read')
  proofs[name]=dict(compare(original,candidate,symbols),originalSHA256=pin,currentSHA256=ref['sha256'])
  I.write_bytes(out/('original-'+name),original);I.write_bytes(out/('candidate-'+name),candidate)
  require(I.file_ref(current,pulse=budget.check_live)==ref,'public_header_changed')
 for name in NEW_EXPORTS:require(symbols['_'+name]==1,'new_native_export_missing_or_duplicated:'+name)
 required={'DiscoveryProxyAdapter.swift','AnyDiscoveryProxyAdapter.swift'}
 require(set(contract['consumers'])==required,'both_actual_original_adapters_required')
 sources=[]
 for name,row in contract['consumers'].items():
  body=base64.b64decode(row['base64'],validate=True)
  require(row['sourceCommit']==CONSUMER and row['path']=='Modules/ProtobufMessages/Sources/'+name
          and len(body)==row['bytes'] and sha(body)==row['sha256'],'consumer_source_pin')
  path=out/name;I.write_bytes(path,body);sources.append(path)
 global_probe=b'import Foundation\nimport Lib\nfunc checkOriginalGlobalP2PABI() { let _: Data? = Lib.ServiceAccountGlobalP2PSet(Data()) }\n'
 path=out/'GlobalP2PEntry.swift';I.write_bytes(path,global_probe);sources.append(path)
 run(['xcrun','swiftc','-typecheck','-swift-version','6','-strict-concurrency=complete',
      '-D','PINKHA_DUAL_ENGINE_RUNTIME','-module-name','PinkhaNativeLANABIProbe',
      '-target',swift_target,'-sdk',sdk,'-F',framework.parent,
      '-module-cache-path',root/'swift-module-cache',*sources],
     'actual-heart-any-discovery-consumer-typecheck',environment=environment,timeout=180)
 result={'status':STATUS,'sourceManifestSHA256':context['sourceManifestSHA256'],'contractSHA256':sha(raw),
         'helperSHA256':sha(Path(__file__).read_bytes()),'headers':proofs,'newExports':list(NEW_EXPORTS),
         'allOriginalPublicDeclarationsRetained':True,'originalNativeExports':sum(x['oldExports'] for x in proofs.values()),
         'actualConsumerCommit':CONSUMER,'actualConsumerSHA256':{n:r['sha256'] for n,r in contract['consumers'].items()},
         'runtimeAcceptance':False,'lanParity':False,'ipv6OrTXTClaim':False}
 I.write_json(out/'RESULT.json',result)
 require(I.read_ref(Path(context['inputsRoot']),binding['source']['abiContract'],body=True,maximum=2*I.MIB,pulse=budget.check_live)==raw,'abi_contract_changed')
 return result
