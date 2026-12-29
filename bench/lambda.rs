fn change(items: &mut [u32], step: &mut dyn FnMut(u32) -> u32) {
    for item in items {
        *item = step(*item);
    }
}

fn adder(amount: u32) -> Box<dyn FnMut(u32) -> u32> {
    Box::new(move |x| x.wrapping_add(amount))
}

fn mixer(amount: u32) -> Box<dyn FnMut(u32) -> u32> {
    Box::new(move |x| x ^ amount)
}

fn main() {
    let mut steps = vec![adder(7), mixer(1_234_567), adder(99), mixer(7_654_321)];
    let mut items: Vec<u32> = (0..1000).collect();
    let mut calls: u64 = 0;
    for round in 0..200_000 {
        change(&mut items, &mut *steps[round % 4]);
        if round % 2 == 0 {
            change(&mut items, &mut |x| {
                calls += 1;
                x >> 1
            });
        }
    }
    println!("{calls} {}", items[7]);
}
