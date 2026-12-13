// SPDX-License-Identifier: Apache-2.0
//! The S-CORE side of the KUKSA mw::com bridge. Offers VehicleDynamicsService on Service1 and
//! publishes `speed`, whose value is CLOCK_MONOTONIC in ms at the send, so a reader on the same
//! host can time the path. Receives `target_speed` from the bridge on Service2 and prints each
//! sample with its age.
//!
//! vehicle-dynamics-example CONFIG RATE_HZ SECONDS
use score_com::*;
use std::time::{Duration, Instant};

#[derive(Debug, Reloc, CommData)]
#[repr(C)]
#[comm_data(id = "SpeedSample")]
pub struct SpeedSample {
    pub value: f64,
    pub quality: u8,
}
#[derive(Debug, Reloc, CommData)]
#[repr(C)]
#[comm_data(id = "TargetSpeed")]
pub struct TargetSpeed {
    pub value: f64,
}
#[derive(Debug, Reloc, CommData)]
#[repr(C)]
#[comm_data(id = "CruiseControlEnabled")]
pub struct CruiseControlEnabled {
    pub value: bool,
}
interface!(
    interface VehicleDynamicsService {
        Id = "VehicleDynamicsService",
        speed: Event<SpeedSample>,
        target_speed: Event<TargetSpeed>,
        cruise_control_enabled: Event<CruiseControlEnabled>,
    }
);

#[repr(C)]
struct Timespec {
    sec: i64,
    nsec: i64,
}
extern "C" {
    fn clock_gettime(clock: i32, ts: *mut Timespec) -> i32;
}
fn mono_ms() -> f64 {
    let mut t = Timespec { sec: 0, nsec: 0 };
    // SAFETY: `t` is a valid timespec and clock 1 is CLOCK_MONOTONIC.
    unsafe { clock_gettime(1, &mut t) };
    t.sec as f64 * 1e3 + t.nsec as f64 / 1e6
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (rate, secs): (f64, u64) = (a[2].parse().unwrap(), a[3].parse().unwrap());
    let mut b = LolaRuntimeBuilderImpl::new();
    b.load_config(std::path::Path::new(&a[1]));
    let rt: LolaRuntimeImpl = b.build().expect("runtime");
    let spec = |s: &str| InstanceSpecifier::new(s).expect("specifier");
    let producer = rt
        .producer_builder::<VehicleDynamicsServiceInterface>(spec("/Vehicle/Service1/Instance"))
        .build()
        .expect("producer")
        .offer()
        .expect("offer");
    println!("offered");
    let mut target = None;
    let (start, step) = (Instant::now(), Duration::from_secs_f64(1.0 / rate));
    let (mut sent, mut failed, mut received) = (0u64, 0u64, 0u64);
    let mut looked = Instant::now();
    while start.elapsed().as_secs() < secs {
        let next = start + step * (sent + failed + 1) as u32;
        match producer.speed.allocate().and_then(|s| s.write(SpeedSample { value: mono_ms(), quality: 3 }).send()) {
            Ok(_) => sent += 1,
            Err(_) => failed += 1,
        }
        if target.is_none() && looked.elapsed().as_millis() > 200 {
            looked = Instant::now();
            let d = rt.find_service::<VehicleDynamicsServiceInterface>(FindServiceSpecifier::Specific(spec(
                "/Vehicle/Service2/Instance",
            )));
            if let Some(c) = d.get_available_instances().ok().and_then(|i| i.into_iter().next()) {
                target = c.build().ok().and_then(|c| c.target_speed.subscribe(3).ok());
            }
        }
        if let Some(t) = &target {
            let mut buf = SampleContainer::new(3);
            while let Ok(n) = t.try_receive(&mut buf, 3) {
                if n == 0 {
                    break;
                }
                while let Some(s) = buf.pop_front() {
                    received += 1;
                    println!("target_speed {}", s.value);
                }
            }
        }
        std::thread::sleep(next.saturating_duration_since(Instant::now()));
    }
    println!("sent {sent} failed {failed} target_speed_received {received}");
    let _ = producer.unoffer();
}
