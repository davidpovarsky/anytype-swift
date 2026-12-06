#include "WholeParagraphFramesetterBridge.h"
CTFramesetterRef _Nullable PinkhaProbeCreateBoundedWholeFramesetter(CFAttributedStringRef paragraph) {
    return CTFramesetterCreateWithAttributedString(paragraph);
}
