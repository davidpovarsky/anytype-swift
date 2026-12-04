import Foundation
import CoreGraphics
import ImageIO
let input=URL(fileURLWithPath:CommandLine.arguments[1])
let output=URL(fileURLWithPath:CommandLine.arguments[2])
let document=CGPDFDocument(CGDataProvider(url:input as CFURL)!)!
let page=document.page(at:1)!
let media=page.getBoxRect(.mediaBox)
let scale: CGFloat=2
let width=Int(ceil(media.width*scale)),height=Int(ceil(media.height*scale))
let context=CGContext(data:nil,width:width,height:height,bitsPerComponent:8,bytesPerRow:0,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.noneSkipLast.rawValue)!
context.setFillColor(CGColor(gray:1,alpha:1))
context.fill(CGRect(x:0,y:0,width:width,height:height))
context.scaleBy(x:scale,y:scale)
context.translateBy(x:-media.minX,y:-media.minY)
context.drawPDFPage(page)
let destination=CGImageDestinationCreateWithURL(output as CFURL,"public.png" as CFString,1,nil)!
CGImageDestinationAddImage(destination,context.makeImage()!,nil)
precondition(CGImageDestinationFinalize(destination))
print("Native opaque PDF preview \(width)x\(height)")
