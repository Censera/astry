const SIZE: usize = 700;

fn multiply(a: &[f64], b: &[f64], result: &mut [f64]) {
    let (a_rows, _) = a.as_chunks::<SIZE>();
    let (b_rows, _) = b.as_chunks::<SIZE>();
    let (result_rows, _) = result.as_chunks_mut::<SIZE>();
    for (a_row, result_row) in a_rows.iter().zip(result_rows) {
        for (factor, b_row) in a_row.iter().zip(b_rows) {
            for (sum, value) in result_row.iter_mut().zip(b_row) {
                *sum += factor * value;
            }
        }
    }
}

fn main() {
    let a: Vec<f64> = (0..SIZE * SIZE).map(|i| (i % 10) as f64).collect();
    let b: Vec<f64> = (0..SIZE * SIZE).map(|i| (i % 7) as f64).collect();
    let mut result = vec![0.0; SIZE * SIZE];
    multiply(&a, &b, &mut result);
    println!("{}", result[SIZE + 5]);
}
