var names = new string[1000];
long length = 0;
for (int i = 0; i < 4000000; i++)
{
    string name = $"item {i}";
    length += name.Length;
    names[i % 1000] = name;
}
Console.WriteLine($"{length} {names[7]}");
