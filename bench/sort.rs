fn sort(items: &mut [i32]) {
    if items.len() < 2 {
        return;
    }
    let pivot = items[items.len() / 2];
    let mut low = 0;
    let mut high = items.len() - 1;
    loop {
        while items[low] < pivot {
            low += 1;
        }
        while items[high] > pivot {
            high -= 1;
        }
        if low >= high {
            break;
        }
        items.swap(low, high);
        low += 1;
        high -= 1;
    }
    let (left, right) = items.split_at_mut(low);
    sort(left);
    sort(right);
}

fn main() {
    let mut state: u32 = 1;
    let mut items: Vec<i32> = (0..4_000_000)
        .map(|_| {
            state = state.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            (state / 256) as i32
        })
        .collect();
    sort(&mut items);
    println!("{} {}", items[0], items[2_000_000]);
}
