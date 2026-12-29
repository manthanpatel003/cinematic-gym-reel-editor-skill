import Vision
import CoreImage
import Foundation
// usage: personmask out_dir img... ; writes <name>_<i>.png per person (largest four)
let a = CommandLine.arguments, ctx = CIContext()
for p in a.dropFirst(2) {
  let u = URL(fileURLWithPath: p), h = VNImageRequestHandler(url: u), r = VNGeneratePersonInstanceMaskRequest()
  do {
    try h.perform([r])
    guard let o = r.results?.first else { print("\(u.lastPathComponent) 0"); continue }
    for i in o.allInstances {
      let b = try o.generateScaledMaskForImage(forInstances: IndexSet(integer: i), from: h)
      let out = URL(fileURLWithPath: a[1] + "/" + u.deletingPathExtension().lastPathComponent + "_\(i).png")
      try ctx.writePNGRepresentation(of: CIImage(cvPixelBuffer: b), to: out, format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)
    }
    print("\(u.lastPathComponent) \(o.allInstances.count)")
  } catch { print("\(u.lastPathComponent) error \(error)") }
}
