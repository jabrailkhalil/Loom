
#[cfg(test)]
mod effect_comparison {
    use super::*;
    use std::{hint::black_box, time::Instant};

    impl Backdrop {
    fn original_params(&self, bounds: Bounds<f32>, scale: f32) -> [f32; 28 + LEVELS] {
        let sigma = (self.look.blur * scale).clamp(0.01, MAX_SIGMA);
        let mut out = [0.; 28 + LEVELS];
        out[..4].copy_from_slice(&[bounds.origin.x, bounds.origin.y, bounds.size.width, bounds.size.height]);
        let radii = [self.radii.top_left, self.radii.top_right, self.radii.bottom_right, self.radii.bottom_left];
        out[4..8].copy_from_slice(&radii.map(|radius| f32::from(radius) * scale));
        out[8..12].copy_from_slice(&[sigma, self.look.saturation, self.look.brightness, self.look.edge * scale]);
        out[12..16].copy_from_slice(&[step(sigma), 0., 0., self.look.opacity]);
        for (i, color) in [self.look.tint, self.look.tone, self.look.darken].into_iter().enumerate() {
            let start = 16 + i * 4;
            out[start..start + 4].copy_from_slice(&color.to_be_bytes().map(|channel| f32::from(channel) / 255.));
        }
        out[28..].copy_from_slice(&self.levels);
        out
    }


    fn original_effect(&self, area: Bounds<ScaledPixels>, scale: f32) -> BackdropEffect {
        let params = self.original_params(area.map(|v| v.as_f32()), scale);
        let step = params[12];
        let size = [area.size.width, area.size.height].map(|side| (side.as_f32() / step).ceil().max(1.) as u32);
        let texture = EffectTexture { size, format: EffectFormat::Rgba16Float, mip_levels: 1 };
        let draw = |fragment, source, along: [f32; 2], target| {
            let mut params = params;
            params[13..15].copy_from_slice(&along);
            let frame = matches!(target, EffectTarget::Frame);
            let mut bindings = Vec::with_capacity(if along == [0., 0.] { 3 } else { 2 });
            bindings.push(source);
            bindings.push(EffectBinding::Uniform(params.as_slice().into()));
            if along == [0., 0.] {
                bindings.push(EffectBinding::LinearSampler);
            }
            EffectStep::Draw {
                shader: SHADER,
                vertex: "backdrop_vert",
                fragment,
                bindings,
                target,
                blend: if frame { EffectBlend::SourceOver } else { EffectBlend::Replace },
                vertices: 0..3,
                area: frame.then_some(area),
            }
        };
        let texel = |index| EffectTarget::Texture { index, mip: 0 };
        BackdropEffect {
            bounds: area,
            textures: vec![texture; 2],
            steps: vec![
                draw("backdrop_shrink", EffectBinding::Frame, [0., 0.], texel(0)),
                draw("backdrop_blur", EffectBinding::Texture(0), [1., 0.], texel(1)),
                draw("backdrop_blur", EffectBinding::Texture(1), [0., 1.], texel(0)),
                draw("backdrop_frag", EffectBinding::Texture(0), [0., 0.], EffectTarget::Frame),
            ],
        }
    }
}


    #[test]
    fn compare_backdrop_setup() {
        let cases: Vec<_> = [(390., 56., 24., 28.), (390., 50., 24., 18.), (310., 48., 30., 24.), (48., 48., 30., 24.)]
            .into_iter().map(|(width,height,blur,r)| Backdrop {
                bounds: rect(12., 20., width, height),
                radii: corners(r,r,r,r),
                look: LoomBackdrop { blur, saturation: 1.8, opacity: 1., ..Default::default() },
                levels: [1.; LEVELS],
            }).collect();
        for b in &cases {
            for scale in [1., 1.25, 1.5, 2.] {
                let box_px = area(b.bounds, scale).unwrap();
                let a = b.original_effect(box_px, scale);
                let z = b.effect(box_px, scale);
                assert_eq!(a.steps.len(), z.steps.len());
                for (u,v) in a.steps.iter().zip(&z.steps) {
                    assert_eq!(u.bindings().len(),v.bindings().len());
                    let (EffectBinding::Uniform(x), EffectBinding::Uniform(y)) = (&u.bindings()[1],&v.bindings()[1]) else { unreachable!() };
                    assert_eq!(x.as_ref(),y.as_ref());
                }
            }
        }
        let count = 50000;
        let measure = |build: fn(&Backdrop,Bounds<ScaledPixels>,f32) -> BackdropEffect| {
            let start=Instant::now();
            for _ in 0..count {
                for b in &cases {
                    let scaled=area(b.bounds, 1.5).unwrap();
                    black_box(build(black_box(b), black_box(scaled), black_box(1.5)));
                }
            }
            start.elapsed().as_nanos() as f64 / count as f64
        };
        let mut before = Vec::new();
        let mut after = Vec::new();
        for n in 0..12 {
            let (a,b) = if n%2==0 {
                (measure(Backdrop::original_effect), measure(Backdrop::effect))
            } else {
                let new=measure(Backdrop::effect);
                (measure(Backdrop::original_effect), new)
            };
            if n>0 { before.push(a);after.push(b); }
        }
        println!("BACKDROP_SETUP_NS before={before:?} after={after:?}");
    }
}
