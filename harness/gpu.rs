use std::mem::size_of_val;
use std::sync::{OnceLock, mpsc};
use wgpu::*;

#[cfg(has_stop_table)]
use crate::stage::STOP_WIDTH;
#[cfg(has_stop_table)]
include!(concat!(env!("OUT_DIR"), "/bindings.rs"));

pub const SIDE: usize = 1024;
pub type InstanceData = [[f32; 4]; 8];
const SHADER: &str = include_str!("../source/Devkit/android/src/paint.wgsl");
const FORMAT: TextureFormat = TextureFormat::Rgba8Unorm;

pub struct DrawTiming {
    size: [u32; 2],
    pixels: Vec<u8>,
}

impl DrawTiming {
    pub fn check(&self, x: u32, y: u32, expected: u32) {
        assert!(x < self.size[0] && y < self.size[1]);
        let start = ((y * self.size[0] + x) * 4) as usize;
        let got: [u8; 4] = self.pixels[start..start + 4].try_into().unwrap();
        let wanted = expected.to_be_bytes();
        assert!(
            got.into_iter().zip(wanted).all(|(a, b)| a.abs_diff(b) <= 1),
            "pixel ({x},{y}) got {got:?}, expected {wanted:?}"
        );
    }
}

pub struct Gpu {
    device: Device,
    queue: Queue,
    pipeline: RenderPipeline,
}

