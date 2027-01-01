static void Blend(float[] a, float[] b)
{
    for (int i = 0; i < a.Length; i++) a[i] = a[i] * 0.9f + b[i] * 0.1f;
}

var a = new float[20000];
var b = new float[20000];
for (int i = 0; i < a.Length; i++)
{
    a[i] = i % 100;
    b[i] = i % 7 + 1;
}
for (int round = 0; round < 60000; round++) Blend(a, b);
Console.WriteLine(a[9]);
