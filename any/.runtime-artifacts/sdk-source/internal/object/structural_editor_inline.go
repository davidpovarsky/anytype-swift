package object

import (
	"encoding/base64"
	"errors"
	"net/url"
	"strings"
	"unicode/utf16"
	"unicode/utf8"
)

// This parser projects the existing inline-Markdown spelling into transient
// display UTF16 ranges. It does not edit source, mint a marker, authorize an
// association, or decide a grapheme-safe split point. The defining Swift
// AnyInlineMarkdown and PinkhaSemanticText bodies remain separate witnesses.
var (
	ErrStructuralEditorMarkup = errors.New("object: structural editor markup unsupported")
	ErrStructuralEditorMarker = errors.New("object: structural editor marker invalid or foreign")
	ErrStructuralEditorBound = errors.New("object: structural editor bound exceeded")
)

type structuralEditorMark struct {
	Marker string
	StartUTF16, LengthUTF16 int
}

type structuralEditorInline struct {
	Raw, Display string
	Marks []structuralEditorMark
	Editable, Literal bool
	observedFormat bool
}

type structuralInlineParser struct {
	units []uint16
	display strings.Builder
	displayUnits, markedRuns, work int
	marks []structuralEditorMark
	unsupported bool
	observedFormat bool
}

// Only this exact ASCII spelling is an internal marker. A foreign canonical
// marker may be decoded, but the document adapter must refuse its ownership;
// neither URL normalization nor rebinding changes a caller's identity.
func structuralEditorMarkerIdentity(marker string) (spaceID,objectID string,err error) {
	const prefix="pinkha-anchor://v1/"
	if len(marker)>2800 || !strings.HasPrefix(marker,prefix) { return "","",ErrStructuralEditorMarker }
	parts:=strings.Split(strings.TrimPrefix(marker,prefix),"/")
	if len(parts)!=3 || len(parts[2])!=36 { return "","",ErrStructuralEditorMarker }
	for i,c:=range parts[2] {
		if i==8 || i==13 || i==18 || i==23 {
			if c!='-' { return "","",ErrStructuralEditorMarker }
		} else if !(c>='0' && c<='9' || c>='a' && c<='f') { return "","",ErrStructuralEditorMarker }
	}
	ids:=make([]string,2)
	for i:=0;i<2;i++ {
		if len(parts[i])==0 || len(parts[i])>1366 { return "","",ErrStructuralEditorMarker }
		data,e:=base64.RawURLEncoding.DecodeString(parts[i])
		if e!=nil || len(data)==0 || len(data)>1024 || !utf8.Valid(data) ||
			strings.IndexByte(string(data),0)>=0 ||
			base64.RawURLEncoding.EncodeToString(data)!=parts[i] {
			return "","",ErrStructuralEditorMarker
		}
		ids[i]=string(data)
	}
	return ids[0],ids[1],nil
}

func structuralReservedMarker(raw string) bool {
	// The reserved scheme itself is ASCII. Case folding never rewrites any
	// decoded identifier or canonical native payload.
	const reserved="pinkha-anchor:"
	for i:=0;i+len(reserved)<=len(raw);i++ {
		if strings.EqualFold(raw[i:i+len(reserved)],reserved) { return true }
	}
	return false
}

func (p *structuralInlineParser) charge(n int) error {
	if n<0 || n>4194304-p.work { return ErrStructuralEditorBound }
	p.work+=n
	return nil
}

func (p *structuralInlineParser) matches(marker []uint16,at,end int) (bool,error) {
	if err:=p.charge(len(marker)+1);err!=nil { return false,err }
	if at<0 || at+len(marker)>end { return false,nil }
	for i,c:=range marker { if p.units[at+i]!=c { return false,nil } }
	return true,nil
}

