import Foundation
import Vision

do {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.automaticallyDetectsLanguage = true
    request.usesLanguageCorrection = false
    try VNImageRequestHandler(url: URL(fileURLWithPath: CommandLine.arguments[1])).perform([request])
    let lines = (request.results ?? []).compactMap { observation -> [String: Any]? in
        guard let candidate = observation.topCandidates(1).first else { return nil }
        let box = observation.boundingBox
        return ["text": candidate.string, "confidence": candidate.confidence,
                "box": [box.minX, 1 - box.maxY, box.maxX, 1 - box.minY]]
    }
    FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: lines))
} catch {
    exit(1)
}
