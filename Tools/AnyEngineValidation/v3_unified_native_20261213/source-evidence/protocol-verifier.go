// Verify the actual original/candidate generated descriptors preserve every old
// protobuf declaration. Only the explicitly enumerated original upstream Global
// P2P additions are admitted. This is source protocol proof, not Apple ABI proof.
package main
import (
 "bytes"
 "compress/gzip"
 "crypto/sha256"
 "encoding/hex"
 "encoding/json"
 "fmt"
 "go/ast"
 "go/parser"
 "go/token"
 "io"
 "os"
 "path/filepath"
 "sort"
 "strconv"
 "strings"
 "github.com/gogo/protobuf/proto"
 d "github.com/gogo/protobuf/protoc-gen-gogo/descriptor"
)
type addition struct { Path string; Descriptor json.RawMessage }
var additions []addition
var oldRPC, newRPC int
func hash(b []byte) string { h:=sha256.Sum256(b); return hex.EncodeToString(h[:]) }
func require(v bool, why string) { if !v { panic(why) } }
func add(path string, m proto.Message) { b,e:=json.Marshal(m);if e!=nil{panic(e)}; additions=append(additions,addition{path,b}) }
func descriptor(path string) (*d.FileDescriptorProto, string, string) {
 raw,e:=os.ReadFile(path);if e!=nil{panic(e)}
 f,e:=parser.ParseFile(token.NewFileSet(),path,raw,0);if e!=nil{panic(e)}
 var data []byte; found:=0
 for _,decl:=range f.Decls {
  gd,ok:=decl.(*ast.GenDecl);if !ok||gd.Tok!=token.VAR{continue}
  for _,spec:=range gd.Specs {
   s,ok:=spec.(*ast.ValueSpec);if !ok||len(s.Names)!=1||!strings.HasPrefix(s.Names[0].Name,"fileDescriptor_"){continue}
   found++;require(len(s.Values)==1,"descriptor value")
   c,ok:=s.Values[0].(*ast.CompositeLit);require(ok,"descriptor composite")
   var z []byte
   for _,element:=range c.Elts {
    lit,ok:=element.(*ast.BasicLit);require(ok&&lit.Kind==token.INT,"byte constant")
    n,e:=strconv.ParseUint(lit.Value,0,8);if e!=nil{panic(e)};z=append(z,byte(n))
   }
   r,e:=gzip.NewReader(bytes.NewReader(z));if e!=nil{panic(e)}
   data,e=io.ReadAll(r);if e!=nil{panic(e)};if e=r.Close();e!=nil{panic(e)}
  }
 }
 require(found==1,"single descriptor")
 out:=new(d.FileDescriptorProto);if e=proto.Unmarshal(data,out);e!=nil{panic(e)}
 return out,hash(raw),hash(data)
}
func messages(a,b []*d.DescriptorProto, path string) {
 bm:=map[string]*d.DescriptorProto{};for _,x:=range b{require(bm[x.GetName()]==nil,"duplicate message");bm[x.GetName()]=x}
 am:=map[string]bool{}
 for _,x:=range a {
  key:=x.GetName();am[key]=true;y:=bm[key];require(y!=nil,"removed message "+path+"."+key)
  message(x,y,path+"."+key)
 }
 for _,x:=range b{if !am[x.GetName()]{add(path+".message:"+x.GetName(),x)}}
}
func enums(a,b []*d.EnumDescriptorProto,path string) {
 bm:=map[string]*d.EnumDescriptorProto{};for _,x:=range b{require(bm[x.GetName()]==nil,"duplicate enum");bm[x.GetName()]=x}
 am:=map[string]bool{}
 for _,x:=range a{am[x.GetName()]=true;require(bm[x.GetName()]!=nil&&proto.Equal(x,bm[x.GetName()]),"changed enum "+path+"."+x.GetName())}
 for _,x:=range b{if !am[x.GetName()]{add(path+".enum:"+x.GetName(),x)}}
}
func message(a,b *d.DescriptorProto,path string) {
 x:=proto.Clone(a).(*d.DescriptorProto);y:=proto.Clone(b).(*d.DescriptorProto)
 x.Field=nil;y.Field=nil;x.NestedType=nil;y.NestedType=nil;x.EnumType=nil;y.EnumType=nil
 require(proto.Equal(x,y),"changed message metadata "+path)
 bm:=map[int32]*d.FieldDescriptorProto{};names:=map[string]bool{}
 for _,f:=range b.Field{require(bm[f.GetNumber()]==nil&&!names[f.GetName()],"duplicate field");bm[f.GetNumber()]=f;names[f.GetName()]=true}
 am:=map[int32]bool{}
 for _,f:=range a.Field{am[f.GetNumber()]=true;require(bm[f.GetNumber()]!=nil&&proto.Equal(f,bm[f.GetNumber()]),"changed field "+path+"."+f.GetName())}
 for _,f:=range b.Field{if !am[f.GetNumber()]{add(fmt.Sprintf("%s.field:%s:%d",path,f.GetName(),f.GetNumber()),f)}}
 messages(a.NestedType,b.NestedType,path);enums(a.EnumType,b.EnumType,path)
}
func services(a,b []*d.ServiceDescriptorProto,path string) {
 bm:=map[string]*d.ServiceDescriptorProto{};for _,s:=range b{require(bm[s.GetName()]==nil,"duplicate service");bm[s.GetName()]=s}
 require(len(a)==len(b),"service set changed")
 for _,s:=range a {
  t:=bm[s.GetName()];require(t!=nil,"service removed")
  x:=proto.Clone(s).(*d.ServiceDescriptorProto);y:=proto.Clone(t).(*d.ServiceDescriptorProto);x.Method=nil;y.Method=nil
  require(proto.Equal(x,y),"service metadata changed")
  methods:=map[string]*d.MethodDescriptorProto{};for _,m:=range t.Method{require(methods[m.GetName()]==nil,"duplicate RPC");methods[m.GetName()]=m}
  old:=map[string]bool{};oldRPC+=len(s.Method);newRPC+=len(t.Method)
  for _,m:=range s.Method{old[m.GetName()]=true;require(methods[m.GetName()]!=nil&&proto.Equal(m,methods[m.GetName()]),"RPC changed "+m.GetName())}
  for _,m:=range t.Method{if !old[m.GetName()]{add(path+"."+s.GetName()+".rpc:"+m.GetName(),m)}}
 }
}
func main() {
 root:=os.Args[1]
 files:=[]string{"pb/commands.pb.go","pb/events.pb.go","pb/service/service.pb.go","clientlibrary/service/service.pb.go"}
 rows:=map[string]any{}
 for _,rel:=range files {
  a,ar,ad:=descriptor(filepath.Join(root,"proto-original-baseline-attempt02/native",rel))
  b,br,bd:=descriptor(filepath.Join(root,"proto-original-candidate-attempt01/postimages",rel))
  x:=proto.Clone(a).(*d.FileDescriptorProto);y:=proto.Clone(b).(*d.FileDescriptorProto)
  require(x.SourceCodeInfo==nil&&y.SourceCodeInfo==nil,"unexpected source location metadata")
  x.MessageType=nil;y.MessageType=nil;x.EnumType=nil;y.EnumType=nil;x.Service=nil;y.Service=nil
  require(proto.Equal(x,y),"file metadata changed "+rel)
  before:=len(additions);o,n:=oldRPC,newRPC
  messages(a.MessageType,b.MessageType,rel);enums(a.EnumType,b.EnumType,rel);services(a.Service,b.Service,rel)
  rows[rel]=map[string]any{"originalSourceSHA256":ar,"candidateSourceSHA256":br,"originalDescriptorSHA256":ad,"candidateDescriptorSHA256":bd,"oldRPC":oldRPC-o,"newRPC":newRPC-n,"additions":additions[before:]}
 }
 expected:=[]string{
 "pb/commands.pb.go.Rpc.Account.Create.Request.field:globalP2P:12",
 "pb/commands.pb.go.Rpc.Account.Select.Request.field:globalP2P:12",
 "pb/commands.pb.go.Rpc.Account.message:GlobalP2PSet",
 "pb/commands.pb.go.Rpc.Account.enum:GlobalP2PPreference",
 "pb/events.pb.go.Event.P2PStatus.Update.field:localDiscoveryPeerIds:4",
 "pb/events.pb.go.Event.P2PStatus.Update.field:irohPeerIds:5",
 "pb/service/service.pb.go.ClientCommands.rpc:AccountGlobalP2PSet",
 "clientlibrary/service/service.pb.go.ClientCommands.rpc:AccountGlobalP2PSet",
 }
 actual:=[]string{};for _,a:=range additions{actual=append(actual,a.Path)}
 sort.Strings(expected);sort.Strings(actual)
 e,_:=json.Marshal(expected);a,_:=json.Marshal(actual)
 result:=map[string]any{"pass":bytes.Equal(e,a)&&oldRPC==716&&newRPC==718,"files":rows,"expectedAdditions":expected,"actualAdditions":actual,"oldRPCPerService":358,"newRPCPerService":359,"scope":"Every existing descriptor definition/options/field number/type/RPC exact; known upstream additions only. Apple binary ABI/runtime NOT_RUN."}
 raw,err:=json.MarshalIndent(result,"","  ");if err!=nil{panic(err)};fmt.Println(string(raw))
 if !result["pass"].(bool){os.Exit(1)}
}
