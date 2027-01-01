static int Steps(ulong start)
{
    ulong n = start;
    int count = 0;
    while (n != 1)
    {
        n = n % 2 == 0 ? n / 2 : n * 3 + 1;
        count++;
    }
    return count;
}

int longest = 0;
ulong best = 0;
for (ulong start = 1; start < 3000000; start++)
{
    int count = Steps(start);
    if (count > longest)
    {
        longest = count;
        best = start;
    }
}
Console.WriteLine($"{best} {longest}");
