const int Limit = 5000000;

static int Primes()
{
    var crossed = new bool[Limit];
    int count = 0;
    for (long number = 2; number < Limit; number++)
    {
        if (crossed[number]) continue;
        count++;
        for (long multiple = number * number; multiple < Limit; multiple += number)
        {
            crossed[multiple] = true;
        }
    }
    return count;
}

int total = 0;
for (int round = 0; round < 15; round++) total += Primes();
Console.WriteLine(total);
