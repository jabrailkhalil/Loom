import sys
from pathlib import Path

here = Path(__file__).parent
before, after = map(Path, sys.argv[1:3])
def grab(src, start, end):
    first = src.index(start)
    return src[first:src.index(end, first) + len(end)]

rust = ''
for label, folder in (('base', before),('head', after)):
    source = (folder/'Devkit/gpui/src/v2/list.rs').read_text()
    function = grab(source, 'fn map(m: Transform,', '\n}')
    rust += function.replace("fn map(", f"fn {label}(") + '\n'
    s = (folder/'Sources/LoomUI/GPUIMirrorItems.swift').read_text()
    take = grab(s, '    func take() -> [NSData] {', '\n    }')
    append = grab(s, '    func bytes(_ range:', '\n    }')
    policy = (folder/'Sources/LoomUI/Portable/GPUIMirrorEncodingPolicy.swift').read_text()
    segments = grab(policy, 'enum GPUIDisplaySegments {', '\n}')
    swift = (here/'packing.swift').read_text().replace('PACK_METHODS',take).replace('APPEND_METHOD',append).replace('SEGMENT_POLICY',segments)
    (here/f'{label}.swift').write_text(swift)
(here/'compare.rs').write_text((here/'map.rs').read_text().replace('MAP_FUNCTIONS',rust))
