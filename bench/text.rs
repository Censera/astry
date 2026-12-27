fn main() {
    let mut names = vec![String::new(); 1000];
    let mut length = 0;
    for i in 0..4_000_000 {
        let name = format!("item {i}");
        length += name.len();
        names[i % 1000] = name;
    }
    println!("{length} {}", names[7]);
}