func (p *structuralInlineParser) closing(marker []uint16,start,end int) (int,bool,error) {
	for i:=start;i+len(marker)<=end;i++ {
		if err:=p.charge(1);err!=nil { return 0,false,err }
		if p.units[i]==92 {
			if i+1<end { i++ }
			continue
		}
		ok,err:=p.matches(marker,i,end)
		if err!=nil { return 0,false,err }
		if ok { return i,true,nil }
	}
	return 0,false,nil
}

func (p *structuralInlineParser) emit(start,end int,marker string) error {
	if start<0 || end<start || end>len(p.units) { return ErrStructuralEditorMarkup }
	if err:=p.charge(end-start+1);err!=nil { return err }
	text:=string(utf16.Decode(p.units[start:end]))
	if len(text)>65536-p.display.Len() { return ErrStructuralEditorBound }
	offset:=p.displayUnits
	p.display.WriteString(text)
	p.displayUnits+=end-start
	if marker=="" || end==start { return nil }
	// Swift semanticText validates its pre-normalized run count. Adjacent
	// same-marker runs are merged only AFTER charging that original count.
	if p.markedRuns>=1024 { return ErrStructuralEditorBound }
	p.markedRuns++
	if len(p.marks)>0 {
		last:=&p.marks[len(p.marks)-1]
		if last.Marker==marker && last.StartUTF16+last.LengthUTF16==offset {
			last.LengthUTF16+=end-start
			return nil
		}
	}
	p.marks=append(p.marks,structuralEditorMark{Marker:marker,StartUTF16:offset,LengthUTF16:end-start})
	return nil
}

// For ordinary links, this native port deliberately admits only an ASCII URI
// that Go's defining URL parser accepts without control/percent ambiguity.
// A Foundation-only URI spelling is an explicit unsupported error, never a
// literal fallback that could change the Swift display or marker offsets.
func structuralInlineLink(target string) (marker string,ok bool,err error) {
	if len(target)>=len("pinkha-anchor:") && strings.EqualFold(target[:len("pinkha-anchor:")],"pinkha-anchor:") {
		if !strings.HasPrefix(target,"pinkha-anchor:") { return "",false,ErrStructuralEditorMarker }
		if _,_,e:=structuralEditorMarkerIdentity(target);e!=nil { return "",false,e }
		return target,true,nil
	}
	for _,c:=range []byte(target) {
		if c<33 || c>126 || c=='\\' || c=='"' || c=='<' || c=='>' || c=='{' || c=='}' || c=='|' || c=='^' || c==96 {
			return "",false,ErrStructuralEditorMarkup
		}
	}
	u,e:=url.Parse(target)
	if e!=nil { return "",false,ErrStructuralEditorMarkup }
	if !strings.EqualFold(u.Scheme,"http") && !strings.EqualFold(u.Scheme,"https") { return "",false,nil }
	if u.Opaque!="" || u.User!=nil || u.Hostname()=="" || u.String()!=target { return "",false,ErrStructuralEditorMarkup }
	for _,c:=range []byte(u.Hostname()) {
		if !(c>='a' && c<='z' || c>='A' && c<='Z' || c>='0' && c<='9' || c=='-' || c=='.') {
			return "",false,ErrStructuralEditorMarkup
		}
	}
	return "",true,nil
}

