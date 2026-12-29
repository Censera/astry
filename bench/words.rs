const SLOTS: usize = 65536;

struct Words {
    slots: Vec<usize>,
    names: Vec<String>,
    counts: Vec<i32>,
}

fn slot_of(words: &Words, name: &str) -> usize {
    let mut hash: u32 = 2_166_136_261;
    for letter in name.bytes() {
        hash = (hash ^ letter as u32).wrapping_mul(16_777_619);
    }
    let mut slot = hash as usize % SLOTS;
    loop {
        let at = words.slots[slot];
        if at == 0 || words.names[at - 1] == name {
            return slot;
        }
        slot = (slot + 1) % SLOTS;
    }
}

fn add(words: &mut Words, name: String) {
    let slot = slot_of(words, &name);
    let at = words.slots[slot];
    if at > 0 {
        words.counts[at - 1] += 1;
    } else {
        words.names.push(name);
        words.counts.push(1);
        words.slots[slot] = words.names.len();
    }
}

fn main() {
    let mut text: Vec<u8> = Vec::new();
    let mut state: u32 = 1;
    for _ in 0..2_000_000 {
        state = state.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        let mut number = state / 65536 % 30000;
        loop {
            text.push((number % 26 + 97) as u8);
            number /= 26;
            if number == 0 {
                break;
            }
        }
        text.push(b' ');
    }
    let mut words = Words { slots: vec![0; SLOTS], names: Vec::new(), counts: Vec::new() };
    for _ in 0..5 {
        let mut letters: Vec<u8> = Vec::new();
        for &letter in &text {
            if letter == b' ' {
                add(&mut words, String::from_utf8(letters.clone()).unwrap());
                letters = Vec::new();
            } else {
                letters.push(letter);
            }
        }
    }
    let mut best = 0;
    for i in 0..words.counts.len() {
        if words.counts[i] > words.counts[best] {
            best = i;
        }
    }
    println!("{} {} {}", words.names.len(), words.names[best], words.counts[best]);
}
