const LIMIT: usize = 5_000_000;

fn primes() -> usize {
    let mut crossed = vec![false; LIMIT];
    let mut count = 0;
    for number in 2..LIMIT {
        if crossed[number] {
            continue;
        }
        count += 1;
        let mut multiple = number * number;
        while multiple < LIMIT {
            crossed[multiple] = true;
            multiple += number;
        }
    }
    count
}

fn main() {
    let total: usize = (0..15).map(|_| primes()).sum();
    println!("{total}");
}
