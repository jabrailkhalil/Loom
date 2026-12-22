from pathlib import Path
src=Path('src')
base=(src/'base.rs').read_text()
head=(src/'head.rs').read_text()
def replace(s,before,after):
    assert s.count(before)==1, before
    return s.replace(before,after)
def select(s):
    return s[s.index('fn map('):s.index('pub(super) fn intersection')].strip()
alternate = """fn map(m: Transform, area: Area) -> Option<Area> {
    let [x, y, w, h] = area;
    if m.kx != 0. || m.ky != 0. || !(m.sx > 0. && m.sy > 0. && w > 0. && h > 0.) {
        return map_general(m, area);
    }
    let left = m.sx * x + m.tx;
    let top = m.sy * y + m.ty;
    let right = m.sx * (x + w) + m.tx;
    let bottom = m.sy * (y + h) + m.ty;
    [left, top, right, bottom]
        .iter()
        .all(|v| v.is_finite())
        .then_some([left, top, right - left, bottom - top])
}"""
general=select(base).replace('fn map(', 'fn map_general(')
split=replace(base,select(base),alternate+'\n\n'+general)
early=replace(head,'    let span =','    if w <= 0. || h <= 0. {\n        return None;\n    }\n    let span =')
early=replace(early, '        if w <= 0. || h <= 0. {\n            return None;\n        }\n', '')
early=replace(early, 'if positive_scale && w > 0. && h > 0.', 'if positive_scale && !w.is_nan() && !h.is_nan()')
cached=replace(head, 'struct Space {', 'struct Space {\n    scaled: bool,')
cached=replace(cached, 'matrix: Transform::from_scale(scale, scale),','matrix: Transform::from_scale(scale, scale),\n            scaled: scale > 0.,')
cached=replace(cached, 'space.matrix = m.pre_concat(Transform::from_row(a, b, c, d, x, y));','''space.matrix = m.pre_concat(Transform::from_row(a, b, c, d, x, y));
                        let t = space.matrix;
                        space.scaled = t.kx == 0. && t.ky == 0. && t.sx > 0. && t.sy > 0.;''')
cached=replace(cached, 'fn map(m: Transform,', 'fn map(m: Transform, positive_scale: bool,')
cached=replace(cached, '    let positive_scale = m.kx == 0. && m.ky == 0. && m.sx > 0. && m.sy > 0.;\n','')
cached=cached.replace('map(m, ', 'map(m, space.scaled, ')
def inline(s):
    return replace(s, 'fn map(', '#[inline(always)]\nfn map(')
eager=replace(head, 'm.kx == 0. && m.ky == 0. && m.sx > 0. && m.sy > 0.', '(m.kx == 0.) & (m.ky == 0.) & (m.sx > 0.) & (m.sy > 0.)')
eager=replace(eager, 'if positive_scale && w > 0. && h > 0.', 'if positive_scale & (w > 0.) & (h > 0.)')
def bounds(s):
    return replace(s, 'if positive_scale && w > 0. && h > 0.', 'if positive_scale & (w > 0.) & (h > 0.)')
def clipped(s):
    return replace(s, '''item
                .local
                .and_then(|area| map(m, area))
                .zip(space.clip)
                .and_then(|(a, b)| intersection(a, b))''','''item.local.zip(space.clip)
                .and_then(|(area, clip)| intersection(map(m, area)?, clip))''')
def hint(s):
    return replace(s,'fn map(', '#[inline]\nfn map(')

for name,variant in dict(control=inline(base),hint=hint(head),fast=inline(eager),mixed=inline(bounds(head)),state=inline(bounds(cached)),clip=inline(clipped(head)),short=clipped(base),both=inline(clipped(eager))).items():
    (src/(name+'.rs')).write_text(variant)