func (p *structuralInlineParser) parse(start,end,depth int,marker string,insideLink bool) error {
	if depth>32 { p.unsupported=true;return nil }
	for i:=start;i<end; {
		if err:=p.charge(1);err!=nil { return err }
		c:=p.units[i]
		if c==92 && i+1<end {
			next:=p.units[i+1]
			if next>=33 && next<=126 && !(next>='0' && next<='9' || next>='A' && next<='Z' || next>='a' && next<='z') {
				if err:=p.emit(i+1,i+2,marker);err!=nil { return err }
				i+=2;continue
			}
		}
		if c==60 || c==38 { p.unsupported=true;return nil }
		if c==33 && i+1<end && p.units[i+1]==91 { p.unsupported=true;return nil }
		if c==91 {
			labelEnd,labelFound,err:=p.closing([]uint16{93,40},i+1,end)
			if err!=nil { return err }
			if labelFound {
				urlEnd,urlFound,err:=p.closing([]uint16{41},labelEnd+2,end)
				if err!=nil { return err }
				if urlFound {
					target:=string(utf16.Decode(p.units[labelEnd+2:urlEnd]))
					if strings.ContainsAny(target,"( ") || insideLink {
						p.unsupported=true;return nil
					}
					childMarker,ok,err:=structuralInlineLink(target)
					if err!=nil { return err }
					if !ok { p.unsupported=true;return nil }
					p.observedFormat=true
					if err=p.parse(i+1,labelEnd,depth+1,childMarker,true);err!=nil { return err }
					if p.unsupported { return nil }
					i=urlEnd+1;continue
				}
			}
		}
		if c==96 && i+1<end && p.units[i+1]==96 { p.unsupported=true;return nil }
		if (c==42 || c==95) && i+2<end && p.units[i+1]==c && p.units[i+2]==c {
			p.unsupported=true;return nil
		}
		options:=[][]uint16{{42,42},{95,95},{126,126},{42},{95},{96}}
		consumed:=false
		for _,delimiter:=range options {
			ok,err:=p.matches(delimiter,i,end)
			if err!=nil { return err }
			if !ok { continue }
			body:=i+len(delimiter)
			finish,found,err:=p.closing(delimiter,body,end)
			if err!=nil { return err }
			if !found || finish<=body { continue }
			if delimiter[0]==95 && i>start {
				previous:=p.units[i-1]
				if previous>=128 {
					// Foundation CharacterSet's exact Unicode table is not
					// silently substituted with a different runtime table.
					return ErrStructuralEditorMarkup
				}
				if previous>='0' && previous<='9' || previous>='A' && previous<='Z' || previous>='a' && previous<='z' {
					p.unsupported=true;return nil
				}
			}
			if delimiter[0]==96 {
				if p.units[body]==32 || p.units[finish-1]==32 {
					p.unsupported=true;return nil
				}
				for _,unit:=range p.units[body:finish] { if unit==10 { p.unsupported=true;return nil } }
				if err=p.emit(body,finish,marker);err!=nil { return err }
			} else {
				if err=p.parse(body,finish,depth+1,marker,insideLink);err!=nil { return err }
				if p.unsupported { return nil }
			}
			p.observedFormat=true
			i=finish+len(delimiter);consumed=true;break
		}
		if consumed { continue }
		width:=1
		if c>=0xD800 && c<=0xDBFF && i+1<end && p.units[i+1]>=0xDC00 && p.units[i+1]<=0xDFFF { width=2 }
		if err:=p.emit(i,i+width,marker);err!=nil { return err }
		i+=width
	}
	return nil
}

func structuralParseEditorInline(raw string,literal bool) (structuralEditorInline,error) {
	if len(raw)>65536 || !utf8.ValidString(raw) { return structuralEditorInline{},ErrStructuralEditorBound }
	result:=structuralEditorInline{Raw:strings.Clone(raw),Editable:true,Literal:literal}
	if literal { result.Display=strings.Clone(raw);return result,nil }
	p:=structuralInlineParser{units:utf16.Encode([]rune(raw))}
	if err:=p.parse(0,len(p.units),0,"",false);err!=nil { return structuralEditorInline{},err }
	if p.unsupported {
		// This is the existing Swift document resolver's exact fallback:
		// unsupported syntax containing any reserved marker is not discarded.
		if structuralReservedMarker(raw) { return structuralEditorInline{},ErrStructuralEditorMarkup }
		result.Display=strings.Clone(raw);result.Editable=false
		return result,nil
	}
	result.observedFormat=p.observedFormat
	result.Display=p.display.String()
	result.Marks=p.marks
	return result,nil
}