impl Gpu {
    pub fn shared() -> &'static std::sync::Mutex<Self> {
        static GPU: OnceLock<std::sync::Mutex<Gpu>> = OnceLock::new();
        GPU.get_or_init(|| std::sync::Mutex::new(pollster::block_on(Self::new())))
    }

    async fn new() -> Self {
        let adapter = Instance::default()
            .request_adapter(&RequestAdapterOptions {
                force_fallback_adapter: true,
                ..Default::default()
            })
            .await
            .expect("install the Mesa Vulkan software driver");
        let info = adapter.get_info();
        eprintln!("offscreen adapter {info:?}");
        assert_eq!(info.backend, Backend::Vulkan);
        assert_eq!(info.device_type, DeviceType::Cpu);
        let (device, queue) = adapter
            .request_device(&DeviceDescriptor {
                required_limits: Limits::downlevel_defaults().using_resolution(adapter.limits()),
                ..Default::default()
            })
            .await
            .unwrap();
        let shader = device.create_shader_module(ShaderModuleDescriptor {
            label: None,
            source: ShaderSource::Wgsl(SHADER.into()),
        });
        let attributes = vertex_attr_array![
            0 => Float32x4, 1 => Float32x4, 2 => Float32x4, 3 => Float32x4,
            4 => Float32x4, 5 => Float32x4, 6 => Float32x4, 7 => Float32x4
        ];
        let pipeline = device.create_render_pipeline(&RenderPipelineDescriptor {
            label: None,
            layout: None,
            vertex: VertexState {
                module: &shader,
                entry_point: None,
                compilation_options: Default::default(),
                buffers: &[Some(VertexBufferLayout {
                    array_stride: size_of::<InstanceData>() as u64,
                    step_mode: VertexStepMode::Instance,
                    attributes: &attributes,
                })],
            },
            primitive: PrimitiveState {
                topology: PrimitiveTopology::TriangleStrip,
                ..Default::default()
            },
            depth_stencil: None,
            multisample: Default::default(),
            fragment: Some(FragmentState {
                module: &shader,
                entry_point: None,
                compilation_options: Default::default(),
                targets: &[Some(ColorTargetState {
                    format: FORMAT,
                    blend: Some(BlendState::ALPHA_BLENDING),
                    write_mask: ColorWrites::ALL,
                })],
            }),
            multiview_mask: None,
            cache: None,
        });
        Self { device, queue, pipeline }
    }

    fn texture(&self, width: u32, height: u32, format: TextureFormat, usage: TextureUsages) -> Texture {
        self.device.create_texture(&TextureDescriptor {
            label: None,
            size: Extent3d { width, height, depth_or_array_layers: 1 },
            mip_level_count: 1,
            sample_count: 1,
            dimension: TextureDimension::D2,
            format,
            usage,
            view_formats: &[],
            texture_binding_view_dimension: None,
        })
    }

    fn upload(&self, texture: &Texture, stride: u32, bytes: &[u8]) {
        if bytes.is_empty() {
            return;
        }
        assert_eq!(bytes.len() % stride as usize, 0);
        self.queue.write_texture(
            texture.as_image_copy(),
            bytes,
            TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(stride), rows_per_image: None },
            Extent3d {
                width: texture.width(),
                height: bytes.len() as u32 / stride,
                depth_or_array_layers: 1,
            },
        );
    }

    fn group(&self, masks: &[u8], stops: &[[u32; 2]]) -> BindGroup {
        let usage = TextureUsages::TEXTURE_BINDING | TextureUsages::COPY_DST;
        let atlas = self.texture(SIDE as u32, SIDE as u32, TextureFormat::R8Unorm, usage);
        self.upload(&atlas, SIDE as u32, masks);
        #[cfg(has_stop_table)]
        {
            assert_eq!(stops.len() % STOP_WIDTH, 0);
            let rows = (stops.len() / STOP_WIDTH).max(1) as u32;
            let (table, group) = stop_resources(&self.device, &self.pipeline, &atlas, rows);
            self.upload(&table, STOP_WIDTH as u32 * 8, bytemuck::cast_slice(stops));
            group
        }
        #[cfg(not(has_stop_table))]
        {
            assert!(stops.is_empty());
            self.device.create_bind_group(&BindGroupDescriptor {
                label: None,
                layout: &self.pipeline.get_bind_group_layout(0),
                entries: &[BindGroupEntry {
                    binding: 0,
                    resource: BindingResource::TextureView(&atlas.create_view(&Default::default())),
                }],
            })
        }
    }

    pub fn draw(
        &mut self,
        size: [u32; 2],
        items: &[InstanceData],
        masks: &[u8],
        #[cfg(has_stop_table)] stops: &[[u32; 2]],
    ) -> Option<DrawTiming> {
        let [width, height] = size;
        let stride = width * 4;
        assert_eq!(stride % COPY_BYTES_PER_ROW_ALIGNMENT, 0);
        assert!(!items.is_empty());
        let target = self.texture(width, height, FORMAT, TextureUsages::RENDER_ATTACHMENT | TextureUsages::COPY_SRC);
        let view = target.create_view(&Default::default());
        let vertices = self.device.create_buffer(&BufferDescriptor {
            label: None,
            size: size_of_val(items) as u64,
            usage: BufferUsages::VERTEX | BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        self.queue.write_buffer(&vertices, 0, bytemuck::cast_slice(items));
        #[cfg(not(has_stop_table))]
        let stops = &[];
        let group = self.group(masks, stops);
        let readback = self.device.create_buffer(&BufferDescriptor {
            label: None,
            size: u64::from(stride) * u64::from(height),
            usage: BufferUsages::COPY_DST | BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });
        let mut encoder = self.device.create_command_encoder(&Default::default());
        {
            let mut pass = encoder.begin_render_pass(&RenderPassDescriptor {
                color_attachments: &[Some(RenderPassColorAttachment {
                    view: &view,
                    depth_slice: None,
                    resolve_target: None,
                    ops: Operations {
                        load: LoadOp::Clear(Color::WHITE),
                        store: StoreOp::Store,
                    },
                })],
                ..Default::default()
            });
            pass.set_pipeline(&self.pipeline);
            pass.set_bind_group(0, &group, &[]);
            pass.set_vertex_buffer(0, vertices.slice(..));
            pass.draw(0..4, 0..items.len() as u32);
        }
        encoder.copy_texture_to_buffer(
            target.as_image_copy(),
            TexelCopyBufferInfo {
                buffer: &readback,
                layout: TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(stride), rows_per_image: None },
            },
            Extent3d { width, height, depth_or_array_layers: 1 },
        );
        self.queue.submit([encoder.finish()]);
        let slice = readback.slice(..);
        let (send, receive) = mpsc::channel();
        slice.map_async(MapMode::Read, move |result| send.send(result).unwrap());
        self.device.poll(PollType::wait_indefinitely()).unwrap();
        receive.recv().unwrap().unwrap();
        let pixels = slice.get_mapped_range().unwrap().to_vec();
        readback.unmap();
        Some(DrawTiming { size, pixels })
    }
}
