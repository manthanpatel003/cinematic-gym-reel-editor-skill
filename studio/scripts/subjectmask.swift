import Vision
import CoreImage
import Foundation
// usage: subjectmask outdir img... -> outdir/<name>_<k>.png, one mask per foreground subject (body plus what it holds)
let a = CommandLine.arguments
let ctx = CIContext()
for p in a.dropFirst(2) {
    autoreleasepool {
        let u = URL(fileURLWithPath: p)
        let h = VNImageRequestHandler(url: u)
        let r = VNGenerateForegroundInstanceMaskRequest()
        do {
            try h.perform([r])
            guard let o = r.results?.first else { print("none", p); return }
            for k in o.allInstances {
                let b = try o.generateScaledMaskForImage(forInstances: IndexSet(integer: k), from: h)
                let out = URL(fileURLWithPath: a[1]).appendingPathComponent(u.deletingPathExtension().lastPathComponent + "_\(k).png")
                try ctx.writePNGRepresentation(of: CIImage(cvPixelBuffer: b), to: out, format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)
            }
        } catch { print("error", p, error) }
    }
}
