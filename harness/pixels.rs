#![cfg(test)]

mod gpu;
#[path = "../source/Devkit/android/src/stage.rs"]
mod stage;

use stage::*;

const RED: u32 = 0xff0000ff;
const GREEN: u32 = 0x00ff00ff;
const BLUE: u32 = 0x0000ffff;
const YELLOW: u32 = 0xffff00ff;
const CYAN: u32 = 0x00ffffff;
const MAGENTA: u32 = 0xff00ffff;
const WHITE: u32 = 0xffffffff;

fn render(size: [u32; 2], scale: f32, paint: impl FnOnce()) -> gpu::DrawTiming {
    stage::stage(|s| s.begin(size, scale));
    paint();
    let mut driver = gpu::Gpu::shared().lock().unwrap();
    stage::stage(|s| s.draw(&mut driver)).expect("headless render")
}

fn quad([x, y, w, h]: [f32; 4], color: u32) {
    loom_quad(x, y, w, h, 0., 0., 0., 0., color, 0., 0);
}

fn gradient(angle: f32, rect: [f32; 4], stops: &[(f32, u32)]) {
    loom_gradient(angle);
    for &(at, color) in stops {
        loom_gradient_stop(at, color);
    }
    quad(rect, WHITE);
}

#[test]
fn solid_and_endpoint_control() {
    let image = render([128, 64], 1., || {
        gradient(90., [0., 0., 65., 17.], &[(0., RED), (1., BLUE)]);
        quad([0., 20., 65., 17.], 0x123456ff);
    });
    image.check(32, 8, 0x800080ff);
    image.check(32, 28, 0x123456ff);
    image.check(72, 28, WHITE);
}

#[test]
fn rainbow_keeps_the_middle_color_when_endpoints_match() {
    let image = render([128, 64], 1., || {
        gradient(90., [0., 0., 65., 17.], &[(0., RED), (0.5, GREEN), (1., RED)]);
        loom_gradient(90.);
        let hue = [RED, YELLOW, GREEN, CYAN, BLUE, MAGENTA, RED];
        for (index, color) in hue.into_iter().enumerate() {
            loom_gradient_stop(index as f32 / 6., color);
        }
        quad([0.5, 20., 60., 17.], WHITE);
    });
    image.check(32, 8, GREEN);
    image.check(20, 28, GREEN);
    image.check(30, 28, CYAN);
    image.check(40, 28, BLUE);
}

#[test]
fn uneven_stops_interpolate_within_their_segment() {
    let image = render([128, 64], 1., || {
        gradient(90., [0., 0., 66., 17.], &[(0., RED), (0.25, GREEN), (1., BLUE)]);
    });
    image.check(16, 8, GREEN);
    image.check(49, 8, 0x0055aaff);
}

#[test]
fn shifted_pairs_honor_offsets_inside_and_outside_the_quad() {
    let image = render([128, 64], 1., || {
        gradient(90., [0., 0., 66., 17.], &[(0.25, RED), (0.75, BLUE)]);
        gradient(90., [0., 20., 66., 17.], &[(-0.5, RED), (1.5, BLUE)]);
    });
    image.check(8, 8, RED);
    image.check(58, 8, BLUE);
    image.check(16, 28, 0x9f0060ff);
}

#[test]
fn duplicate_offsets_make_a_hard_edge_at_the_last_equal_stop() {
    let image = render([128, 64], 1., || {
        gradient(
            90.,
            [0., 0., 65., 17.],
            &[(0., RED), (0.5, RED), (0.5, BLUE), (1., BLUE)],
        );
    });
    image.check(31, 8, RED);
    image.check(32, 8, BLUE);
    image.check(33, 8, BLUE);
}

#[test]
fn intermediate_alpha_blends_over_white_inside_the_clip() {
    let image = render([128, 64], 1., || {
        loom_clip_push(8., 0., 49., 17.);
        gradient(90., [0., 0., 65., 17.], &[(0., RED), (0.5, 0x20408080), (1., RED)]);
        loom_clip_pop();
    });
    image.check(32, 8, 0x8f9fbfff);
    image.check(4, 8, WHITE);
    image.check(60, 8, WHITE);
}

#[test]
fn a_second_gradient_crosses_a_texture_row_without_leaking_into_a_solid() {
    let image = render([128, 64], 1., || {
        loom_gradient(90.);
        for index in 0..255 {
            loom_gradient_stop(index as f32 / 254., if index == 127 { GREEN } else { RED });
        }
        quad([0., 0., 65., 17.], WHITE);
        gradient(90., [0., 20., 65., 17.], &[(0., BLUE), (0.5, YELLOW), (1., BLUE)]);
        quad([0., 40., 65., 17.], 0x123456ff);
    });
    image.check(32, 8, GREEN);
    image.check(32, 28, YELLOW);
    image.check(32, 48, 0x123456ff);
}

#[test]
fn diagonal_projection_uses_physical_width_and_height_at_fractional_density() {
    let image = render([128, 64], 420. / 160., || {
        gradient(135., [8., 8., 24., 8.], &[(0., RED), (0.25, GREEN), (1., BLUE)]);
        gradient(135., [8., 16., 24., 8.], &[(0., RED), (1., BLUE)]);
    });
    image.check(31, 47, 0xce0031ff);
    image.check(31, 31, GREEN);
}

#[test]
fn fully_covered_path_tiles_and_atlas_masks_keep_their_colors() {
    let image = render([1088, 16], 1., || {
        loom_path_begin();
        loom_path_move(0., 0.);
        loom_path_line(1088., 0.);
        loom_path_line(1088., 16.);
        loom_path_line(0., 16.);
        loom_path_close();
        loom_path_fill(RED, false);
        stage::stage(|s| s.mask([10., 2., 8., 8.], rgba(GREEN), &[255; 64]));
    });
    image.check(5, 8, RED);
    image.check(14, 6, GREEN);
    image.check(1050, 8, RED);
}

#[test]
fn cardinal_axis_keeps_the_whole_boundary_column_on_the_same_side() {
    let image = render([64, 64], 1., || {
        gradient(90., [0., 0., 7., 61.], &[(0., RED), (0.5, RED), (0.5, BLUE), (1., BLUE)]);
    });
    for y in 1..60 {
        image.check(2, y, RED);
        image.check(3, y, BLUE);
    }
}
