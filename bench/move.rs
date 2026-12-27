struct Body {
    x: f32,
    y: f32,
    z: f32,
    vx: f32,
    vy: f32,
    vz: f32,
}

fn step(bodies: &mut [Body], time: f32) {
    for body in bodies {
        body.x += body.vx * time;
        body.y += body.vy * time;
        body.z += body.vz * time;
        if body.x > 100.0 {
            body.vx = -body.vx;
        }
    }
}

fn main() {
    let mut bodies: Vec<Body> = (0..20_000)
        .map(|i| {
            let at = (i % 100) as f32;
            Body {
                x: at,
                y: at,
                z: at,
                vx: 1.0,
                vy: 2.0,
                vz: 3.0,
            }
        })
        .collect();
    for _ in 0..12_000 {
        step(&mut bodies, 0.01);
    }
    println!("{}", bodies[7].y);
}
