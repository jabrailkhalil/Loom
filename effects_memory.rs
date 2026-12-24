use gpui::{
    ContentMask, DevicePixels, EffectBinding, EffectFormat, EffectStep, EffectTarget,
    EffectTexture, PaintCustom, PlatformHeadlessRenderer as _, Quad, ScaledPixels,
    Scene, test_effects,
};
use gpui_renderer_wgpu::WgpuHeadlessRenderer;
use std::rc::Rc;

fn main() -> anyhow::Result<()> {
    let args: Vec<_> = std::env::args().collect();
    let w: u32 = args[1].parse()?;
    let h: u32 = args[2].parse()?;
    let count: usize = args[3].parse()?;
    let order: [usize; 6] = match args[4].as_str() {
        "reversed" => [5,4,3,2,1,0],
        "ordered" => [0,1,2,3,4,5],
        "mixed" => [2,4,1,5,3,0],
        _ => unreachable!(),
    };
    let mut renderer = WgpuHeadlessRenderer::new()?;
    let bounds = gpui::Bounds {
        origin: gpui::point(ScaledPixels(0.), ScaledPixels(0.)),
        size: gpui::size(ScaledPixels(w as f32), ScaledPixels(h as f32)),
    };
    let mut effect = test_effects::inversion([0.,0.,w as f32,h as f32], [w,h]);
    let mut draw = effect.steps.pop().unwrap();
    for index in order {
        effect.textures.push(EffectTexture {
            size: [w,h], format: EffectFormat::Rgba8Unorm, mip_levels: 1,
        });
        let mut offscreen = draw.clone();
        let EffectStep::Draw { target, area, .. } = &mut offscreen else { unreachable!() };
        *target = EffectTarget::Texture { index, mip: 0 };
        *area = None;
        effect.steps.push(offscreen);
        let EffectStep::Draw { bindings, .. } = &mut draw else { unreachable!() };
        bindings[1] = EffectBinding::Texture(index);
    }
    effect.steps.push(draw);
    let mut scene = Scene::default();
    scene.insert_primitive(Quad {
        bounds,
        content_mask: ContentMask { bounds },
        background: gpui::red().into(),
        ..Default::default()
    });
    scene.insert_primitive(PaintCustom::backdrop_effect(Rc::new(effect), ContentMask { bounds }));
    scene.finish();
    let size = gpui::size(DevicePixels(w as i32), DevicePixels(h as i32));
    let mut times = Vec::new();
    for _ in 0..count {
        let start = std::time::Instant::now();
        let image = renderer.render_scene_to_image(&scene, size)?;
        times.push(start.elapsed().as_micros());
        assert_eq!(image.pixels().len(), (w*h) as usize);
        assert!(image.pixels().iter().all(|pixel| *pixel == [255,255,0,255]));
    }
    println!("{} {:?}",renderer.adapter_name(),times);
    Ok(())
}
