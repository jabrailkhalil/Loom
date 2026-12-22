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
    take = grab(s, '    static func reusableCapacity(', '\n    func take() -> Data {')
    take = take + grab(s, '    func take() -> Data {', '\n    }').split('Data {',1)[1]
    append = grab(s, '    func appendBytes(', '\n    }')
    swift = (here/'packing.swift').read_text().replace('PACK_METHODS',take).replace('APPEND_METHOD',append)
    (here/f'{label}.swift').write_text(swift)
(here/'compare.rs').write_text((here/'map.rs').read_text().replace('MAP_FUNCTIONS',rust))
