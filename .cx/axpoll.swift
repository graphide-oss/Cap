// axpoll <pid> <interval ms>: an accessibility client reading the app's focus and windows until it exits.
import AppKit
import ApplicationServices

let pid = pid_t(CommandLine.arguments[1])!
let interval = Double(CommandLine.arguments[2])! / 1000
print("axpoll trusted \(AXIsProcessTrusted())")
fflush(stdout)
let app = AXUIElementCreateApplication(pid)
func attr(_ el: AXUIElement, _ name: String) -> AnyObject? {
    var v: AnyObject?
    return AXUIElementCopyAttributeValue(el, name as CFString, &v) == .success ? v : nil
}
var polls = 0, focused = 0, windows = 0
while kill(pid, 0) == 0 {
    if attr(app, kAXFocusedUIElementAttribute) != nil { focused += 1 }
    let wins = (attr(app, kAXWindowsAttribute) as? [AXUIElement]) ?? []
    windows = max(windows, wins.count)
    for w in wins {
        for c in (attr(w, kAXChildrenAttribute) as? [AXUIElement]) ?? [] {
            _ = attr(c, kAXChildrenAttribute)
        }
    }
    polls += 1
    Thread.sleep(forTimeInterval: interval)
}
print("axpoll polls \(polls) focused \(focused) max windows \(windows)")
