const int Size = 700;

static void Multiply(double[] a, double[] b, double[] result)
{
    for (int row = 0; row < Size; row++)
    {
        for (int middle = 0; middle < Size; middle++)
        {
            double factor = a[row * Size + middle];
            for (int column = 0; column < Size; column++)
            {
                result[row * Size + column] += factor * b[middle * Size + column];
            }
        }
    }
}

var a = new double[Size * Size];
var b = new double[Size * Size];
var result = new double[Size * Size];
for (int i = 0; i < a.Length; i++)
{
    a[i] = i % 10;
    b[i] = i % 7;
}
Multiply(a, b, result);
Console.WriteLine(result[Size + 5]);
