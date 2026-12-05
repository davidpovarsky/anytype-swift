ObjC.import('Foundation');
ObjC.import('AppKit');
ObjC.import('PDFKit');
ObjC.import('CoreGraphics');
function run(argv) {
 var input=argv[0],output=argv[1],scale=4;
 var doc=$.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(input));
 if(Number(doc.pageCount)!==1)throw Error('The unchanged cross-format fixture must have one page');
 var page=doc.pageAtIndex(0),box=page.boundsForBox(0);
 var width=Math.ceil(box.size.width*scale),height=Math.ceil(box.size.height*scale);
 var bitmap=$.NSBitmapImageRep.alloc.initWithBitmapDataPlanesPixelsWidePixelsHighBitsPerSampleSamplesPerPixelHasAlphaIsPlanarColorSpaceNameBitmapFormatBytesPerRowBitsPerPixel(null,width,height,8,4,true,false,$.NSCalibratedRGBColorSpace,0,width*4,32);
 var graphics=$.NSGraphicsContext.graphicsContextWithBitmapImageRep(bitmap),cg=graphics.CGContext;
 $.CGContextSetRGBFillColor(cg,1,1,1,1);
 $.CGContextFillRect(cg,$.CGRectMake(0,0,width,height));
 $.CGContextScaleCTM(cg,scale,scale);
 $.CGContextTranslateCTM(cg,-box.origin.x,-box.origin.y);
 page.drawWithBoxToContext(0,cg);
 $.CGContextFlush(cg);
 var png=bitmap.representationUsingTypeProperties($.NSPNGFileType,$.NSDictionary.dictionary);
 if(!png.writeToFileAtomically(output,true))throw Error('Full-page PNG write failed');
 return JSON.stringify({reader:'Original PDFKit/AppKit/CoreGraphics native whole-page observation',scale:scale,
  width:width,height:height,pageCount:Number(doc.pageCount),text:ObjC.unwrap(doc.string),
  claim:'Artifact comparison only; original strict RGB assertions remain required'});
}
