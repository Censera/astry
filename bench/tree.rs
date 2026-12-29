struct Node {
    value: u32,
    children: Vec<Node>,
}

fn grow(depth: i32, state: &mut u32) -> Node {
    *state = state.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
    let mut node = Node { value: *state / 65536, children: Vec::new() };
    if depth > 0 {
        for _ in 0..node.value % 5 + 1 {
            node.children.push(grow(depth - 1, state));
        }
    }
    node
}

fn sum(node: &Node) -> u64 {
    node.value as u64 + node.children.iter().map(sum).sum::<u64>()
}

fn main() {
    let mut state = 1;
    let mut total = 0;
    for _ in 0..200 {
        let tree = grow(9, &mut state);
        total += sum(&tree);
    }
    println!("{total}");
}
