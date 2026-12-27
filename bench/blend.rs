fn blend(a: &mut [f32], b: &[f32]) {
    for (a, b) in a.iter_mut().zip(b) {
        *a = *a * 0.9 + *b * 0.1;
    }
}

fn main() {
    let mut a: Vec<f32> = (0..20_000).map(|i| (i % 100) as f32).collect();
    let b: Vec<f32> = (0..20_000).map(|i| (i % 7 + 1) as f32).collect();
    for _ in 0..60_000 {
        blend(&mut a, &b);
    }
    println!("{}", a[9]);
}
