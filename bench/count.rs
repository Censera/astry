fn steps(start: u64) -> i32 {
    let mut n = start;
    let mut count = 0;
    while n != 1 {
        n = if n % 2 == 0 { n / 2 } else { n * 3 + 1 };
        count += 1;
    }
    count
}

fn main() {
    let mut longest = 0;
    let mut best = 0;
    for start in 1..3_000_000 {
        let count = steps(start);
        if count > longest {
            longest = count;
            best = start;
        }
    }
    println!("{best} {longest}");
}
